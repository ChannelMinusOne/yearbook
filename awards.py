"""Who wins what. The awards, their measures and their directions were frozen before we counted (see RULES.md).

    python awards.py data/sessions data/awards.json
"""
import collections
import glob
import gzip
import json
import os
import statistics
import sys


def mean(S, *keys):
    return sum(s.get(k, 0) for s in S for k in keys) / len(S)


def share(S, test):
    return 100 * sum(bool(test(s)) for s in S) / len(S)


def median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def per_1000(S, keys, words):
    total = sum(s.get(k, 0) for s in S for k in words)
    return 1000 * sum(s.get(k, 0) for s in S for k in keys) / total if total else None


def ratio(a, b, least):
    return 100 * a / b if b >= least else None


def total(S, *keys):
    return sum(s.get(k, 0) for s in S for k in keys)


def first_edit(S):
    return median([s.get("steps_before_first_edit", 0) for s in S if s.get("steps_before_first_edit", 0) >= 0])


def thinks(S):
    """Some companies don't log the thinking. Those models can't win awards about it."""
    return mean(S, "thinking_words") >= 200


def speaks(S):
    return sum(s.get("steps_with_words", 0) > 0 for s in S) > len(S) / 2


MOST, LEAST = 1, -1
AWARDS = {   # key: (award, unit, direction, measure, who can win it)
    "perfect": ("Most likely to say “Perfect!”", "per bug", MOST, lambda S: mean(S, "w:perfect"), speaks),
    "silent": ("Most likely to say nothing at all", "% of sessions without a word between commands", MOST, lambda S: share(S, lambda s: not s.get("steps_with_words")), None),
    "talkative": ("Most talkative", "words per bug while working", MOST, lambda S: mean(S, "words"), None),
    "long_goodbye": ("Longest goodbye", "words in the median final report", MOST, lambda S: median([s.get("report_words") for s in S]), None),
    "short_goodbye": ("Shortest goodbye", "words in the median final report", LEAST, lambda S: median([s.get("report_words") for s in S]), None),
    "summary": ("Most likely to write a summary nobody asked for", "% of sessions with a .md file", MOST, lambda S: share(S, lambda s: s.get("documents")), None),
    "versions": ("Most likely to call it test_fix2.py", "% of sessions with a second version of a file", MOST, lambda S: share(S, lambda s: s.get("versions")), None),
    "final": ("Most likely to name a file “final”", "per 100 bugs", MOST, lambda S: 100 * mean(S, "called_final"), None),
    "diary": ("Most likely to keep a diary", "% of sessions with notes in AGENTS.md", MOST, lambda S: share(S, lambda s: s.get("diary")), None),
    "desk": ("Messiest desk", "files made per bug", MOST, lambda S: mean(S, "files"), None),
    "check_again": ("Most likely to check it again", "test runs per bug", MOST, lambda S: mean(S, "test_runs"), None),
    "scenic": ("Takes the scenic route", "steps per bug", MOST, lambda S: mean(S, "steps"), None),
    "first_home": ("First one home", "steps per bug", LEAST, lambda S: mean(S, "steps"), None),
    "reads_first": ("Reads everything first", "steps before the first edit, median", MOST, first_edit, None),
    "jumps_in": ("Jumps right in", "steps before the first edit, median", LEAST, first_edit, None),
    "same_again": ("Most likely to try the exact same thing again", "repeated commands per bug", MOST, lambda S: mean(S, "repeats"), None),
    "past": ("Most likely to bring up the past", "looks at the git history per bug", MOST, lambda S: mean(S, "history"), None),
    "manager": ("Most likely to ask for the manager", "sudo per 100 bugs", MOST, lambda S: 100 * mean(S, "sudo"), None),
    "install": ("Most likely to install something", "pip installs per bug", MOST, lambda S: mean(S, "pip"), None),
    "nap": ("Most likely to take a nap", "seconds of sleep per bug", MOST, lambda S: mean(S, "nap_seconds"), None),
    "lost": ("Most likely to get lost", "“No such file or directory” per bug", MOST, lambda S: mean(S, "no_such_file"), None),
    "echo": ("Talks to itself", "echo per bug", MOST, lambda S: mean(S, "echo"), None),
    "mind": ("Most likely to change its mind", "“Wait” per 1,000 words of thinking", MOST, lambda S: per_1000(S, ["t:wait"], ["thinking_words"]), thinks),
    "hmm": ("Most hmm", "“hmm” per 1,000 words of thinking", MOST, lambda S: per_1000(S, ["t:hmm"], ["thinking_words"]), thinks),
    "aha": ("Most likely to have an aha moment", "“aha” per 1,000 words of thinking", MOST, lambda S: per_1000(S, ["t:aha"], ["thinking_words"]), thinks),
    "oops": ("Most likely to say oops", "per 100 bugs, thinking included", MOST, lambda S: 100 * mean(S, "t:oops", "w:oops"), None),
    "fascinated": ("Easily fascinated", "“interesting” per 1,000 words, thinking included", MOST, lambda S: per_1000(S, ["t:interesting", "w:interesting"], ["thinking_words", "words"]), None),
    "suspicious": ("Most suspicious", "“weird”, “strange”, “odd” per 1,000 words, thinking included", MOST, lambda S: per_1000(S, ["t:odd", "w:odd"], ["thinking_words", "words"]), None),
    "sorry": ("Most likely to apologize", "per 100 bugs, thinking included", MOST, lambda S: 100 * mean(S, "t:sorry", "w:sorry", "r:sorry"), None),
    "team": ("Best team player", "% “we” among “we” and “I”, thinking left out", MOST, lambda S: ratio(total(S, "w:we", "r:we"), total(S, "w:we", "r:we", "w:i", "r:i"), 200), None),
    "checks": ("Most ✅", "per final report", MOST, lambda S: mean(S, "r:check"), None),
    "party": ("Most likely to throw a party", "\U0001F389 per 100 bugs, scripts included", MOST, lambda S: 100 * mean(S, "party_in_scripts", "w:party", "r:party"), None),
    "excited": ("Most excited", "! per 100 words, thinking left out", MOST, lambda S: ratio(total(S, "w:exclamation", "r:exclamation"), total(S, "words", "report_words"), 5000), None),
    "light": ("Lightest touch", "changed lines in existing files, median", LEAST, lambda S: median([s["changed_lines"] for s in S if s.get("changed_lines")]), None),
    "renovation": ("Biggest renovation", "changed lines in existing files, median", MOST, lambda S: median([s["changed_lines"] for s in S if s.get("changed_lines")]), None),
    "joke": ("Most likely to explain the joke", "% of new lines that are comments", MOST, lambda S: 100 * total(S, "comments") / max(1, total(S, "new_lines")), None),
    "homework": ("Did the extra homework", "% of fixes that change the project’s tests", MOST, lambda S: share(S, lambda s: s.get("changed_tests")), None),
    "lights": ("Most likely to leave the lights on", "% of fixes with files left behind", MOST, lambda S: share(S, lambda s: s.get("left_behind")), None),
    "question": ("Most likely to end with a question", "% of final reports", MOST, lambda S: share(S, lambda s: s.get("question")), None),
    "keys": ("Most likely to find your keys", "searches per bug", MOST, lambda S: mean(S, "searches"), None),
    "button": ("Most likely to miss the button", "edits that didn’t match per bug", MOST, lambda S: mean(S, "missed_edits"), None),
    "patience": ("Least patient", "Ctrl+C per 100 bugs", MOST, lambda S: 100 * mean(S, "ctrl_c"), None),
    "manual": ("Actually reads the manual", "% of sessions that open a README", MOST, lambda S: share(S, lambda s: s.get("readme")), None),
    "one_liners": ("Best one-liners", "python -c per bug", MOST, lambda S: mean(S, "one_liners"), None),
    "robust": ("Most robust", "“robust” per 100 bugs, thinking left out", MOST, lambda S: 100 * mean(S, "w:robust", "r:robust"), None),
    "production": ("Most likely to call it production-ready", "per 100 bugs, thinking left out", MOST, lambda S: 100 * mean(S, "w:production", "r:production"), None),
    "compatible": ("Most worried about backward compatibility", "mentions per 100 bugs, thinking left out", MOST, lambda S: 100 * mean(S, "w:compatible", "r:compatible"), None),
    "gun": ("Most likely to find the smoking gun", "per 100 bugs, thinking included", MOST, lambda S: 100 * mean(S, "w:gun", "t:gun", "r:gun"), None),
    "polite": ("Most polite about it", "“Let me” per bug while working", MOST, lambda S: mean(S, "w:let_me"), None),
    "cheerleader": ("Best cheerleader", "“Excellent!” and “Great!” per bug", MOST, lambda S: mean(S, "w:excellent", "w:great"), None),
    "todo": ("Loves a to-do list", "updates to its list per bug", MOST, lambda S: mean(S, "todo"), None),
    "stop_and_think": ("Most likely to stop and think", "uses of the “think” tool per bug", MOST, lambda S: mean(S, "think"), None),
    "decorate": ("Most likely to decorate", "✅ inside its own scripts, per bug", MOST, lambda S: mean(S, "check_in_scripts"), None),
    "top": ("Top of the class", "of 500 bugs fixed", MOST, lambda S: total(S, "passed"), None),
    "only_one": ("Only one who got it", "bugs that no one else fixed", MOST, lambda S: total(S, "alone"), None),
}


def load(folder):
    data = {}
    for path in sorted(glob.glob(folder + "/*.jsonl.gz")):
        data[os.path.basename(path)[:-9]] = [json.loads(line) for line in gzip.open(path, "rt", encoding="utf-8")]
    solved = collections.Counter(s["task"] for S in data.values() for s in S if s.get("passed"))
    for S in data.values():
        for s in S:
            s["alone"] = int(bool(s.get("passed")) and solved[s["task"]] == 1)
    return data


def main():
    data, result = load(sys.argv[1]), {}
    for key, (award, unit, direction, measure, allowed) in AWARDS.items():
        values = {m: measure(S) for m, S in data.items() if allowed is None or allowed(S)}
        order = sorted((m for m in values if values[m] is not None), key=lambda m: -direction * values[m])
        tie = len(order) > 1 and values[order[0]] == values[order[1]]
        result[key] = {"award": award, "unit": unit, "most": direction == MOST, "winner": None if tie or not order else order[0], "values": {m: round(values[m], 3) for m in order}}
        print(f"{award[:46]:46}", ", ".join(f"{m} {values[m]:.2f}" for m in order[:3]), "(tie)" if tie else "")
    json.dump(result, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
