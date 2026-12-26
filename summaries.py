"""How long was the thought, and how long is the text that is shown for it? One archive in, one table out.

    python summaries.py ADDRESS out.json"""
import collections
import gzip
import json
import re
import statistics
import sys
import tarfile
import urllib.request

from second import thinking


def words(text):
    return sum(bool(re.search(r"[^\W_]", w)) for w in text.split())


def lines(address):
    if address.endswith(".jsonl.gz"):
        yield from gzip.open(address)
        return
    request = urllib.request.Request(address, headers={"User-Agent": "python-urllib"})
    with tarfile.open(fileobj=urllib.request.urlopen(request, timeout=120), mode="r|gz") as archive:
        for member in archive:
            if member.name.rsplit("/", 1)[-1] == "output.jsonl":
                yield from archive.extractfile(member)
                return


def main():
    rows, keys = [], collections.Counter()
    for line in lines(sys.argv[1]):
        row = json.loads(line)
        usage = {u.get("response_id"): u for u in (row.get("metrics") or {}).get("token_usages") or []}
        seen = set()
        for e in row.get("history") or []:
            if e.get("kind") != "ActionEvent" or e.get("llm_response_id") in seen:
                continue
            seen.add(e.get("llm_response_id"))
            keys.update(k for k in ("reasoning_content", "thinking_blocks", "responses_reasoning_item") if e.get(k))
            u = usage.get(e.get("llm_response_id")) or {}
            rows.append((row["instance_id"], u.get("reasoning_tokens"), u.get("completion_tokens"), thinking(e)[0].strip()))
    n = len(rows)
    print(n, "answers;", sum(bool(x) for *_, x in rows), "with a visible thought;", sum(bool(t) for _, t, _, _ in rows), "with a length for the real one; where the text is:", dict(keys))
    both = [(s, t, words(x), x) for s, t, _, x in rows if t and x]
    out = {"answers": n, "visible": sum(bool(x) for *_, x in rows), "length known": sum(bool(t) for _, t, _, _ in rows), "both": len(both)}
    for a, b in ((1, 2), (3, 5), (6, 10), (11, 20), (21, 50), (51, 100), (101, 200), (201, 500), (501, 1000), (1001, 10**9)):
        w = [r[2] for r in both if a <= r[1] <= b]
        if w:
            out[f"{a}-{b}"] = [len(w), statistics.median(w), max(w)]
            print(f"thought of {a}-{b} tokens: {len(w)} times, median text {statistics.median(w):.0f} words, longest {max(w)}")
    more = [r for r in both if r[2] > r[1]]
    out["more words than tokens"] = len(more)
    print("more words than the thought had tokens:", len(more), "of", len(both))
    # A length that was worked out from the text itself tells us nothing. Two tests that notice it:
    # does the same text always come with the same length, and is the text longer than ALL the model wrote in that answer (thought, sentence and command together)?
    same = collections.defaultdict(set)
    often = collections.Counter(x for _, _, _, x in both)
    for _, t, _, x in both:
        same[x].add(t)
    again = [x for x, k in often.items() if k > 1]
    steady = sum(len(same[x]) == 1 for x in again)
    out["texts seen twice or more"], out["of them always with one length"] = len(again), steady
    print("texts that appear at least twice:", len(again), "- always with the same length:", steady)
    whole = [(t, c, words(x)) for _, t, c, x in rows if x and c]
    out["whole answer known"], out["more words than the whole answer had tokens"] = len(whole), sum(w > c for _, c, w in whole)
    print("more words than the WHOLE answer had tokens:", out["more words than the whole answer had tokens"], "of", len(whole))
    known = [(t, c) for _, t, c, x in rows if t and c]
    print("sum of thought lengths:", sum(t for t, _ in known), "sum of whole answers:", sum(c for _, c in known), "words shown:", sum(r[2] for r in both))
    silent = sorted((t for _, t, _, x in rows if t and not x), reverse=True)
    print("only the answers with a visible text:", sum(r[1] for r in both), "tokens of thought,", sum(r[2] for r in both), "words; without one:", len(silent), "answers,", sum(silent), "tokens, longest", silent[:3])
    for x, k in collections.Counter(r[3] for r in more).most_common(5):
        print(k, "times", words(x), "words:", repr(x[:300]))
    for s, t, w, x in sorted(more, key=lambda r: -r[2] / r[1])[:5]:
        print(s, t, "tokens ->", w, "words:", repr(x[:300]))
    json.dump(out, open(sys.argv[2], "w"), indent=1)


if __name__ == "__main__":
    main()
