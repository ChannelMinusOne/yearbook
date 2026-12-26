"""Writes the pages from data/class.json.

    python build.py data/class.json .
"""
import html
import json
import os
import re
import sys
from datetime import date

from face import portrait

HOME = "https://channelminusone.github.io/yearbook/"
HANDS = {"Anthropic": ("LaBelleAurore", 1.12), "OpenAI": ("NothingYouCouldDo", .92), "Google": ("ReenieBeanie", 1.42), "Alibaba": ("CoveredByYourGrace", 1.22), "Moonshot AI": ("JustMeAgainDownHere", 1.42), "Z.ai": ("SueEllenFrancisco", 1.18),
         "MiniMax": ("OvertheRainbow", .95), "DeepSeek": ("CedarvilleCursive", 1.0), "NVIDIA": ("CoveredByYourGrace", 1.22), "Arcee AI": ("ReenieBeanie", 1.42)}
INKS = ("#1d3f8f", "#22242a", "#7b1e2b", "#1c6a55")
PARTS = (("brows", "Eyebrows"), ("eyes", "Eyes"), ("hair", "Hair"), ("mouth", "Mouth"), ("smile", "Smile"), ("freckles", "Freckles"), ("height", "Height"), ("width", "Width"))
e = html.escape


def number(v):
    return f"{v:,.0f}" if abs(v) >= 20 or v == int(v) else f"{v:.1f}" if v >= 1 else f"{v:.2f}"


def pair(a, b):
    """Two numbers that stand next to each other. If they would look the same, both get more digits."""
    x, y = number(a), number(b)
    digits = max(len(v.partition(".")[2]) for v in (x, y))
    while x == y and a != b and digits < 4:
        digits += 1
        x, y = f"{a:,.{digits}f}", f"{b:,.{digits}f}"
    return x, y


def said(value, unit, text=None, sessions=500):
    if unit.startswith("%") and value < 1:
        return f"{round(value * sessions / 100)} of {sessions}{unit[1:].removeprefix(' of')}"
    text = text or number(value)
    return f"{text}%{unit[1:]}" if unit.startswith("%") else f"{text} {unit}"


ORDER = {2: "Runner-up", 3: "Third place"}
NOTES = {"suspicious": "Most of them are about a single bug."}   # GLM-5 on django-15315, see RULES.md


def own_word(s):
    w = s["word"] if s["awards"] or s["runner_up"]["place"] <= 3 else None
    return f'<p class="more">Its own word: <b>{e(w["word"])}</b>, in {number(w["share"])}% of its sessions. {f"Next: {number(w["next"])}%" if w["next"] else "Nobody else: 0"}</p>' if w else ""


def line(a):
    mine, other = pair(a["value"], a["next_value"])
    first = e(said(a["value"], a["unit"], mine))
    if first.startswith("1 of ") and not a["next_value"]:
        return "It did it once. Nobody else ever did."
    note = f' {NOTES[a["key"]]}' if a["key"] in NOTES else ""
    return (f'{first}. Next: <span class="n">{e(a["next"])}, {other}{"%" if a["unit"].startswith("%") else ""}.</span>' if a["next_value"] else f"{first}. Nobody else: 0.") + note


def photo(s, path, size=""):
    return f'<span class="photo b{s["seed"] % 4} {size}"><img src="{path}faces/{s["slug"]}.svg" alt="Portrait of {e(s["name"])}, drawn from its numbers" width="200" height="240" loading="lazy"></span>'


def quote(s):
    if not s["quote"]:
        return ""
    font, scale = HANDS[s["company"]]
    return f'<q style="font-family:{font};font-size:{scale}em;color:{INKS[s["seed"] % 4]}">{e(s["quote"]["text"])}</q>'


def title(s):
    """What stands under the name: the top award, or a second or third place, or the model's own word."""
    if s["awards"]:
        a = s["awards"][0]
        return e(a["award"]), line(a)
    a, w = s["runner_up"], s["word"]
    if a["place"] > 3 and w:
        return f'Its own word: “{e(w["word"])}”', f'In {number(w["share"])}% of its sessions. Next: {number(w["next"])}%.'
    mine, first = pair(a["value"], a["winner_value"])
    return f'{ORDER.get(a["place"], str(a["place"]) + "th place")}: {e(a["award"][0].lower() + a["award"][1:])}', f'{e(said(a["value"], a["unit"], mine))}. Winner: <span class="n">{e(a["winner"])}, {first}{"%" if a["unit"].startswith("%") else ""}.</span>'


def student(s):
    top, sub = title(s)
    more = f'<p class="more">Also: {", ".join(e(a["award"][0].lower() + a["award"][1:]) for a in s["awards"][1:3])}{f" and {len(s["awards"]) - 3} more" if len(s["awards"]) > 3 else ""}</p>' if len(s["awards"]) > 1 else ""
    file = f'<p class="file">Favorite file: <b>{e(s["file"]["name"])}</b></p>' if s["file"] else ""
    value = lambda k: s["measured"][k]["value"]
    return f'<li id="{s["slug"]}"{" class=grin" if s.get("grin") else ""} data-fixed="{s["fixed"]}" data-smile="{value("smile"):.4g}" data-hair="{value("hair"):.4g}" data-words="{value("mouth"):.4g}"><a href="{s["slug"]}/">{photo(s, "")}<h3>{e(s["name"])}</h3></a><p class="fixed">Fixed {s["fixed"]} of 500 bugs</p><p class="award">{top}</p><p class="number">{sub}</p>{quote(s)}{more}{own_word(s)}{file}</li>'


def head(name, text, address, image, up=""):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)}</title>
<meta name="description" content="{e(text)}">
<meta property="og:title" content="{e(name)}"><meta property="og:description" content="{e(text)}"><meta property="og:url" content="{address}"><meta property="og:image" content="{image}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:site" content="@ChannelMinusOne">
<link rel="icon" href="{up}icon.svg"><link rel="stylesheet" href="{up}style.css?2">
</head>
'''


def legend(model):
    points = {"hair": (50, 3), "brows": (6, 22), "eyes": (94, 34), "freckles": (4, 52), "mouth": (96, 58), "smile": (4, 70), "glasses": (4, 37), "sweater": (96, 90)}
    text = {"hair": "<b>Hair</b> files it made", "brows": "<b>Eyebrows</b> test runs", "eyes": "<b>Eyes</b> how long it looks before the first edit", "freckles": "<b>Freckles</b> ✅ in the final report", "mouth": "<b>Mouth</b> how much it writes while it works",
            "smile": "<b>Smile</b> “Perfect!”, “Excellent!”, “Great!”", "glasses": "<b>Glasses</b> keeps a to-do list", "sweater": "<b>Sweater</b> the company"}
    items = "".join(f'<li class="k-{k}">{text[k]}</li>' for k in ("hair", "brows", "glasses", "freckles", "smile", "eyes", "mouth", "sweater"))
    return f'<div class="key"><img src="faces/{model}.svg" alt="" width="200" height="240"><ul>{items}</ul><p>A tall face took many steps, a wide one changed many lines. No frowns: a model that never cheers gets a straight mouth. One that works in silence gets a closed one.</p></div>'


def index(students):
    for s in sorted(students, key=lambda s: -s["measured"]["smile"]["value"])[:8]:
        s["grin"] = True
    pictured = "".join(map(student, students))
    text = "34 AI models fixed the same 500 bugs, and every step was logged. Awards, quotes and faces, all counted from the logs."
    return head("Class of 2026", text, HOME, HOME + "card.png") + f'''<body>
<header><a class="bars" href="https://x.com/ChannelMinusOne"><i></i>CH −1</a>
<h1>Class of 2026</h1>
<p>{len(students)} AI models. The same 500 bugs. Every step was logged, and we counted all of it. The awards, the quotes and the eyebrows come from those logs.</p></header>
<main>
<h2>How to read a face</h2>
{legend("kimi-k2-thinking")}
<h2>The class</h2>
<p class="sort">Sort by <button data-by="name" aria-pressed="true">name</button><button data-by="fixed" aria-pressed="false">bugs fixed</button><button data-by="smile" aria-pressed="false">smile</button><button data-by="hair" aria-pressed="false">hair</button><button data-by="words" aria-pressed="false">talking</button></p>
<p class="found" hidden>Fewest first. <b>Red frame:</b> the eight that say “Perfect!”, “Excellent!” and “Great!” the most. They have eight of the nine lowest scores. Not cause and effect: newer versions cheer less and fix more.</p>
<ul class="class">{pictured}</ul>
<section class="notes">
<h2>Not pictured</h2>
<p>Every model whose logs aren’t public.</p>
<h2>Small print</h2>
<p>These are habits in one piece of software (OpenHands) on one set of bugs, not personalities. All models got the same task and mostly the same instructions, but a few lines differ by company: GPT models are told to write a short friendly line before every step, Claude and Gemini models are told not to do more than asked.</p>
<p>An award goes to whoever comes first among the {len(students)}, and to nobody if there’s a tie. We fixed the {len(json.load(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "awards.json"), encoding="utf-8")))} awards and how to count them <a href="https://github.com/ChannelMinusOne/done/commit/9ff9901">before counting</a>. A quote is the sentence a model repeated in the most sessions, word for word. The faces are <a href="https://en.wikipedia.org/wiki/Chernoff_face">Chernoff faces</a>, an idea from 1973.</p>
<p>Logs: <a href="https://index.openhands.dev">OpenHands Index</a>, runs from January to June 2026. Counts, rules and code: <a href="https://github.com/ChannelMinusOne/yearbook">GitHub</a>.</p>
</section>
</main>
<script src="sort.js?1"></script>
</body>
</html>
'''


def page(s, n, measures, before, after):
    top, sub = title(s)
    awards = "".join(f'<li><b>{e(a["award"])}</b><span>{line(a)}</span></li>' for a in s["awards"][1:])
    rows = "".join(f'<tr><th>{name}</th><td>{e(measures[k])}</td><td>{number(s["measured"][k]["value"])}</td><td>{s["measured"][k]["place"]} of {n}</td></tr>' for k, name in PARTS)
    rows += f'<tr><th>Glasses</th><td>bugs with a to-do list</td><td>{s["todo"]}%</td><td></td></tr>'
    where = f'<p class="cite">{e(s["quote"]["where"][0].upper() + s["quote"]["where"][1:])}, in {s["quote"]["sessions"]} of its {s["sessions"]} sessions</p>' if s["quote"] else ""
    share = f"https://x.com/intent/post?url={HOME}{s['slug']}/"
    text = html.unescape(top) + ". " + html.unescape(re.sub("<[^>]+>", "", sub)).replace("Nobody else: 0.", "").strip()
    return head(f"{s['name']}, Class of 2026", text, f"{HOME}{s['slug']}/", f"{HOME}cards/{s['slug']}.png", "../") + f'''<body class="one">
<header><a class="bars" href="../"><i></i>Class of 2026</a></header>
<main>
<article>{photo(s, "../", "big")}
<div><h1>{e(s["name"])}</h1>
<p class="who">{e(s["company"])} · {date.fromisoformat(s["released"]).strftime("%B %Y")} · fixed {s["fixed"]} of 500 bugs</p>
<p class="award">{top}</p><p class="number">{sub}</p>
{quote(s)}{where}{own_word(s).replace('class="more"', 'class="file"')}
{f'<p class="file">Favorite file: <b>{e(s["file"]["name"])}</b>, made in {s["file"]["sessions"]} sessions</p>' if s["file"] else ""}
<p class="buttons"><a href="{share}" target="_blank" rel="noopener">Post it</a><a class="plain" href="../#{s["slug"]}">See the class</a></p></div></article>
{f'<h2>Also</h2><ul class="also">{awards}</ul>' if awards else ""}
<h2>The face</h2>
<table>{rows}</table>
<nav><a href="../{before["slug"]}/">← {e(before["name"])}</a><a href="../{after["slug"]}/">{e(after["name"])} →</a></nav>
</main>
</body>
</html>
'''


def main():
    book, out = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]
    students = book["students"]
    os.makedirs(f"{out}/faces", exist_ok=True)
    for i, s in enumerate(students):
        write = lambda path, text: open(f"{out}/{path}", "w", encoding="utf-8", newline="\n").write(text)
        write(f"faces/{s['slug']}.svg", portrait(s["face"], s["seed"]))
        os.makedirs(f"{out}/{s['slug']}", exist_ok=True)
        write(f"{s['slug']}/index.html", page(s, len(students), book["measures"], students[i - 1], students[(i + 1) % len(students)]))
    write("index.html", index(students))
    print(len(students), "students")


if __name__ == "__main__":
    main()
