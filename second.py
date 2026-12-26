"""A second count for the yearbook. It shares no code with collect.py and reads the original log on its own.

    python second.py ADDRESS out.json

One archive goes in as a stream, one JSON file with the averages comes out."""
import json
import re
import statistics
import sys
import tarfile
import urllib.request

EDITS = ("str_replace", "insert", "undo_edit")
SIDE = re.compile(r"(^|/)(tests?|testing)/|(^|/)(test_|repro|demo|verify|check|debug|example|conftest)[^/]*$|_tests?\.\w+$|(^|/)tests?\.\w+$|\.(md|rst|txt)$", re.I)
MADE = re.compile(r"""(?:(?<![0-9&>])>{1,2}|\btee(?:\s+-a)?)\s*["']?([\w./~$+-]+\.(?:py|sh|md|rst))\b""")
OOPS = re.compile(r"\bwh?oops\b|\boops\b", re.I)
CHEERS = re.compile(r"(?<![\w-])(?:Perfect|Excellent|Great)!")
PARTY, TICKS = "\N{PARTY POPPER}", "✅✓✔"


def flat(x):
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        return flat(x.get("text") or x.get("content") or "")
    return "\n".join(filter(None, map(flat, x or [])))


def thinking(e):
    """The thinking is stored in up to three places, sometimes in two at once. We take the longest one and remember when there was a second."""
    places = [flat(e.get("reasoning_content")), "\n".join(b.get("thinking") or "" for b in e.get("thinking_blocks") or [] if isinstance(b, dict)),
              flat((e.get("responses_reasoning_item") or {}).get("content")) or flat((e.get("responses_reasoning_item") or {}).get("summary"))]
    full = [p for p in places if p.strip()]
    best = max(full, key=len, default="")
    half = len(best) // 2
    twice = len(best) > 40 and best[:half].strip() == best[half:].strip()
    return best[:half] if twice else best, len(full) > 1, twice


def session(row):
    c = dict(steps=0, words=0, spoke=0, thinking=0, oops_said=0, oops_thought=0, cheers=0, perfect=0, party=0, ticks=0, todo=0, question=0, copies=0, twice=0)
    first, made, report, failed = None, set(), "", set()
    for e in row.get("history") or []:       # which calls ended in an error
        o = e.get("observation") if e.get("kind") == "ObservationEvent" else None
        if isinstance(o, dict) and (o.get("is_error") or flat(o.get("content")).lstrip().startswith("ERROR")):
            failed.add(e.get("action_id"))
        if e.get("kind") == "AgentErrorEvent":
            failed.add(e.get("tool_call_id"))
    for e in row.get("history") or []:
        call = e.get("kind") == "ActionEvent"
        if not call and not (e.get("kind") == "MessageEvent" and e.get("source") == "agent"):
            continue
        inside = e if call else e.get("llm_message") or {}
        act, tool = e.get("action") or {}, e.get("tool_name") if call else "message"
        said = flat(e.get("thought")) if call else flat(inside.get("content"))
        thought, copies, twice = thinking(inside)
        if tool == "think":
            thought += "\n" + str(act.get("thought") or "")
        if tool == "finish" or not call:
            report = str(act.get("message") or "") or said
        c["copies"] += copies
        c["twice"] += twice
        c["thinking"] += len(thought.split())
        c["oops_thought"] += len(OOPS.findall(thought))
        if tool != "finish":
            c["words"] += len(said.split())
            c["spoke"] += bool(said.strip())
            c["oops_said"] += len(OOPS.findall(said))
            c["cheers"] += len(CHEERS.findall(said))
            c["perfect"] += said.count("Perfect!")
            c["party"] += said.count(PARTY) if call else 0
        command, path = str(act.get("command") or ""), str(act.get("path") or "")
        written = "\n".join(v for v in act.values() if isinstance(v, str)) if tool in ("terminal", "file_editor") else ""
        c["party"] += written.count(PARTY)
        c["todo"] += tool == "task_tracker"
        fine = e.get("id") not in failed and e.get("tool_call_id") not in failed
        if tool == "file_editor" and command == "create" and fine and re.search(r"\.(py|sh|md|rst)$", path):
            made.add(re.sub(r"^/workspace/[^/]+/", "", path))
        if tool == "terminal":
            made.update(re.sub(r"^(/workspace/[^/]+/|\./)", "", p) for p in MADE.findall(command))
        if first is None and tool == "file_editor" and command in EDITS and not SIDE.search(path):
            first = c["steps"]
        c["steps"] += 1
    c["party"] += report.count(PARTY)
    c["ticks"] = sum(report.count(t) for t in TICKS)
    c["question"] = report.rstrip().endswith("?")
    c["files"], c["first"] = len(made), first
    return c


def main():
    request, S = urllib.request.Request(sys.argv[1], headers={"User-Agent": "python-urllib"}), []
    with tarfile.open(fileobj=urllib.request.urlopen(request, timeout=120), mode="r|gz") as archive:
        for member in archive:
            if member.name.rsplit("/", 1)[-1] == "output.jsonl":
                S = [session(json.loads(line)) for line in archive.extractfile(member)]
                break
    n = len(S)
    firsts = [s["first"] for s in S if s["first"] is not None]
    out = {"sessions": n, "first edit, median": statistics.median(firsts) if firsts else None, "sessions with an edit": len(firsts),
           "silent sessions": sum(not s["spoke"] for s in S), "questions": sum(s["question"] for s in S), "sessions with a list": sum(s["todo"] > 0 for s in S),
           **{k + " per bug": round(sum(s[k] for s in S) / n, 3) for k in ("steps", "words", "thinking", "oops_said", "oops_thought", "cheers", "perfect", "party", "ticks", "todo", "files", "copies", "twice")}}
    print(json.dumps(out, indent=1))
    json.dump(out, open(sys.argv[2], "w"), indent=1)


if __name__ == "__main__":
    main()
