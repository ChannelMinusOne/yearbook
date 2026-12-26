"""Answers with a long thought and nothing to show for it.  python silent.py ADDRESS"""
import collections
import json
import sys

from second import flat, thinking
from summaries import lines


def main():
    sizes, after, sessions, rows, total, everything = collections.Counter(), collections.Counter(), collections.Counter(), [], 0, 0
    answers = 0
    for line in lines(sys.argv[1]):
        row = json.loads(line)
        usage = {u.get("response_id"): u for u in (row.get("metrics") or {}).get("token_usages") or []}
        history, seen = row.get("history") or [], set()
        for i, e in enumerate(history):
            rid = e.get("llm_response_id")
            if e.get("kind") != "ActionEvent" and not (e.get("kind") == "MessageEvent" and e.get("source") == "agent"):
                continue
            if rid in seen:
                continue
            seen.add(rid)
            u = usage.get(rid) or {}
            t = u.get("reasoning_tokens") or 0
            answers += 1
            everything += t
            text = thinking(e if e["kind"] == "ActionEvent" else e.get("llm_message") or {})[0].strip()
            if t and not text:
                total += t
                sizes[t] += 1
                sessions[row["instance_id"]] += 1
                act = e.get("action") or {}
                nxt = history[i + 1] if i + 1 < len(history) else {}
                after[(e["kind"], e.get("tool_name"), nxt.get("kind"))] += 1
                rows.append((t, u.get("completion_tokens"), row["instance_id"], i, len(history), e.get("tool_name"), json.dumps(act)[:160], flat(e.get("thought"))[:120], json.dumps(nxt)[:200]))
        lost = [u for r, u in usage.items() if r not in seen]
        for u in lost:
            sizes["not in the history"] += 1
            after[("no event", "reasoning", (u.get("reasoning_tokens") or 0) > 60000)] += 1
    print(answers, "answers,", everything, "tokens of thinking in them;", len(rows), "without a visible thought hold", total, "tokens, in", len(sessions), "sessions")
    print("lengths:", sizes.most_common(12))
    print("what kind:", after.most_common(12))
    print("sessions:", sessions.most_common(12))
    for r in sorted(rows, reverse=True)[:14]:
        print(r)
    print("...")
    for r in sorted(rows)[:6]:
        print(r)


if __name__ == "__main__":
    main()
