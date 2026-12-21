"""Move jobs.json from version 1 to version 2 (0.120.0, layoutv2.py; references/layout-v2.md): the index in jobs.json,
each application's own record in jobs/<id>.json, the employers' research in employers.json, a note held once.

python -I normalize_records.py plan [--env <job-search.env> | --jobs <jobs.json>] [--out <folder>]
                                     build version 2 from jobs.json (the env's, or --jobs: any copy) into --out
                                     (default: a temp folder, deleted after), read it back and compare it with
                                     the file it read: every top part, every employer and every row, in order;
                                     print the sizes; nothing written beside jobs.json; exit 1 when it differs.
                                     Example: "ok plan: 267 jobs, 1173 employers; jobs.json 1570596 -> 102304
                                     bytes (index); ..."
python -I normalize_records.py apply [--env <job-search.env>]
                                     plan's build and check, then under jobs.json's lock, its base checked:
                                     employers.json and jobs/<id>.json written, jobs.json kept as jobs.v1.json
                                     beside it, jobs.json replaced by the index, read back through recordlib, one
                                     change-log line. jobs.json already version 2: "nothing to do", exit 0; a
                                     jobs.v1.json already there: refused (done or back first), nothing written
python -I normalize_records.py back [--env <job-search.env>]
                                     version 2 to version 1 under the lock: jobs.json written whole as version 1
                                     from the files as they are now (every write since apply kept), then
                                     employers.json, jobs/ and jobs.v1.json removed; version 1: nothing to do
python -I normalize_records.py done [--env <job-search.env>]
                                     jobs.v1.json removed once jobs.json is version 2 and reads (the person's word
                                     that the new files work)
Every path comes from job-search.env (JOBS, else jobs.json beside TRACKER). Exit 0 ok, 1 refused, 3 STALE.
"""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cli  # noqa: E402
import jsenv  # noqa: E402
import layoutv2  # noqa: E402
import recordlib  # noqa: E402

SCRIPT = "normalize_records.py"
V1_COPY = "jobs.v1.json"


def _read(path, shown):
    """jobs.json's bytes: a missing or unreadable file is one line, exit 1."""
    raw = recordlib._read(path)
    if raw is None:
        raise SystemExit(f"{shown} does not exist: nothing to move (the old layout: migrate_records.py first)")
    return raw


def _json(raw, shown):
    try:
        return json.loads(raw.decode("utf-8-sig"))
    except ValueError as problem:
        raise SystemExit(f"{shown} is no valid JSON ({type(problem).__name__}): put it right from its last good copy")


def build(data, out):
    """Version 2's files of data into out; returns {name: bytes} written (jobs.json, employers.json, jobs/<id>.json)."""
    index, details, employers = layoutv2.split(data)
    files = {"jobs.json": layoutv2.text(index).encode("utf-8")}
    if employers is not None:
        files[layoutv2.EMPLOYERS_FILE] = layoutv2.text(employers).encode("utf-8")
    for job_id, detail in details.items():
        if detail is not None:
            files[layoutv2.detail_rel(job_id)] = layoutv2.text(detail).encode("utf-8")
    for name, raw in files.items():
        path = os.path.join(out, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(raw)
    return files


def compare(old, new):
    """The first difference between two version 1 datas, in words; "" for none (order of each part too)."""
    for part in ("version", "_about", "one_verdict", "processes"):
        if old.get(part) != new.get(part) or (part in old) != (part in new):
            return f"{part} differs"
    for part in ("employers", "jobs"):
        a, b = old.get(part) or {}, new.get(part) or {}
        if (part in old) != (part in new):
            return f"{part}: there in one only"
        if list(a) != list(b):
            return f"{part}: another order or other names"
        for key in a:
            if a[key] != b[key]:
                return f"{part}.{key} differs"
    return ""


def plan(raw, out, shown="jobs.json"):
    """(report, files) of version 2 built from raw (jobs.json's bytes) into out, read back and compared."""
    data = _json(raw, shown)
    if layoutv2.is_v2(data):
        return None, {}
    if not isinstance(data, dict) or data.get("version") != layoutv2.V1:
        raise SystemExit(f"jobs.json is version {data.get('version') if isinstance(data, dict) else '?'}: this script "
                         "moves version 1 only")
    files = build(data, out)
    back = layoutv2.decode(_json(files["jobs.json"], "the built jobs.json"), out)
    diff = compare(data, back)
    if diff:
        raise SystemExit(f"plan: read back differs from jobs.json: {diff}: nothing written")
    details = [r for n, r in files.items() if n.startswith(layoutv2.DETAIL_DIR + "/")]
    refs = sum(1 for n, r in files.items() if n.startswith(layoutv2.DETAIL_DIR + "/")
               and isinstance(_json(r, n)["row"].get("note"), int))
    sizes = sorted(len(r) for r in details)
    report = (f"{len(data.get('jobs') or {})} jobs, {len(data.get('employers') or {})} employers; jobs.json {len(raw)} "
              f"-> {len(files['jobs.json'])} bytes (index); {layoutv2.EMPLOYERS_FILE} "
              f"{len(files.get(layoutv2.EMPLOYERS_FILE, b''))} bytes; {len(details)} jobs/<id>.json, "
              f"{sum(sizes)} bytes (largest {sizes[-1] if sizes else 0}); {refs} notes held once (in history)")
    return report, files


def records_of(env):
    path = recordlib.path(env, "jobs")
    return path, os.path.dirname(os.path.abspath(path))


def cmd_plan(args):
    out = args.get("--out")
    if args.get("--jobs"):
        path = shown = args["--jobs"]
    else:
        env = jsenv.load(args.get("--env"), __file__)
        path = records_of(env)[0]
        shown = recordlib.shown(env, path)
    raw = _read(path, shown)
    keep = bool(out)
    out = out or tempfile.mkdtemp(prefix="cenk-jobs-v2-")
    if keep and os.path.exists(os.path.join(out, "jobs.json")):
        sys.exit(f"plan: {out} already holds a jobs.json: name an empty folder")
    try:
        report, _ = plan(raw, out, shown)
    finally:
        if not keep:
            shutil.rmtree(out, ignore_errors=True)
    if report is None:
        print("nothing to do: jobs.json is version 2")
        return 0
    print(f"ok plan: {report}" + (f"; built in {out}" if keep else ""))
    return 0


def cmd_apply(args):
    env = jsenv.load(args.get("--env"), __file__)
    path, records = records_of(env)
    copy_path = os.path.join(records, V1_COPY)
    with recordlib.locked(env, path):
        raw = _read(path, recordlib.shown(env, path))
        base = recordlib._sha(raw)
        if layoutv2.is_v2(_json(raw, recordlib.shown(env, path))):
            print("nothing to do: jobs.json is version 2")
            return 0
        if os.path.exists(copy_path):
            sys.exit(f"apply: {V1_COPY} is there already: run done or back first; nothing written")
        stage = tempfile.mkdtemp(prefix="cenk-jobs-v2-")
        try:
            report, files = plan(raw, stage, recordlib.shown(env, path))
        finally:
            shutil.rmtree(stage, ignore_errors=True)
        recordlib.check_base(env, "jobs", base)
        written = []
        try:
            for name, data in files.items():  # the side files first, then the copy, then the index
                if name == "jobs.json":
                    continue
                recordlib._write_side(os.path.join(records, *name.split("/")), data)
                written.append(name)
            recordlib._write_side(copy_path, raw)
            written.append(V1_COPY)
            recordlib._write_side(path, files["jobs.json"])
        except OSError as problem:
            recordlib.not_written(env, path, problem, [os.path.join(records, n) for n in written])
    recordlib._log(env, SCRIPT, path, [])
    back = recordlib.load(env, "jobs")[0]  # the store's own reader, version 2's files
    diff = compare(_json(raw, recordlib.shown(env, path)), back)
    if diff:
        sys.exit(f"apply: read back through recordlib differs: {diff}: run back to return to version 1")
    print(f"ok apply: {report}; version 1 kept as {V1_COPY} (done removes it, back returns to it)")
    return 0


def cmd_back(args):
    env = jsenv.load(args.get("--env"), __file__)
    path, records = records_of(env)
    with recordlib.locked(env, path):
        raw = _read(path, recordlib.shown(env, path))
        if not layoutv2.is_v2(_json(raw, recordlib.shown(env, path))):
            print("nothing to do: jobs.json is version 1")
            return 0
        data = recordlib.load(env, "jobs")[0]
        recordlib._write_side(path, layoutv2.text(data).encode("utf-8"))
    recordlib._log(env, SCRIPT, path, [])
    recordlib.retried_remove(layoutv2.employers_path(records))
    shutil.rmtree(os.path.join(records, layoutv2.DETAIL_DIR), ignore_errors=True)
    recordlib.retried_remove(os.path.join(records, V1_COPY))
    print("ok back: jobs.json is version 1 again, with every write since apply")
    return 0


def cmd_done(args):
    env = jsenv.load(args.get("--env"), __file__)
    path, records = records_of(env)
    raw = _read(path, recordlib.shown(env, path))
    if not layoutv2.is_v2(_json(raw, recordlib.shown(env, path))):
        sys.exit("done: jobs.json is not version 2: nothing removed")
    recordlib.load(env, "jobs")  # it reads: else its own line, exit 1
    copy_path = os.path.join(records, V1_COPY)
    if not os.path.exists(copy_path):
        print(f"nothing to do: no {V1_COPY}")
        return 0
    recordlib.retried_remove(copy_path)
    print(f"ok done: {V1_COPY} removed")
    return 0


def main(argv):
    for stream in (sys.stdout, sys.stderr):  # a cp1252 console: a name outside it printed as "?", never a fault
        stream.reconfigure(errors="replace")
    cli.helped(__doc__, __file__)
    rest, args = argv[1:], {}
    for flag in ("--env", "--jobs", "--out"):
        if flag in rest:
            i = rest.index(flag)
            if i + 1 >= len(rest) or rest[i + 1].startswith("--"):
                sys.exit(cli.usage(__doc__, __file__))
            args[flag] = rest[i + 1]
            del rest[i:i + 2]
    commands = {"plan": cmd_plan, "apply": cmd_apply, "back": cmd_back, "done": cmd_done}
    if len(rest) != 1 or rest[0] not in commands or (rest[0] != "plan" and ("--jobs" in args or "--out" in args)) \
            or ("--jobs" in args and "--env" in args):
        sys.exit(cli.usage(__doc__, __file__))
    try:
        return commands[rest[0]](args)
    except layoutv2.Fault as problem:
        sys.exit(str(problem))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
