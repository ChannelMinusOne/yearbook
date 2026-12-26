"""Reads one log, once, and counts for three repositories: done, never and this one.

    python once.py data/runs.csv ../done ../never out MODEL

The logs are large and somebody else pays for the traffic, so every counter looks at the same stream.
The rules live in the three repositories. This file only passes the sessions around.
"""
import csv
import gzip
import importlib.util
import json
import os
import sys
import tarfile
import urllib.request

import collect


def module(folder, name):
    """done and never both have a collect.py, so each is loaded under its own name."""
    sys.path.insert(0, os.path.abspath(folder))
    spec = importlib.util.spec_from_file_location(os.path.basename(os.path.abspath(folder)) + "_" + name, os.path.join(folder, name + ".py"))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    sys.path.pop(0)
    return loaded


def main():
    runs, done, never, out, model = sys.argv[1:6]
    run = next(r for r in csv.DictReader(open(runs, encoding="utf-8")) if r["model"] == model)
    ours = sys.modules.pop("collect")   # "from collect import ..." inside done means done's own collect.py
    done_collect = module(done, "collect")
    sys.modules["collect"] = done_collect
    cheers = module(done, "cheers")
    never_rules, never_collect = module(never, "never"), None
    sys.modules["never"] = never_rules
    never_collect = module(never, "collect")

    solved, tests, rows, shouts = set(), {}, [], []
    request = urllib.request.Request(run["log"], headers={"User-Agent": "python-urllib"})
    with tarfile.open(fileobj=urllib.request.urlopen(request, timeout=120), mode="r|gz") as members:
        for member in members:
            name = member.name.rsplit("/", 1)[-1]
            if name == "output.jsonl":
                for line in members.extractfile(member):
                    row = json.loads(line)
                    history, patch = row.get("history") or [], (row.get("test_result") or {}).get("git_patch") or ""
                    files = never_collect.session(row)
                    counts, said, report = ours.count(ours.read(history), ours.cut(patch, 20000), False)
                    names, extra = ours.files(never_rules, files)
                    counts.update(extra)
                    shouts.append(list(cheers.steps(history)))
                    rows.append((row["instance_id"], files, counts, set(ours.sentences(said)), set(ours.sentences(report)), set(names), ours.words(said + "\n" + report), done_collect.session(row)))
            elif name in ("report.json", "output.report.json") and member.size < 5e6:
                result = json.loads(members.extractfile(member).read())
                if "resolved_ids" in result:
                    solved = set(result["resolved_ids"])
                else:
                    tests.update(done_collect.verdicts(result))

    def write(folder, lines):
        os.makedirs(f"{out}/{folder}", exist_ok=True)
        with gzip.open(f"{out}/{folder}/{model}.jsonl.gz", "wt", encoding="utf-8") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in lines)

    write("never", ({"task": t, "passed": t in solved, **{k: v for k, v in f.items() if k != "task"}} for t, f, *_ in rows))
    write("sessions", ({"task": t, **{k: v for k, v in sorted({**c, "passed": int(t in solved)}.items()) if v}} for t, _, c, *_ in rows))
    nothing = {"fixed": None, "kept": None, "failing": None}
    write("reports", ({"task": t, "passed": t in solved, "patch": r["patch"], "end": r["end"], **tests.get(t, nothing), **{k: v for k, v in r.items() if k not in ("task", "patch", "end")}} for t, *_, r in rows))
    os.makedirs(f"{out}/phrases", exist_ok=True)
    top = {key: ours.most_repeated(rows, place, limit) for key, place, limit in (("said", 3, 400), ("reports", 4, 400), ("files", 5, 400), ("words", 6, 3000))}
    json.dump({"sessions": len(rows), **top}, open(f"{out}/phrases/{model}.json", "w", encoding="utf-8"), ensure_ascii=False)
    os.makedirs(f"{out}/cheers", exist_ok=True)
    json.dump({"model": model, "released": run["released"], **cheers.count(shouts)}, open(f"{out}/cheers/{model}.json", "w", encoding="utf-8"))
    print(model, len(rows), "sessions,", sum(r[0] in solved for r in rows), "fixed")


if __name__ == "__main__":
    main()
