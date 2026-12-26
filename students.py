"""Puts together what each model gets in the yearbook: awards, or the one it came closest to and its own word, a quote, a favorite file and a face.

    python students.py data/runs.csv data/sessions data/phrases data/awards.json data/class.json
"""
import csv
import json
import re
import statistics
import sys

from awards import load, mean, median, share, speaks

COMPANIES = (("claude", "Anthropic", "#cf6f4e"), ("GPT", "OpenAI", "#4e8d78"), ("Gemini", "Google", "#4f83c9"), ("Qwen", "Alibaba", "#7d62ad"), ("Kimi", "Moonshot AI", "#4a4f5c"),
             ("GLM", "Z.ai", "#2f7391"), ("MiniMax", "MiniMax", "#cf4a5c"), ("DeepSeek", "DeepSeek", "#4160bd"), ("Nemotron", "NVIDIA", "#7f9c3c"), ("Trinity", "Arcee AI", "#d6a03f"))
FACE = {   # feature: (what we counted, how)
    "mouth": ("words per bug while working", lambda S: mean(S, "words")),
    "smile": ("“Perfect!”, “Excellent!” and “Great!” per bug", lambda S: mean(S, "w:perfect", "w:excellent", "w:great")),
    "eyes": ("steps before the first edit", lambda S: median([s.get("steps_before_first_edit", 0) for s in S if s.get("steps_before_first_edit", 0) >= 0])),
    "brows": ("test runs per bug", lambda S: mean(S, "test_runs")),
    "hair": ("files made per bug", lambda S: mean(S, "files")),
    "width": ("changed lines, median", lambda S: median([s["changed_lines"] for s in S if s.get("changed_lines")])),
    "height": ("steps per bug", lambda S: mean(S, "steps")),
    "freckles": ("✅ per final report", lambda S: mean(S, "r:check")),
}


def by_rank(values):
    """0 for the smallest, 1 for the largest, ties share a place."""
    order = sorted(values.values())
    place = {v: statistics.mean(i for i, w in enumerate(order) if w == v) / (len(order) - 1) for v in set(order)}
    return {m: place[v] for m, v in values.items()}


def quote(model, phrases):
    """The sentence it repeated in the most sessions, unless another model said it in more."""
    for part in ("said", "reports"):
        for sentence, n in sorted(phrases[model][part], key=lambda x: (-x[1], x[0])):
            if n < 3:
                break
            if not any(dict(map(tuple, phrases[other][part])).get(sentence, 0) > n for other in phrases if other != model):
                return {"text": sentence, "sessions": n, "where": "while working" if part == "said" else "in its final reports"}
    return None


def own_word(model, phrases):
    """The word with the largest gap between this model's share of sessions and the next model's."""
    shares = {m: {w: n / p["sessions"] for w, n in p["words"]} for m, p in phrases.items()}
    best = max(((s - max(shares[o].get(w, 0) for o in shares if o != model), w, s) for w, s in shares[model].items() if s >= .05), default=None)
    if best and best[0] > 0:
        gap, word, s = best
        return {"word": word, "share": round(100 * s, 1), "next": round(100 * (s - gap), 1)}


def runner_up(model, awards, runs):
    """For a model without an award: the one it came closest to. Best place first, then the smallest distance to the winner."""
    best = None
    for key, a in awards.items():
        order = list(a["values"].items())
        if a["winner"] and model in a["values"]:
            place = 1 + sum((v > a["values"][model]) == a["most"] and v != a["values"][model] for _, v in order)
            top, mine = order[0][1], a["values"][model]
            distance = abs(top - mine) / max(abs(top), abs(mine), 1e-9)
            if mine and (best is None or (place, distance) < best[0]):
                best = (place, distance), {"key": key, "award": a["award"], "unit": a["unit"], "value": mine, "place": place, "winner": runs[a["winner"]]["name"], "winner_value": top}
    return best and best[1]


def main():
    runs = {r["model"]: r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"))}
    data = load(sys.argv[2])
    phrases = {m: json.load(open(f"{sys.argv[3]}/{m}.json", encoding="utf-8")) for m in data}
    awards = json.load(open(sys.argv[4], encoding="utf-8"))
    raw = {k: {m: measure(S) for m, S in data.items()} for k, (_, measure) in FACE.items()}
    place = {k: by_rank(v) for k, v in raw.items()}
    students = []
    for i, (model, S) in enumerate(sorted(data.items(), key=lambda x: runs[x[0]]["name"].lower())):
        company, color = next((c, k) for start, c, k in COMPANIES if model.startswith(start))
        won = []
        for key, a in awards.items():
            if a["winner"] == model:
                values = list(a["values"].items())
                (_, first), (second, following) = values[0], values[1]
                far = (first / following if following else float("inf")) if a["most"] else following / max(first, 1e-9)
                won.append({"key": key, "award": a["award"], "unit": a["unit"], "value": first, "next": runs[second]["name"], "next_value": following, "ahead": far})
        won.sort(key=lambda a: -a["ahead"])
        for a in won:
            a["ahead"] = None if a["ahead"] == float("inf") else round(a["ahead"], 3)
        silent = not speaks(S)
        file, times = phrases[model]["files"][0] if phrases[model]["files"] else (None, 0)
        students.append({
            "model": model, "slug": re.sub(r"[^a-z0-9]+", "-", runs[model]["name"].lower()).strip("-"), "name": runs[model]["name"], "company": company, "released": runs[model]["released"],
            "sessions": len(S), "fixed": sum(s.get("passed", 0) for s in S), "awards": won, "runner_up": None if won else runner_up(model, awards, runs), "word": None if won else own_word(model, phrases), "quote": quote(model, phrases), "file": {"name": file, "sessions": times} if file else None,
            "measured": {k: {"value": round(raw[k][model], 2), "place": 1 + sum(v > raw[k][model] for v in raw[k].values())} for k in FACE}, "todo": round(share(S, lambda s: s.get("todo"))),
            "face": {"mouth": place["mouth"][model], "smile": place["smile"][model] if raw["smile"][model] else 0, "eyes": place["eyes"][model], "brows": place["brows"][model], "hair": round(30 * place["hair"][model]) if raw["hair"][model] else 0,
                     "width": place["width"][model], "height": place["height"][model], "freckles": place["freckles"][model] if raw["freckles"][model] else 0, "silent": silent, "glasses": share(S, lambda s: s.get("todo")) > 50, "sweater": color}, "seed": i + 1})
    json.dump({"measures": {k: v[0] for k, v in FACE.items()}, "students": students}, open(sys.argv[5], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for s in students:
        print(f"{s['name']:24}", s["awards"][0]["award"] if s["awards"] else (s["runner_up"], s["word"]), f"(+{len(s['awards']) - 1})" if len(s["awards"]) > 1 else "", "|", s["quote"] and (s["quote"]["text"][:90], s["quote"]["sessions"], s["quote"]["where"]), "|", s["file"])


if __name__ == "__main__":
    main()
