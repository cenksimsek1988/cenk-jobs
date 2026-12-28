"""The title gate: a posting's title compared by meaning with titles somebody read before, to leave out only.

A title is left out when the K read titles nearest to it were mostly left out by a reader. The limit is worked out
from the person's own examples, each judged without itself, so that TITLE_KEEP of the ones worth opening stay. Never
left out: a title that holds one of the roles the person looks for (ROLE_TERMS, "cto" but not "lead" alone) or a
language they work in, and one far from every example. VECTOR_GATE=on switches it on; without the model, onnxruntime or
enough examples it is off for the run, with one line, and every title goes on.

vectors.py setup [<jar>]       fetches the model once (all-MiniLM-L6-v2, 90 MB, Apache 2.0, its checksum pinned)
vectors.py seed <file>         adds read titles: <title><tab>open|drop, one a line
vectors.py bench               how well it does on the person's own examples, counts only
vectors.py show "<title>"      the score, the limit and the nearest examples of one title
vectors.py probe               what the fit check said of the titles let through on purpose (VECTOR_PROBE percent)

apply/title-verdicts.jsonl holds the read titles, apply/vector-drops.jsonl each title left out or probed. The model
and the vectors already worked out stay on this computer (VECTOR_MODEL_DIR)."""

import argparse
import hashlib
import io
import json
import os
import sys
import unicodedata
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import choices  # noqa: E402
import grade  # noqa: E402
import jsenv  # noqa: E402
import model as words  # noqa: E402
import places  # noqa: E402
import store  # noqa: E402
import web  # noqa: E402

MODEL = "all-minilm-l6-v2"
URL = ("https://repo1.maven.org/maven2/dev/langchain4j/langchain4j-embeddings-all-minilm-l6-v2/1.25.0-beta35/"
       "langchain4j-embeddings-all-minilm-l6-v2-1.25.0-beta35.jar")  # fmt: skip
SHA256 = "bdd7aac13a90ab2b07a0d2be33b4f6a25855165b6e7206435811969d2e3d810e"
PARTS = {"model.onnx": MODEL + ".onnx", "tokenizer.json": MODEL + "-tokenizer.json"}  # our name: the jar's
MAX_TOKENS = 160
K, HEAT = 15, 0.05  # the neighbours read, and how fast a farther one counts less
FAR = 0.35  # a title whose nearest example is farther than this cosine is judged by none
TITLE_KEEP = 0.98
MIN_TITLES = 40  # read titles of each verdict
LEVELS = ("lead", "senior", "staff", "principal", "head", "director", "manager")  # a rank, no role of its own
SURE = ("forms_out", "low")  # the title rules whose word still decides while the gate is on (collect_postings.py)


class Off(Exception):
    """Why the gate cannot run: one line."""


# --- the model ---


def model_dir(env):
    own = env.path("VECTOR_MODEL_DIR") if env.get("VECTOR_MODEL_DIR") else ""
    return own or os.path.join(os.path.expanduser("~"), ".cache", "cenk-jobs", MODEL)


class Words:
    """The model's own way to cut a text into its vocabulary (BERT WordPiece), so that no tokenizer package is needed.
    Example: "Terraform" is terra, ##form."""

    def __init__(self, file):
        with open(file, encoding="utf-8-sig") as f:
            self.vocab = json.load(f)["model"]["vocab"]

    @staticmethod
    def split(text):
        out = []
        for ch in unicodedata.normalize("NFD", jsenv.low(text)):
            kind = unicodedata.category(ch)
            if kind[0] == "P" or ord(ch) < 128 and not ch.isalnum() and not ch.isspace() or 0x4E00 <= ord(ch) <= 0x9FFF:
                out.append(f" {ch} ")
            elif ch.isspace():
                out.append(" ")
            elif kind != "Mn" and kind[0] != "C":
                out.append(ch)
        return "".join(out).split()

    def pieces(self, word):
        """A word's longest known pieces from its start on; [UNK] when a part of it is in no vocabulary."""
        start, out = 0, []
        while start < len(word):
            ends = range(len(word), start, -1)
            end = next((e for e in ends if ("##" if start else "") + word[start:e] in self.vocab), 0)
            if not end:
                return [self.vocab["[UNK]"]]
            out.append(self.vocab[("##" if start else "") + word[start:end]])
            start = end
        return out

    def ids(self, text):
        out = [i for word in self.split(text)[:MAX_TOKENS] for i in self.pieces(word[:100])]
        return [self.vocab["[CLS]"], *out[: MAX_TOKENS - 2], self.vocab["[SEP]"]]


class Model:
    """Texts to unit vectors, each worked out once a computer (vectors.npz beside the model, by the text's hash)."""

    def __init__(self, folder):
        try:
            import numpy
            import onnxruntime
        except ImportError as fault:
            raise Off(f"{fault.name} is not installed (python -m pip install onnxruntime)") from None
        files = [os.path.join(folder, name) for name in PARTS]
        if not all(map(os.path.isfile, files)):
            raise Off("its model is not on this computer (vectors.py setup)")
        self.np, options = numpy, onnxruntime.SessionOptions()
        options.intra_op_num_threads = min(4, os.cpu_count() or 1)
        try:
            self.run = onnxruntime.InferenceSession(files[0], options, providers=["CPUExecutionProvider"])
            self.words = Words(files[1])
        except Exception as fault:  # noqa: BLE001 (onnxruntime's own classes: a damaged file)
            raise Off(f"its model cannot be read ({type(fault).__name__}): vectors.py setup") from None
        self.file, self.known, self.new = os.path.join(folder, "vectors.npz"), {}, False
        try:
            with numpy.load(self.file, allow_pickle=False) as kept:
                self.known = dict(zip(kept["keys"].tolist(), kept["vectors"], strict=True))
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            pass  # none kept yet, or a file cut short: worked out again

    def __call__(self, texts):
        keys = [hashlib.sha1(t.encode("utf-8", "replace")).hexdigest() for t in texts]
        new = {k: t for k, t in zip(keys, texts, strict=True) if k not in self.known}
        todo = sorted(new.items(), key=lambda kt: len(kt[1]))
        for at in range(0, len(todo), 64):
            self._work_out(todo[at : at + 64])
        return self.np.array([self.known[k] for k in keys], self.np.float32).reshape(len(keys), -1)

    def _work_out(self, part):
        np, rows = self.np, [self.words.ids(text) for _, text in part]
        wide = max(map(len, rows))
        ids = np.array([row + [0] * (wide - len(row)) for row in rows], np.int64)
        mask = np.array([[1] * len(row) + [0] * (wide - len(row)) for row in rows], np.int64)
        feed = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        takes = {i.name for i in self.run.get_inputs()}
        hidden = self.run.run(None, {k: v for k, v in feed.items() if k in takes})[0]
        mean = (hidden * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
        mean = (mean / np.linalg.norm(mean, axis=1, keepdims=True)).astype(np.float32)
        self.known.update(zip([key for key, _ in part], mean, strict=True))
        self.new = True

    def keep(self):
        """The vectors of this run, kept for the next; a folder that cannot be written costs time only."""
        temporary = f"{self.file}.{os.getpid()}.npz"
        if self.new:
            try:
                keys, rows = list(self.known), list(self.known.values())
                self.np.savez(temporary, keys=self.np.array(keys), vectors=self.np.array(rows))
                os.replace(temporary, self.file)
                self.new = False
            except OSError:
                pass


def vote(np, near, marks):
    """Each row's share of its K nearest examples that are marked. near: rows x examples of cosines, an example not to
    be read at -1. A row far from every example: 0."""
    k = min(K, near.shape[1])
    at = np.argpartition(-near, k - 1, axis=1)[:, :k]
    cos = np.take_along_axis(near, at, axis=1)
    weight = np.exp((cos - 1) / HEAT) * (cos > -1)
    share = (weight * marks[at]).sum(1) / np.maximum(weight.sum(1), 1e-12)
    return np.where(cos.max(1) < FAR, 0.0, share)


# --- the examples ---


def verdicts_file(env):
    return os.path.join(store.folder(env), "title-verdicts.jsonl")


def drops_file(env):
    return os.path.join(store.folder(env), "vector-drops.jsonl")


def lines_of(file):
    if not os.path.isfile(file):
        return []
    with open(file, encoding="utf-8-sig") as f:
        return [json.loads(line) for line in f if line.strip()]


def add_lines(file, rows):
    with open(file, "a", encoding="utf-8", newline="\n") as f:
        f.write("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


def learn_titles(env, titles, verdict, by):
    """Read titles (verdict open or drop) as examples, how many were new. The cheap check's word (by "sift") adds only
    titles nobody judged yet: it never changes a person's."""
    held = {jsenv.plain(row["title"]): row["verdict"] for row in lines_of(verdicts_file(env))}
    new = {jsenv.plain(t): " ".join(t.split()) for t in titles}
    rows = [{"title": t, "verdict": verdict, "by": by, "date": words.today()} for key, t in new.items()
            if held.get(key) != verdict and not (by == "sift" and key in held)]  # fmt: skip
    add_lines(verdicts_file(env), rows)
    return len(rows)


def verdict_of(job):
    """good (graded high or normal), cut (a long shot or weak), bad (skipped for its fit), "" (no fit check)."""
    prep, word = job.get("prep") or {}, job.get("grade") or (job.get("prep") or {}).get("grade") or ""
    if prep.get("action") == "apply":
        return "good" if word in ("high", "normal") else "cut" if word else ""
    return "bad" if prep.get("action") == "skip" and prep.get("gaps") else ""


class Judge:
    """The gate of one run. Raises Off when it has too few examples."""

    def __init__(self, env, rec, model=None):
        self.env, self.log = env, []
        self.roles = [role for role in places.terms(env.get("ROLE_TERMS")) if role not in LEVELS]
        self.work = grade.work_languages(env)
        held = {}
        for job in rec.all.values():
            title = " ".join(job["title"].split())
            if job.get("applied") or verdict_of(job) == "good":
                held[jsenv.plain(title)] = (title, 0)
        for row in lines_of(verdicts_file(env)):  # a reader's own word on the title goes last: it counts
            held[jsenv.plain(row["title"])] = (row["title"], int(row["verdict"] == "drop"))
        dropped = sum(mark for _, mark in held.values())
        fewer = min(dropped, len(held) - dropped)
        if fewer < MIN_TITLES:
            raise Off(f"{fewer} read titles of one verdict, {MIN_TITLES} needed (vectors.py seed)")
        self.model = model or Model(model_dir(env))
        np = self.np = self.model.np
        self.titles = [title for title, _ in held.values()]
        self.dropped = np.array([mark for _, mark in held.values()], np.float32)
        self.vectors = self.model(self.titles)
        near = self.vectors @ self.vectors.T
        np.fill_diagonal(near, -1)
        self.own = vote(np, near, self.dropped)  # each example judged without itself
        good = np.sort(self.own[self.dropped == 0])
        self.limit = float(good[int(np.ceil(TITLE_KEEP * len(good))) - 1])

    def safe(self, title):
        """A title that is never left out: it holds a role the person looks for, or a language they work in."""
        return places.has_words(title, self.roles) or bool(self.work & grade.stacks_in(title))

    def titles_out(self, titles):
        """{title: (score, the nearest title left out)} of those over the limit."""
        titles = [t for t in dict.fromkeys(titles) if t.strip() and not self.safe(t)]
        if not titles:
            return {}
        near = self.model(titles) @ self.vectors.T
        like = (near - 2 * (self.dropped == 0)).argmax(1)
        rows = zip(titles, vote(self.np, near, self.dropped), like, strict=True)
        return {t: (round(float(score), 2), self.titles[i]) for t, score, i in rows if score > self.limit}

    def note(self, job_id, part, title, score, like):
        """True when the posting is left out; False for a probe, which goes on: what the fit check says of those is the
        gate's real error. Both are logged. The same posting gets the same answer in every run."""
        share = int(choices.value(self.env, "VECTOR_PROBE")[0])
        probe = int(hashlib.sha1(job_id.encode()).hexdigest()[:8], 16) % 100 < share
        row = {"date": words.today(), "id": job_id, "part": part, "title": title[:160], "score": score}
        self.log.append({**row, "like": like[:160], "probe": probe})
        return not probe

    def close(self, write=True):
        """The run's drops and probes written, one line a posting ever, and its new vectors kept."""
        if write:
            seen = {row["id"] for row in lines_of(drops_file(self.env))}
            add_lines(drops_file(self.env), {row["id"]: row for row in self.log if row["id"] not in seen}.values())
        self.log = []
        self.model.keep()


def gate_on(env):
    return choices.value(env, "VECTOR_GATE")[0] == "on"


def judge(env, rec):
    """The run's Judge; None when the gate is off, or cannot run, with one line that says why."""
    try:
        return Judge(env, getattr(rec, "rec", rec)) if gate_on(env) else None
    except Off as why:
        print(f"the title gate is off this run: {why}")
        return None


# --- commands ---


def setup(env, given=""):
    folder = model_dir(env)
    if not all(os.path.isfile(os.path.join(folder, name)) for name in PARTS):
        try:
            with open(given, "rb") if given else web.urlopen(URL, timeout=120) as f:
                raw = f.read()
        except OSError as fault:
            sys.exit(f"the model could not be read ({type(fault).__name__}): nothing written")
        if hashlib.sha256(raw).hexdigest() != SHA256:
            sys.exit("the file is not the pinned one (checksum): nothing written")
        os.makedirs(folder, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(raw)) as jar:
            inside = {name.rsplit("/", 1)[-1]: name for name in jar.namelist()}
            for ours, theirs in PARTS.items():
                with open(os.path.join(folder, ours + ".tmp"), "wb") as f:
                    f.write(jar.read(inside[theirs]))
                os.replace(os.path.join(folder, ours + ".tmp"), os.path.join(folder, ours))
    print(f"model: {folder}")
    try:
        Model(folder)
    except Off as why:
        print(f"the gate stays off: {why}")


def seed(env, file):
    with open(file, encoding="utf-8-sig") as f:
        rows = [line.rstrip("\r\n").split("\t") for line in f if line.strip()]
    bad = next((n for n, row in enumerate(rows, 1) if len(row) != 2 or row[1].strip() not in ("open", "drop")), 0)
    if bad:
        sys.exit(f"{file}: line {bad} is not <title><tab>open|drop: nothing added")
    for verdict in ("open", "drop"):
        print(f"{verdict}: {learn_titles(env, [t for t, v in rows if v.strip() == verdict], verdict, 'seed')} added")


def bench(env, got):
    bad = got.dropped == 1
    out = (got.own > got.limit) & ~got.np.array([got.safe(t) for t in got.titles])
    kept, dropped = (~bad & ~out).sum(), (bad & out).sum()
    print(f"worth opening: keeps {kept} of {(~bad).sum()}; not worth it: leaves out {dropped} of {bad.sum()}")


def show(env, got, title):
    near = got.model([title]) @ got.vectors.T
    score = float(vote(got.np, near, got.dropped)[0])
    said = "never left out" if got.safe(title) else "left out" if score > got.limit else "goes on"
    print(f"score {score:.2f}, limit {got.limit:.2f}: {said}")
    for i in got.np.argsort(-near[0])[:5]:
        print(f"{near[0][i]:.2f} | {'drop' if got.dropped[i] else 'open'} | {got.titles[i]}")


def probe(env, rec):
    ids = [row["id"] for row in lines_of(drops_file(env)) if row.get("probe")]
    said = [verdict_of(rec.job(i)) for i in ids if rec.job(i)]
    print(f"let through on purpose {len(ids)}, graded {sum(map(bool, said))}, high or normal {said.count('good')}")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--env")
    parser.add_argument("command", choices=("setup", "seed", "bench", "show", "probe"))
    parser.add_argument("what", nargs="?", default="", help="the jar, the file or the title")
    a = parser.parse_args(argv)
    env = jsenv.load(a.env, __file__)
    if a.command in ("seed", "show") and not a.what:
        parser.error(f"{a.command} takes one more word")
    if a.command in ("setup", "seed"):
        return {"setup": setup, "seed": seed}[a.command](env, a.what)
    rec = store.read(env)
    if a.command == "probe":
        return probe(env, rec)
    try:
        got = Judge(env, rec)
    except Off as why:
        sys.exit(f"the title gate cannot run: {why}")
    return bench(env, got) if a.command == "bench" else show(env, got, a.what)


if __name__ == "__main__":
    main(sys.argv[1:])
