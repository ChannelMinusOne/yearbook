"""Writes the pages that become pictures: the class photo (1200 x 1600), the picture for links and one card per model (1200 x 630, stacked).

    python poster.py data/class.json folder

The folder needs fonts/ and faces/ (build.py writes the faces). Open the pages in a browser and take a screenshot.
"""
import html
import json
import sys

from build import HANDS, INKS, quote, title

e = html.escape
BASE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>{0}</title><link rel="stylesheet" href="style.css">
<style>*{{margin:0;box-sizing:border-box}}body{{width:1200px;overflow:hidden;background:var(--paper)}}{1}</style>{2}</html>
"""
PHOTO = """body{height:1600px;position:relative}
.top{position:absolute;left:44px;right:44px;top:30px;display:flex;justify-content:space-between;align-items:flex-end}
h1{font-size:118px;letter-spacing:-.025em;line-height:.95}.top p{font-size:27px;line-height:1.32;text-align:right;padding-bottom:9px}.top .bars{display:inline-flex;font-size:17px;margin-bottom:12px}.top .bars i{width:98px;height:8px}
.grid{position:absolute;left:44px;right:44px;top:172px;display:grid;grid-template-columns:repeat(6,1fr);gap:13px 16px}
.grid div{text-align:center;font:700 17px/1.2 Caslon;white-space:nowrap}.grid .photo{border-width:6px;margin-bottom:7px;height:176px}
.grid .photo img{width:auto;height:176px;margin:-2px auto 0}.grid .long{font-size:15px;letter-spacing:-.03em}
.grid .none{grid-column:span 2;text-align:left;white-space:normal;font-weight:400;font-size:21px;line-height:1.35;align-self:center;padding-left:14px}
.none b{display:block;font:400 31px/1.1 Caprasimo;color:var(--maroon);margin-bottom:7px}
.foot{position:absolute;left:44px;right:44px;top:1477px;font-size:21.5px;line-height:1.42}.foot i{color:var(--maroon)}"""
RANKED = """
.top h1,.top p{white-space:nowrap}.top p{font-size:25px}.grid{top:166px;gap:8px 16px}.grid .photo{height:174px}
.grid div{line-height:24px}.grid div b{font:400 24px/24px Caprasimo;color:var(--maroon)}.grid div>span:not(.photo){font-size:14.5px;letter-spacing:-.02em;font-weight:400}.grid div>span.long{font-size:12.6px;letter-spacing:-.04em}
.grid .grin .photo{border-color:#c22f2f}.grid .none{line-height:1.35}.grid .none b{font:400 31px/1.1 Caprasimo;color:#c22f2f}"""
WIDE = """body{height:630px;position:relative}
.top{position:absolute;left:40px;right:40px;top:30px;display:flex;justify-content:space-between;align-items:flex-end}
h1{font-size:104px;letter-spacing:-.025em;line-height:.95}.top p{font-size:29px;line-height:1.3;text-align:right;padding-bottom:6px}
.grid{position:absolute;left:40px;right:40px;top:160px;display:grid;grid-template-columns:repeat(12,1fr);gap:13px 9px}
.grid .photo{border-width:4px;height:136px}.grid .photo img{width:auto;height:128px;margin:0;position:relative;left:50%;transform:translateX(-50%) scale(1.08)}
.grid p{grid-column:span 2;align-self:center;text-align:center}.grid .bars{display:inline-block;font-size:17px;line-height:1.7}.grid .bars i{display:block;width:120px;height:9px;margin:auto}"""
CARD = """.card{width:1200px;height:630px;position:relative;overflow:hidden;background:var(--paper)}
.card .photo{position:absolute;left:46px;top:50px;width:442px;border-width:13px}
.card .r{--k:1;position:absolute;left:532px;right:44px;top:46px;height:538px;display:flex;flex-direction:column}
.card h1{font-size:calc(var(--k)*62px);margin:0 0 8px;white-space:nowrap}.card .fixed{font-size:calc(var(--k)*27px);margin:0 0 20px}.card .award{font-size:calc(var(--k)*46px);line-height:1.1;margin:0}
.card .number{font-size:calc(var(--k)*27px);line-height:1.35;margin:10px 0 0}.card .words{margin:auto 0;padding:16px 0}.card .short{font-size:calc(var(--k)*58px)}.card .middle{font-size:calc(var(--k)*47px)}.card .long{font-size:calc(var(--k)*39px)}.card q{margin:0;line-height:1.1}
.card .year{font:400 29px/1 Caprasimo;color:var(--maroon);margin:0;display:flex;justify-content:space-between;align-items:center}
.card .bars{font-size:19px}"""
FIT = """<script>document.fonts.ready.then(() => { for (const r of document.querySelectorAll(".r")) { const h = r.querySelector("h1"), last = r.lastElementChild; let k = 1, n = 1;
while (h.scrollWidth > r.clientWidth + 1 && n > .5) h.style.setProperty("--k", n -= .02);
while (last.getBoundingClientRect().bottom > r.getBoundingClientRect().bottom + 2 && k > .5) r.style.setProperty("--k", k -= .02); } });</script>"""


def photo(s):
    return f'<span class="photo b{(s["seed"] + (s["seed"] - 1) // 6) % 4}"><img src="faces/{s["slug"]}.svg" alt=""></span>'


def poster(students):
    faces = "".join(f'<div{" class=long" if len(s["name"]) > 17 else ""}>{photo(s)}{e(s["name"])}</div>' for s in students)
    return BASE.format("Class photo", PHOTO, f'''<body><div class="top"><h1>Class of 2026</h1><p><span class="bars"><i></i>CH −1</span><br>{len(students)} AI models.<br>The same 500 bugs.</p></div>
<div class="grid">{faces}<div class="none"><b>Not pictured</b>every model whose logs aren’t public</div></div>
<p class="foot">Every face is drawn from the logs. <i>Hair:</i> files it made. <i>Smile:</i> “Perfect!”, “Excellent!” and “Great!” <i>Big eyes:</i> looks around longer before the first edit. <i>Glasses:</i> keeps a to-do list. <i>Sweater:</i> the company.</p></body>''')


def ranked(students):
    """The same class, but the one that fixed the fewest bugs stands first. A red frame for the eight that cheer the most."""
    order = sorted(students, key=lambda s: (s["fixed"], -s["measured"]["smile"]["value"], s["name"]))
    grins = {s["slug"] for s in sorted(students, key=lambda s: -s["measured"]["smile"]["value"])[:8]}
    faces = "".join(f'<div{" class=grin" if s["slug"] in grins else ""}>{photo(s)}<b>{s["fixed"]}</b> <span{" class=long" if len(s["name"]) > 15 else ""}>{e(s["name"])}</span></div>' for s in order)
    return BASE.format("Sorted class photo", PHOTO + RANKED, f'''<body><div class="top"><h1>Class of 2026</h1><p><span class="bars"><i></i>CH −1</span><br>{len(students)} AI models, the same<br>500 bugs. Fewest fixed first.</p></div>
<div class="grid">{faces}<div class="none"><b>Red frame</b>the eight that say “Perfect!”, “Excellent!” and “Great!” the most</div></div>
<p class="foot">Every face is drawn from the logs. <i>Smile:</i> “Perfect!”, “Excellent!” and “Great!” <i>Hair:</i> files it made. <i>Big eyes:</i> looks around longer before the first edit. <i>Glasses:</i> keeps a to-do list. <i>Sweater:</i> the company.</p></body>''')


def wide(students):
    """What a link to the yearbook looks like."""
    faces = "".join(photo(s) for s in students)
    return BASE.format("Link picture", WIDE, f'''<body><div class="top"><h1>Class of 2026</h1><p>{len(students)} AI models.<br>The same 500 bugs.</p></div><div class="grid">{faces}<p><span class="bars"><i></i>CH −1</span></p></div></body>''')


def card(s):
    top, sub = title(s)
    words = s["quote"]["text"] if s["quote"] else ""
    size = "short" if len(words) < 34 else "middle" if len(words) < 62 else "long"
    return f'''<div class="card">{photo(s)}<div class="r"><h1>{e(s["name"])}</h1><p class="fixed">Fixed {s["fixed"]} of 500 bugs</p><p class="award">{top}</p><p class="number">{sub}</p>
<div class="words {size}">{quote(s)}</div><p class="year">Class of 2026 <span class="bars"><i></i>CH −1</span></p></div></div>'''


def main():
    students, out = json.load(open(sys.argv[1], encoding="utf-8"))["students"], sys.argv[2]
    write = lambda name, text: open(f"{out}/{name}", "w", encoding="utf-8", newline="\n").write(text)
    write("photo.html", poster(students))
    write("sorted.html", ranked(students))
    write("card.html", wide(students))
    for part in range(2):
        write(f"cards-{part + 1}.html", BASE.format("Cards", CARD, "<body>" + "".join(map(card, students[part * 17:(part + 1) * 17])) + FIT + "</body>"))


if __name__ == "__main__":
    main()
