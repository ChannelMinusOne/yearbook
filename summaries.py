"""How long was the thought, and how long is the text that is shown for it? One archive in, one table out.

    python summaries.py ADDRESS out.json"""
import collections
import json
import re
import statistics
import sys
import tarfile
import urllib.request

from second import thinking


def words(text):
    return sum(bool(re.search(r"[^\W_]", w)) for w in text.split())


def main():
    request, rows, keys = urllib.request.Request(sys.argv[1], headers={"User-Agent": "python-urllib"}), [], collections.Counter()
    with tarfile.open(fileobj=urllib.request.urlopen(request, timeout=120), mode="r|gz") as archive:
        for member in archive:
            if member.name.rsplit("/", 1)[-1] != "output.jsonl":
                continue
            for line in archive.extractfile(member):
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
            break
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
    for x, k in collections.Counter(r[3] for r in more).most_common(5):
        print(k, "times", words(x), "words:", repr(x[:300]))
    for s, t, w, x in sorted(more, key=lambda r: -r[2] / r[1])[:5]:
        print(s, t, "tokens ->", w, "words:", repr(x[:300]))
    json.dump(out, open(sys.argv[2], "w"), indent=1)


if __name__ == "__main__":
    main()
