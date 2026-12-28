"""The vector gate (0.125.0): between the search's scripts and the model stages, short texts compared by meaning, to
leave out only. It never picks or ranks a job: what it lets through is read and graded by the model stages as before.

Two places, both only with VECTOR_GATE=on (choices.py, default off):
  titles  collect_postings.py's stage c. The title rules' sure keys stay words (forms_out, low, the discipline rule);
          their topic words (no, soft_no, need, level, senior) no longer decide: a title is left out when the titles
          nearest to it were left out by a reader (title-verdicts.jsonl, and the records' graded and sent jobs).
  ads     workflow_args.py, after the fitscore gate. Each requirement line of the ad (fitparse.parse, nice-to-haves
          left out) is one small text; its nearest lines in the kept fit checks say whether the person lacked it. The
          three worst lines are the ad's score.
A line or title is judged by its K nearest examples (cosine, weighted). The limits are not chosen by hand: each run
works them out from the person's own examples, each example judged without itself (an ad: without its employer's):
titles keep TITLE_KEEP of the ones worth opening; ads lose none of the kept fits graded high or normal. Too few
examples, no model or no onnxruntime: that part is off for the run, with one line, and everything goes on to the
model stages (titles: the title rules as before). A text far from every example (another language) is never left out.
VECTOR_PROBE percent of what would be left out goes on all the same, picked by the id: what the fit check says of
those is the gate's real error (probe).

Files, beside TRACKER: title-verdicts.jsonl (one title a line: title, verdict open|drop, by, date), vector-drops.jsonl
(one line per job left out or probed: date, id, part, title, score, like, probe). The model and the vectors already
worked out are on this computer only (VECTOR_MODEL_DIR, default ~/.cache/cenk-jobs/all-minilm-l6-v2).

python -I vectors.py setup [<jar file>]
    Fetches the model once (all-MiniLM-L6-v2, 90 MB, Apache 2.0, from Maven Central, its checksum pinned), or
    takes it from that file saved before, and says whether onnxruntime is installed; it installs nothing.
python -I vectors.py seed <file>
    Adds read titles: a line is <title><tab>open|drop. Example: Sales Engineer<tab>drop
python -I vectors.py bench
    Read only: how well the gate does on the person's own examples, counts only. Example: titles: 230 open, 256 drop,
    AUC 0.90; keeps 226 of 230, leaves out 146 of 256; the title rules keep 123 of 230, leave out 229 of 256
python -I vectors.py show "<title>" | show <text file> [--title <job title>]
    The score, the limit and the nearest examples of one title or one saved ad.
python -I vectors.py probe
    What the fit check said of the probed jobs. Example: probed 20, graded 14, high or normal 1
Add --env <job-search.env> anywhere to pick the env file.
"""
import datetime
import hashlib
import io
import json
import os
import re
import sys
import unicodedata
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cli  # noqa: E402

if __name__ == "__main__":
    cli.helped(__doc__, __file__)

import choices  # noqa: E402
import jobstore  # noqa: E402
import jsenv  # noqa: E402
import web  # noqa: E402

MODEL = "all-minilm-l6-v2"
URL = ("https://repo1.maven.org/maven2/dev/langchain4j/langchain4j-embeddings-all-minilm-l6-v2/1.25.0-beta35/"
       "langchain4j-embeddings-all-minilm-l6-v2-1.25.0-beta35.jar")
SHA256 = "bdd7aac13a90ab2b07a0d2be33b4f6a25855165b6e7206435811969d2e3d810e"
PARTS = {"model.onnx": MODEL + ".onnx", "tokenizer.json": MODEL + "-tokenizer.json"}  # our name: the jar's
MAX_TOKENS = 160  # a line or a title is far shorter; a longer one is cut
K, HEAT = 15, 0.05  # the neighbours read, and how fast a farther one counts less
FAR = 0.35  # a text whose nearest example is farther than this cosine is judged by none
TITLE_KEEP = 0.98
# titles of each verdict; ads graded high or normal (a limit no kept one passes is passed by about one new one in as
# many: 50 ads, 2%); requirement lines
MIN_TITLES, MIN_GOOD_ADS, MIN_LINES = 40, 50, 300
GOOD = ("high", "normal")
SURE = ("forms_out", "low")  # the title rules that stay words


class Off(Exception):
    """Why the vector gate, or one part of it, cannot run: one line."""


# --- the model --------------------------------------------------------------------------------------------------------
def model_dir(env):
    return env.path("VECTOR_MODEL_DIR") if env.get("VECTOR_MODEL_DIR") else \
        os.path.join(os.path.expanduser("~"), ".cache", "cenk-jobs", MODEL)


class Words:
    """The model's own way to cut a text into its vocabulary (BERT, uncased WordPiece), so no tokenizer package is
    needed. Example: "Terraform" -> terra, ##form."""

    def __init__(self, path):
        try:
            with open(path, encoding="utf-8-sig") as fh:
                self.vocab = json.load(fh)["model"]["vocab"]
        except (OSError, ValueError, KeyError, TypeError) as problem:
            raise Off(f"its word list cannot be read ({type(problem).__name__}): vectors.py setup") from None
        self.unk, self.cls, self.sep = (self.vocab[t] for t in ("[UNK]", "[CLS]", "[SEP]"))

    @staticmethod
    def split(text):
        out = []
        for ch in unicodedata.normalize("NFD", jsenv.low(text)):
            kind = unicodedata.category(ch)
            if kind == "Mn" or (kind.startswith("C") and ch not in "\t\n\r") or ch == "\ufffd":
                continue
            if ch.isspace():
                out.append(" ")
            elif kind.startswith("P") or (ord(ch) < 128 and not ch.isalnum()) or 0x4E00 <= ord(ch) <= 0x9FFF:
                out.append(f" {ch} ")
            else:
                out.append(ch)
        return "".join(out).split()

    def ids(self, text):
        out = []
        for word in self.split(text):
            if len(out) >= MAX_TOKENS:
                break
            start, parts = 0, []
            while start < len(word) and len(word) <= 100:
                end = len(word)
                while end > start and ("##" if start else "") + word[start:end] not in self.vocab:
                    end -= 1
                if end == start:
                    break
                parts.append(self.vocab[("##" if start else "") + word[start:end]])
                start = end
            out += parts if parts and start == len(word) else [self.unk]
        return [self.cls] + out[:MAX_TOKENS - 2] + [self.sep]


class Model:
    """Texts to unit vectors, each worked out once a computer (vectors.npz beside the model, by the text's hash)."""

    def __init__(self, folder):
        try:
            import numpy
            import onnxruntime
        except ImportError as problem:
            raise Off(f"{problem.name} is not installed (python -m pip install onnxruntime)") from None
        files = {name: os.path.join(folder, name) for name in PARTS}
        if not all(os.path.isfile(f) for f in files.values()):
            raise Off("its model is not on this computer (vectors.py setup)")
        self.np, options = numpy, onnxruntime.SessionOptions()
        options.intra_op_num_threads = min(4, os.cpu_count() or 1)
        try:
            self.run = onnxruntime.InferenceSession(files["model.onnx"], options, providers=["CPUExecutionProvider"])
            self.words = Words(files["tokenizer.json"])
        except Exception as problem:  # noqa: BLE001 - a damaged file: one line, the search goes on
            raise Off(f"its model cannot be read ({type(problem).__name__}; vectors.py setup)") from None
        self.takes, self.file, self.known, self.new = {i.name for i in self.run.get_inputs()}, \
            os.path.join(folder, "vectors.npz"), {}, False
        try:
            with numpy.load(self.file, allow_pickle=False) as kept:
                self.known = dict(zip(kept["keys"].tolist(), kept["vectors"]))
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            pass  # none kept yet, or a file cut short: worked out again

    def __call__(self, texts):
        np = self.np
        keys = [hashlib.sha1(t.encode("utf-8", "replace")).hexdigest() for t in texts]
        todo = sorted({k: t for k, t in zip(keys, texts) if k not in self.known}.items(), key=lambda kt: len(kt[1]))
        for at in range(0, len(todo), 64):
            part = [self.words.ids(t) for _, t in todo[at:at + 64]]
            wide = max(map(len, part))
            ids = np.array([p + [0] * (wide - len(p)) for p in part], np.int64)
            mask = np.array([[1] * len(p) + [0] * (wide - len(p)) for p in part], np.int64)
            feed = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
            hidden = self.run.run(None, {k: v for k, v in feed.items() if k in self.takes})[0]
            mean = (hidden * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
            mean = (mean / np.linalg.norm(mean, axis=1, keepdims=True)).astype(np.float32)
            self.known.update(zip([k for k, _ in todo[at:at + 64]], mean))
        self.new = self.new or bool(todo)
        return np.array([self.known[k] for k in keys], np.float32).reshape(len(keys), -1)

    def keep(self):
        """The vectors worked out in this run, kept for the next; a folder that cannot be written costs time only."""
        if self.new and self.known:
            tmp = f"{self.file}.{os.getpid()}.npz"
            try:
                self.np.savez(tmp, keys=self.np.array(list(self.known)),
                              vectors=self.np.array(list(self.known.values())))
                os.replace(tmp, self.file)
                self.new = False
            except OSError:
                pass


def vote(np, near, marks):
    """(each row's share of its K nearest examples that are marked, its nearest example), near: rows x examples of
    cosines, an example not to be read at -1. A row far from every example: 0."""
    k = min(K, near.shape[1])
    at = np.argpartition(-near, k - 1, axis=1)[:, :k]
    cos = np.take_along_axis(near, at, axis=1)
    weight = np.exp((cos - 1) / HEAT) * (cos > -1)
    share = (weight * marks[at]).sum(1) / np.maximum(weight.sum(1), 1e-12)
    return np.where(cos.max(1) < FAR, 0.0, share), at[np.arange(len(at)), cos.argmax(1)]


# --- the examples -----------------------------------------------------------------------------------------------------
def verdicts_file(env):
    return os.path.join(jobstore.records_dir(env), "title-verdicts.jsonl")


def drops_file(env):
    return os.path.join(jobstore.records_dir(env), "vector-drops.jsonl")


def lines_of(path):
    """A jsonl file's objects; [] with no file. A line that is no object is passed over."""
    out = []
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    out.append(row)
    except OSError:
        pass
    return out


def add_lines(path, rows):
    if rows:
        with open(path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def learn_titles(env, titles, verdict, by):
    """Read titles added to title-verdicts.jsonl, one already there with the same verdict left out; the sift's (by
    "sift") adds only titles not there yet, so it never changes a seeded word. Returns how many."""
    if verdict not in ("open", "drop"):
        raise ValueError(f"verdict {verdict!r}: open or drop")
    held = {jsenv.plain(str(r.get("title") or "")): r.get("verdict") for r in lines_of(verdicts_file(env))}
    new = {jsenv.plain(t): t for t in (" ".join(str(t).split()) for t in titles) if t}
    today = datetime.date.today().isoformat()
    rows = [{"title": t, "verdict": verdict, "by": by, "date": today} for p, t in new.items()
            if held.get(p) != verdict and not (by == "sift" and p in held)]
    add_lines(verdicts_file(env), rows)
    return len(rows)


def graded(st):
    """Every job with its kept fit check: (row, prep), a job graded high or normal, or sent, first among equals."""
    out = []
    for row in st.jobs("all"):
        if row.get("id"):
            try:
                prep = st.held_prep(row, quiet=True)
            except Exception:  # noqa: BLE001 - one unreadable job is one example less
                prep = {}
            out.append((row, prep if isinstance(prep, dict) else {}))
    return out


def verdict_of(row, prep):
    """good (the fit check would apply: high or normal), cut (a long shot or weak), bad (skipped for its fit), or ""
    (no fit check, a closed posting, an old fit with no grade)."""
    grade = str(prep.get("grade") or row.get("grade") or "")
    if prep.get("action") == "apply":
        return "good" if grade in GOOD else "cut" if grade else ""
    if prep.get("action") == "skip" and any(isinstance(g, dict) for g in prep.get("gaps") or []):
        return "bad"
    return ""


# A gap about the place, the pay or the papers is the scripts' and the model's to judge, never a line's meaning.
ELSEWHERE = re.compile(r"(?i)\bpay\b|salar|\bEUR\b|gross|remote|hybrid|on-?site|office|locat|based in|visa|permit|"
                       r"citizen|resid|countr|closed|time ?zone|hires in")


class Judge:
    """The gate for one run: Judge(env, st) reads the examples and works out the limits. title_off and ad_off: why a
    part is off, "" when it is on."""

    def __init__(self, env, st, model=None):
        self.env, self.model = env, model or Model(model_dir(env))
        self.np, self.jobs = self.model.np, graded(st)
        self.title_off, self.ad_off, self.log = "", "", []
        try:
            fit = choices.fit_settings(env)
        except SystemExit:  # the search says it: without the settings no title is kept by a language's name
            fit = {}
        self.langs = fit.get("languages") or {}
        self.work = set(choices.languages_in(", ".join(map(str, fit.get("work_languages") or [])), self.langs))
        for part in ("titles", "ads"):
            try:
                getattr(self, "read_" + part)()
            except Off as why:
                setattr(self, "title_off" if part == "titles" else "ad_off", str(why))
        self.model.keep()

    # titles
    def read_titles(self):
        np, held = self.np, {}
        for row, prep in self.jobs:
            title = " ".join(str(row.get("title") or "").split())
            if title and (verdict_of(row, prep) == "good" or row.get("applied")):
                held[jsenv.plain(title)] = (title, 0)
        for r in lines_of(verdicts_file(self.env)):  # a reader's own word on the title goes last: it counts
            title = " ".join(str(r.get("title") or "").split())
            if title and r.get("verdict") in ("open", "drop"):
                held[jsenv.plain(title)] = (title, int(r["verdict"] == "drop"))
        self.titles = [t for t, _ in held.values()]
        self.dropped = np.array([d for _, d in held.values()], np.float32)
        few = min((self.dropped == 0).sum(), (self.dropped == 1).sum()) if held else 0
        if few < MIN_TITLES:
            raise Off(f"{few} read titles of one verdict, {MIN_TITLES} needed (vectors.py seed)")
        self.tv = self.model(self.titles)
        near = self.tv @ self.tv.T
        np.fill_diagonal(near, -1)
        self.title_own = vote(np, near, self.dropped)[0]
        good = np.sort(self.title_own[self.dropped == 0])
        self.title_limit = float(good[min(len(good) - 1, int(np.ceil(TITLE_KEEP * len(good))) - 1)])

    def names_work(self, title):
        """Whether a title names a language the person has used at work: it is never left out by meaning (0.126.0;
        seen 28 Dec: "Application Developer, Java/Python" beside "Python Developer", which was left out)."""
        return bool(self.work and self.work & set(choices.languages_in(title, self.langs)))

    def titles_out(self, titles):
        """{title: (score, the nearest title left out)} of the titles above the limit, one that names a work language
        never."""
        titles = list(dict.fromkeys(t for t in titles if t.strip()))
        if self.title_off or not titles:
            return {}
        near = self.model(titles) @ self.tv.T
        score, _ = vote(self.np, near, self.dropped)
        like = (near - 2 * (self.dropped == 0)).argmax(1)
        return {t: (round(float(s), 2), self.titles[i]) for t, s, i in zip(titles, score, like)
                if s > self.title_limit and not self.names_work(t)}

    # ads
    def read_ads(self):
        np, texts, marks, owner, ads = self.np, [], [], [], []
        for row, prep in self.jobs:
            verdict = verdict_of(row, prep)
            rows = [r for r in prep.get("requirements") or [] if isinstance(r, dict) and r.get("text")
                    and r.get("level") and r.get("place") != "nice"]
            if not verdict or not (rows or verdict == "bad"):
                continue
            boss = jsenv.plain(str(row.get("employer") or row.get("company") or row["id"]))
            if rows:
                ads.append((len(texts), len(rows), boss, verdict))
            for r in rows:
                # A line the person lacked in an ad worth applying to is no reason to leave another one out.
                texts.append(str(r["text"]))
                marks.append(1 if r["level"] == "absent" and verdict == "bad" else 0 if verdict == "good"
                             or r["level"] != "absent" else -1)
                owner.append(boss)
            for g in prep.get("gaps") or [] if verdict == "bad" else []:
                what = str(g.get("what") or "") if isinstance(g, dict) else ""
                if what and g.get("kind") in ("hard", "stack", "domain") and not jsenv.low(what).startswith("warning") \
                        and not ELSEWHERE.search(what):
                    texts.append(what)
                    marks.append(1)
                    owner.append(boss)
        goods = sum(v == "good" for *_, v in ads)
        if goods < MIN_GOOD_ADS or len(texts) < MIN_LINES:
            raise Off(f"{goods} kept fits graded high or normal ({MIN_GOOD_ADS} needed), {len(texts)} lines "
                      f"({MIN_LINES} needed)")
        vectors, marks, owner = self.model(texts), np.array(marks), np.array(owner)
        use = marks >= 0  # a long shot's missing line says neither
        self.lines = [t for t, u in zip(texts, use) if u]
        self.lv, self.lacked, bosses = vectors[use], marks[use].astype(np.float32), owner[use]
        self.ad_own, self.ad_verdict = [], [v for *_, v in ads]
        for start, count, boss, _ in ads:  # each ad judged without its employer's examples
            near = vectors[start:start + count] @ self.lv.T
            near[:, bosses == boss] = -1
            self.ad_own.append(self.worst(vote(np, near, self.lacked)[0]))
        self.ad_limit = max(s for s, v in zip(self.ad_own, self.ad_verdict) if v == "good")

    def worst(self, shares):
        return float(self.np.sort(shares)[::-1][:3].mean())

    def ad(self, lines):
        """(score, [(share, line, the nearest line the person lacked)] of the three worst) of an ad's lines."""
        near = self.model(lines) @ self.lv.T
        share, _ = vote(self.np, near, self.lacked)
        like = (near - 2 * (self.lacked == 0)).argmax(1)
        order = self.np.argsort(-share)[:3]
        return self.worst(share), [(round(float(share[i]), 2), lines[i], self.lines[like[i]]) for i in order]

    def ad_out(self, text, title=""):
        """(score, the worst lines) of a saved ad above the limit, else None. An ad with fewer than three lines read
        is never left out."""
        lines = ad_lines(text, title)
        if self.ad_off or len(lines) < 3:
            return None
        score, worst = self.ad(lines)
        return (score, worst) if score > self.ad_limit else None

    def note(self, job_id, part, title, score, like):
        """True when the job is to be left out; False for a probe, which goes on. Both are logged (close)."""
        probe = probed(self.env, job_id)
        self.log.append({"date": datetime.date.today().isoformat(), "id": job_id, "part": part,
                         "title": title[:160], "score": round(score, 2), "like": like[:160], "probe": probe})
        return not probe

    def close(self, write=True):
        """The run's drops and probes written, one line a job and part ever (write False: a run that records nothing),
        and its new vectors kept."""
        if write:
            seen = {(r.get("id"), r.get("part")) for r in lines_of(drops_file(self.env))}
            rows = {(r["id"], r["part"]): r for r in self.log if (r["id"], r["part"]) not in seen}
            add_lines(drops_file(self.env), list(rows.values()))
        self.log = []
        self.model.keep()


def ad_lines(text, title=""):
    import fitparse
    return list(dict.fromkeys(" ".join(r["text"].split()) for r in fitparse.parse(text, title)
                              if r["place"] != "nice" and r["text"].strip()))


def probed(env, job_id):
    """The same answer for a job in every run and both parts: a posting let through once is not left out later."""
    return int(hashlib.sha1(str(job_id).encode()).hexdigest()[:8], 16) % 100 < int(choices.value(env, "VECTOR_PROBE")[0])


def gate_on(env):
    """VECTOR_GATE in job-search.env (choices.py, default off). A value not off or on ends the script in one line."""
    return choices.value(env, "VECTOR_GATE")[0] == "on"


def judge(env, st, part):
    """The run's Judge when the gate is on and its part ("titles" or "ads") can judge, else None, with one line that
    says why when the gate is on. A fault never stops a search."""
    if not gate_on(env):
        return None
    try:
        got = Judge(env, st)
        off = got.title_off if part == "titles" else got.ad_off
    except Off as why:
        got, off = None, str(why)
    except Exception as problem:  # noqa: BLE001 - the gate only saves work: without it the model stages read all
        got, off = None, f"a fault ({type(problem).__name__})"
    if off:
        print(f"the vector gate's {part} part is off this run: {off}")
    return None if off else got


# --- commands ---------------------------------------------------------------------------------------------------------
def setup(env, given=""):
    from urllib.error import HTTPError
    folder = model_dir(env)
    if not all(os.path.isfile(os.path.join(folder, name)) for name in PARTS):
        try:
            if given:
                with open(given, "rb") as fh:
                    raw = fh.read()
            else:
                with web.urlopen(URL, timeout=120) as answer:
                    raw = answer.read()
        except OSError as problem:
            code = problem.code if isinstance(problem, HTTPError) else type(problem).__name__
            sys.exit(f"the model could not be read ({code}): nothing written"
                     + ("" if given else "; run setup again in a few minutes"))
        if hashlib.sha256(raw).hexdigest() != SHA256:
            sys.exit("the fetched file is not the pinned one (checksum): nothing written")
        os.makedirs(folder, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(raw)) as jar:
            names = {n.rsplit("/", 1)[-1]: n for n in jar.namelist()}
            for ours, theirs in PARTS.items():
                with open(os.path.join(folder, ours + ".tmp"), "wb") as fh:
                    fh.write(jar.read(names[theirs]))
                os.replace(os.path.join(folder, ours + ".tmp"), os.path.join(folder, ours))
    print(f"model: {folder}")
    try:
        import onnxruntime
        print(f"onnxruntime: {onnxruntime.__version__}")
    except ImportError:
        print("onnxruntime: not installed; the gate stays off until: python -m pip install onnxruntime")


def seed(env, path):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            rows = [line.rstrip("\r\n").split("\t") for line in fh if line.strip()]
    except (OSError, UnicodeDecodeError) as problem:
        sys.exit(f"{path}: not readable ({getattr(problem, 'strerror', '') or type(problem).__name__})")
    if not rows:
        sys.exit(f"{path}: no title in it: nothing added")
    for n, row in enumerate(rows, 1):
        if len(row) != 2 or jsenv.low(row[1]).strip() not in ("open", "drop"):
            sys.exit(f"{path}: line {n} is not <title><tab>open|drop: nothing added")
    for verdict in ("open", "drop"):
        added = learn_titles(env, [t for t, v in rows if jsenv.low(v).strip() == verdict], verdict, "seed")
        print(f"{verdict}: {added} titles added")


def auc(np, score, bad):
    """The share of (bad, good) pairs in the right order, a tie a half."""
    good, wrong = np.sort(score[~bad]), score[bad]
    return float((np.searchsorted(good, wrong, "left") + np.searchsorted(good, wrong, "right")).sum()
                 / (2 * len(good) * len(wrong)))


def bench(env, got):
    np = got.np
    if got.title_off:
        print(f"titles: off, {got.title_off}")
    else:
        import cascade
        import collect_postings as cp
        bad = got.dropped == 1
        out = (got.title_own > got.title_limit) & ~np.array([got.names_work(t) for t in got.titles])
        rules, software = cp.title_rules(env), cascade.software_profile(env, choices.fit_settings(env))
        words = np.array([bool(cp.title_out(t, rules, software)) for t in got.titles])
        print(f"titles: {(~bad).sum()} open, {bad.sum()} drop, AUC {auc(np, got.title_own, bad):.2f}; keeps "
              f"{(~bad & ~out).sum()} of {(~bad).sum()}, leaves out {(bad & out).sum()} of {bad.sum()}; the title "
              f"rules keep {(~bad & ~words).sum()} of {(~bad).sum()}, leave out {(bad & words).sum()} of {bad.sum()}")
    if got.ad_off:
        print(f"ads: off, {got.ad_off}")
    else:
        score, verdict = np.array(got.ad_own), np.array(got.ad_verdict)
        good, out = verdict == "good", score > got.ad_limit
        print(f"ads: {good.sum()} high or normal, {(verdict == 'cut').sum()} long shots or weak, "
              f"{(verdict == 'bad').sum()} skipped, AUC {auc(np, score, ~good):.2f}; leaves out "
              f"{(out & (verdict == 'cut')).sum()} and {(out & (verdict == 'bad')).sum()}, of the high or normal "
              f"{(out & good).sum()}")


def show(env, got, what, title):
    if os.path.isfile(what):
        if got.ad_off:
            sys.exit(f"ads: off, {got.ad_off}")
        import fetch_jd
        lines = ad_lines(fetch_jd.body(what), title)
        if not lines:
            sys.exit("no requirement line read: the gate never leaves this ad out")
        score, worst = got.ad(lines)
        print(f"score {score:.2f}, limit {got.ad_limit:.2f}: "
              f"{'left out' if len(lines) >= 3 and score > got.ad_limit else 'goes on'}")
        for share, line, like in worst:
            print(f"{share:.2f} | {line} | like: {like}")
        return
    if got.title_off:
        sys.exit(f"titles: off, {got.title_off}")
    near = got.model([what]) @ got.tv.T
    score = float(vote(got.np, near, got.dropped)[0][0])
    kept = " (it names a work language)" if got.names_work(what) else ""
    print(f"score {score:.2f}, limit {got.title_limit:.2f}: "
          f"{'left out' if score > got.title_limit and not kept else 'goes on' + kept}")
    for i in got.np.argsort(-near[0])[:5]:
        print(f"{near[0][i]:.2f} | {'drop' if got.dropped[i] else 'open'} | {got.titles[i]}")


def probe(env, st):
    rows = [r for r in lines_of(drops_file(env)) if r.get("probe")]
    jobs = {str(j.get("id")): j for j in st.jobs("all")}
    for part in ("title", "ad"):
        ids = [r["id"] for r in rows if r.get("part") == part]
        said = [verdict_of(jobs[i], st.held_prep(jobs[i], quiet=True) or {}) for i in ids if i in jobs]
        print(f"{part}s: probed {len(ids)}, graded {sum(map(bool, said))}, high or normal {said.count('good')}")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args, opts = sys.argv[1:], {"--env": None, "--title": ""}
    for key in opts:
        while key in args:
            i = args.index(key)
            if i + 1 >= len(args):
                sys.exit(f"{key} takes a value: " + cli.usage(__doc__, __file__))
            opts[key] = args[i + 1]
            del args[i:i + 2]
    counts = {"setup": (1, 2), "seed": (2,), "bench": (1,), "show": (2,), "probe": (1,)}
    if not args or len(args) not in counts.get(args[0], ()):
        sys.exit(cli.usage(__doc__, __file__))
    env = jsenv.load(opts["--env"], __file__)
    if args[0] == "setup":
        return setup(env, *args[1:])
    if args[0] == "seed":
        return seed(env, args[1])
    st = jobstore.open(env)
    if args[0] == "probe":
        return probe(env, st)
    try:
        got = Judge(env, st)
    except Off as why:
        sys.exit(f"the vector gate cannot run: {why}")
    bench(env, got) if args[0] == "bench" else show(env, got, args[1], opts["--title"])


if __name__ == "__main__":
    main()
