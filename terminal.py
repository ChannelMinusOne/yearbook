"""How often did the terminal answer "Cannot execute multiple commands at once", and what came right before the shortest thoughts?

    python terminal.py ADDRESS"""
import collections
import json
import re
import sys

from second import thinking
from summaries import lines, words

REFUSED = "Cannot execute multiple commands at once"


def text_of(e):
    c = (e.get("observation") or {}).get("content")
    if isinstance(c, list):
        c = "".join(x.get("text") or "" for x in c if isinstance(x, dict))
    return c or ""


def main():
    refused, inside, sessions, before, texts = collections.Counter(), 0, 0, collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    count = {}
    for line in lines(sys.argv[1]):
        row = json.loads(line)
        sessions += 1
        usage = {u.get("response_id"): u for u in (row.get("metrics") or {}).get("token_usages") or []}
        seen, output, so_far = set(), "", 0
        for e in row.get("history") or []:
            if e.get("kind") == "ObservationEvent":
                output = text_of(e)
                if output.lstrip().startswith(REFUSED):
                    refused[row["instance_id"]] += 1
                    so_far += 1
                elif REFUSED in output:
                    inside += 1
            elif e.get("kind") == "ActionEvent" and e.get("llm_response_id") not in seen:
                seen.add(e.get("llm_response_id"))
                t, x = (usage.get(e.get("llm_response_id")) or {}).get("reasoning_tokens"), thinking(e)[0].strip()
                for name, size in (("Oops.", 2), ("Chain them.", 3), ("Oops, I did it again.", 7)):
                    if t == size and re.search(r'["\u201c]' + re.escape(name) + r'["\u201d]?', x):
                        before[name][output.lstrip().startswith(REFUSED)] += 1
                        texts[name][words(x)] += 1
                        if size == 7:
                            count[row["instance_id"]] = so_far
    print(sessions, "sessions; the terminal's answer starts with the sentence", sum(refused.values()), "times in", len(refused), "sessions; it stands further inside an answer", inside, "times")
    for name, c in before.items():
        print(repr(name), sum(c.values()), "thoughts;", c[True], "right after that answer;", c[False], "after something else; words in the summary:", dict(texts[name]))
    print("how many times it had been told before it thought 'Oops, I did it again.':", count)


if __name__ == "__main__":
    main()
