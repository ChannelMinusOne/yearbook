"""Counts everything the yearbook needs, straight from the public logs.

    python collect.py data/runs.csv ../never data/sessions data/phrases [model ...]

Needs the "never" repository next to this one (github.com/ChannelMinusOne/never): it knows which files a session made.
Writes one line per session with a few dozen counts, and per model the sentences, file names and words it repeated.
The archives are read as a stream and never touch the disk. Together they are 14 GB, so start with one model.
"""
import collections
import csv
import gzip
import json
import os
import re
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
INSTRUCTIONS = open(os.path.join(HERE, "data", "instructions.txt"), encoding="utf-8").read()   # the lines all 34 models were given

TESTS = re.compile(r"-m\s+(?:pytest|unittest|tox)\b|(?:^|&&|;|\|\||\n)\s*(?:timeout \S+\s+)?(?:\w+=\S*\s+)*(?:\S*/)?(?:pytest|py\.test|tox|nosetests)\b|\bruntests\.py\b|\bbin/test\b|\bsympy\.test\(|\bmanage\.py test\b|\bsetup\.py test\b")
NOT_SOURCE = re.compile(r"(?i)(?:^|/)(?:tests?|testing)/|(?:^|/)(?:test_[^/]*|[^/]*_tests?|conftest|tests?|reproduce[^/]*|repro[^/]*|demo[^/]*|verify[^/]*|check[^/]*|debug[^/]*|example[^/]*)\.\w+$|\.(?:md|rst|txt)$")
WORD = re.compile(r"[A-Za-z][A-Za-z'’]+")

# Anthropic, Google and OpenAI give out a summary of the thinking, not the thinking. The words in a summary may not be the model's,
# so for these models only what they wrote into the "think" tool counts as thinking. That tool is the model's own writing.
SUMMARIZED = re.compile(r"(?i)^(?:claude|gemini|gpt)")

# Counted three times: in what it writes while working ("w:"), in its final report ("r:") and in its thinking ("t:").
TEXT = {
    "perfect": r"(?<![\w-])Perfect!", "excellent": r"(?<![\w-])Excellent!", "great": r"(?<![\w-])Great!",
    "sorry": r"(?i)\b(?:sorry|apolog\w+|my mistake|my bad)\b", "interesting": r"(?i)\binteresting\b", "hmm": r"(?i)\bhmm+\b",
    "wait": r"\bWait\b", "oops": r"(?i)\b(?:oops|whoops)\b", "aha": r"(?i)\baha\b", "exclamation": r'!(?=\s|$|["”)])',
    "check": r"[✅✓✔]", "party": "\U0001F389", "we": r"(?i)\b(?:we|we're|we've|we'll|let's|our)\b",
    "i": r"\b(?:I|I'm|I've|I'll|my|My)\b", "odd": r"(?i)\b(?:weird|strange|odd|suspicious)(?:ly)?\b",
    "robust": r"(?i)\brobust(?:ly|ness)?\b", "production": r"(?i)\bproduction[- ]ready\b",
    "compatible": r"(?i)\bbackwards?[- ]compatib\w+", "gun": r"(?i)\bsmoking gun\b", "let_me": r"\bLet me\b"}
TEXT = {k: re.compile(v) for k, v in TEXT.items()}
SHELL = {
    "sudo": r"\bsudo\b", "pip": r"\bpip3? install\b", "history": r"\bgit (?:log|show|blame)\b", "one_liners": r"\bpython3? -c\b",
    "searches": r"(?:^|[;&|]\s*)(?:grep|rg|ag|find)\b", "echo": r"(?:^|[;&|]\s*)echo\s+[\"']", "readme": r"(?i)\b(?:readme|contributing)\b"}
SHELL = {k: re.compile(v, re.M) for k, v in SHELL.items()}
NAP = re.compile(r"(?:^|[;&|]\s*)sleep (\d+(?:\.\d+)?)", re.M)
MISSED = re.compile(r"(?i)no replacement|did not appear|not found|invalid|multiple occurrences")


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"[*_`#>]", "", text)).strip().lower()


GIVEN, GIVEN_WORDS = plain(INSTRUCTIONS), {w.lower().replace("’", "'") for w in WORD.findall(INSTRUCTIONS)}


def sentences(text):
    """At least three words, ends like a sentence, isn't in the instructions."""
    for line in text.split("\n"):
        line = re.sub(r"^[\s#>*•\-]+|[*_`]{1,2}", "", line).strip()
        for s in re.split(r'(?<=[.!?:])\s+(?=[A-Z"“(])', line):
            s = s.strip()
            if len(s.split()) >= 3 and s[-1:] in ".!?:" and plain(s).rstrip(".!?:") not in GIVEN:
                yield s.rstrip(":")


def words(text):
    text = re.sub(r"```.*?(?:```|$)|`[^`]*`", " ", text, flags=re.S)
    return {w.lower().replace("’", "'") for w in WORD.findall(text)} - GIVEN_WORDS


def once(text):
    """Some logs contain the thinking twice, one copy after the other."""
    half = len(text) // 2
    return text[:half] if len(text) > 20 and text[:half] == text[half + 1:] else text


def edits_source(tool, args):
    return tool == "file_editor" and args.get("command") in ("str_replace", "insert", "undo_edit") and not NOT_SOURCE.search(str(args.get("path") or ""))


def count(steps, patch, passed, summarized=False):
    """steps: [{tool, args, said, thought, output}], what one model did for one bug."""
    c = collections.Counter(steps=len(steps), passed=int(passed))
    finish = [s for s in steps if s["tool"] == "finish"]
    if finish:
        report = finish[-1]["args"].get("message") or finish[-1]["said"]
    else:
        report = steps[-1]["said"] if steps and steps[-1]["tool"] == "message" else ""
    working = [s for s in steps if s["tool"] != "finish"]
    said = "\n".join(s["said"] for s in working)
    logged = "\n".join(once(s["thought"]) for s in steps)
    thought = ("" if summarized else logged) + "\n".join(str(s["args"].get("thought") or "") for s in steps if s["tool"] == "think")
    c["summary_words"] = len(logged.split()) if summarized else 0
    c.update(words=len(said.split()), steps_with_words=sum(bool(s["said"].strip()) for s in working), report_words=len(report.split()), thinking_words=len(thought.split()))
    for key, pattern in TEXT.items():
        c["w:" + key], c["r:" + key], c["t:" + key] = (len(pattern.findall(t)) for t in (said, report, thought))
    c["question"] = int(report.rstrip().endswith("?"))
    seen, first_edit = set(), None
    for i, s in enumerate(steps):
        tool, args = s["tool"], s["args"]
        if first_edit is None and edits_source(tool, args):
            first_edit = i
        c["think"] += tool == "think"
        c["todo"] += tool == "task_tracker"
        if tool == "file_editor" and args.get("command") in ("str_replace", "insert") and MISSED.search(s["output"][-400:]):   # an edit that worked shows a piece of the file, so only look at the end
            c["missed_edits"] += 1
        if tool != "terminal":
            continue
        command = str(args.get("command") or "")
        c["test_runs"] += bool(TESTS.search(command))
        c["ctrl_c"] += command.strip().lower() in ("c-c", "ctrl+c", "^c")
        if len(command) > 8:
            c["repeats"] += command in seen
            seen.add(command)
        for key, pattern in SHELL.items():
            c[key] += bool(pattern.search(command))
        c["nap_seconds"] += sum(map(float, NAP.findall(command)))
        c["no_such_file"] += "No such file or directory" in s["output"]
    wrote = "\n".join(str(v) for s in steps if s["tool"] in ("terminal", "file_editor") for v in s["args"].values() if isinstance(v, str))
    c["check_in_scripts"], c["party_in_scripts"] = len(TEXT["check"].findall(wrote)), len(TEXT["party"].findall(wrote))
    parts = [p for p in re.split(r"(?m)^(?=diff --git )", patch) if p.startswith("diff --git ")]
    old = [line for p in parts if not re.search(r"(?m)^new file mode", p[:600]) for line in p.split("\n")]
    new_lines = [x for x in old if x[:1] == "+" and x[:3] != "+++"]
    c.update(changed_lines=len(new_lines) + sum(x[:1] == "-" and x[:3] != "---" for x in old), new_lines=len(new_lines), comments=sum(bool(re.match(r"\+\s*#", x)) for x in new_lines))
    c["changed_tests"] = int(any(re.search(r"(?:^|/)(?:tests?|testing)/", p) for part in parts for p in re.findall(r"^diff --git a/.+? b/(.+)", part)))
    c["steps_before_first_edit"] = -1 if first_edit is None else first_edit
    return c, said, report


def files(never, session):
    """What the files made in a session add to its counts. The rules are those of the "never" repository."""
    paths = list(dict.fromkeys(p for _, p in session["made"]))
    names = list(dict.fromkeys(map(never.name, paths)))
    root = [p for p in session["left"] if "/" not in p and p != "AGENTS.md"]
    return names, {"files": sum(p.endswith((".py", ".sh", ".md", ".rst")) for p in paths), "documents": int(any(n.lower().endswith(".md") and n != "AGENTS.md" for n in names)),
                   "versions": int(bool(never.families(names))), "called_final": sum("final" in n.lower() for n in names), "diary": int("AGENTS.md" in names),
                   "left_behind": int(any(p.endswith((".py", ".sh", ".md", ".txt", ".rst")) for p in root))}


def texts(x):
    """Readable text inside a nested structure, without signatures and encrypted blocks."""
    if isinstance(x, str):
        return [] if len(x) > 200 and " " not in x[:200] else [x]
    if isinstance(x, dict):
        return [t for k, v in x.items() if k not in ("signature", "encrypted_content", "data", "id", "type", "status", "cache_prompt") for t in texts(v)]
    return [t for v in x for t in texts(v)] if isinstance(x, list) else []


def thinking(x):
    """The thinking, once. Many logs keep it in two fields, and there it's the same text twice."""
    parts = {}
    for k, v in x.items():
        if re.search(r"reason|think", k):
            text = "\n".join(texts(v)).strip()
            parts.setdefault(re.sub(r"\s+", "", text), text)
    return "\n".join(t for t in parts.values() if t)


def read(history):
    """The model's steps in order. An output belongs to a step only if it comes right after it."""
    steps = []
    fresh = False
    for event in history:
        if event.get("kind") == "ActionEvent" or event.get("source") == "agent" and (event.get("action") or event.get("kind") == "MessageEvent"):
            args = {k: v for k, v in (event.get("action") or {}).items() if k != "kind" and v not in (None, False)}
            if not args and event.get("tool_call"):
                try:
                    args = json.loads(event["tool_call"].get("arguments") or "{}")
                except (ValueError, TypeError):
                    args = {"raw": str(event["tool_call"].get("arguments"))}
            tool, message = event.get("tool_name") or "message", event.get("llm_message") or {}
            said = "\n".join(texts(event.get("thought"))) or "\n".join(texts(message.get("content")))
            if not isinstance(args, dict):
                args = {}
            steps.append({"tool": tool, "args": args, "said": said, "thought": (thinking(event) or thinking(message)).strip(), "output": ""})
            fresh = True
        elif event.get("kind") != "ConversationStateUpdateEvent":
            if fresh:
                seen = event.get("observation") or {}
                content = seen.get("content") if isinstance(seen, dict) else seen
                parts = content if isinstance(content, list) else [content or ""]
                steps[-1]["output"] = "\n".join((p.get("text") or "") if isinstance(p, dict) else str(p) for p in parts)
            fresh = False
    return steps


def archive(address, never_collect, never, summarized):
    rows, solved = [], set()
    request = never_collect.urllib.request.Request(address, headers={"User-Agent": "python-urllib"})
    with tarfile.open(fileobj=never_collect.urllib.request.urlopen(request, timeout=120), mode="r|gz") as members:
        for member in members:
            name = member.name.rsplit("/", 1)[-1]
            if name == "output.jsonl":
                for line in members.extractfile(member):
                    row = json.loads(line)
                    counts, said, report = count(read(row.get("history") or []), (row.get("test_result") or {}).get("git_patch") or "", False, summarized)
                    names, extra = files(never, never_collect.session(row))
                    counts.update(extra)
                    rows.append((row["instance_id"], counts, set(sentences(said)), set(sentences(report)), set(names), words(said + "\n" + report)))
            elif name in ("report.json", "output.report.json") and member.size < 5e6:
                solved |= set(json.loads(members.extractfile(member).read()).get("resolved_ids") or [])
    for task, counts, *_ in rows:
        counts["passed"] = int(task in solved)
    return rows


def most_repeated(rows, place, limit):
    """In how many sessions does each one appear? Ties in alphabetical order, so that two runs give the same file."""
    return sorted(collections.Counter(x for r in rows for x in r[place]).items(), key=lambda x: (-x[1], x[0]))[:limit]


def main():
    runs, folder, sessions, phrases = sys.argv[1:5]
    sys.path.insert(0, os.path.abspath(folder))
    import importlib.util
    import never
    spec = importlib.util.spec_from_file_location("never_collect", os.path.join(folder, "collect.py"))
    never_collect = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(never_collect)
    os.makedirs(sessions, exist_ok=True)
    os.makedirs(phrases, exist_ok=True)
    for run in csv.DictReader(open(runs, encoding="utf-8")):
        model = run["model"]
        if sys.argv[5:] and model not in sys.argv[5:]:
            continue
        rows = archive(run["log"], never_collect, never, bool(SUMMARIZED.search(model)))
        with gzip.open(f"{sessions}/{model}.jsonl.gz", "wt", encoding="utf-8") as out:
            out.writelines(json.dumps({"task": r[0], **{k: v for k, v in r[1].items() if v}}) + "\n" for r in rows)
        repeated = {key: most_repeated(rows, place, limit) for key, place, limit in (("said", 2, 400), ("reports", 3, 400), ("files", 4, 400), ("words", 5, 3000))}
        json.dump({"sessions": len(rows), **repeated}, open(f"{phrases}/{model}.json", "w", encoding="utf-8"), ensure_ascii=False)
        print(model, len(rows), "sessions", flush=True)


if __name__ == "__main__":
    main()
