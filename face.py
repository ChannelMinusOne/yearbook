"""Draws a portrait from ten numbers, in the spirit of Chernoff faces (Herman Chernoff, 1973): every feature is a measurement.

    portrait(features, seed) returns an SVG, 200 x 240.

features, all between 0 and 1 unless noted:
  mouth, smile, eyes, brows, width, height, freckles, hair (number of strands), silent and glasses (true or false), sweater (a color)
"""
import math
import random

INK, SKIN, WHITE, FRECKLE = "#22242a", "#fbf6ea", "#ffffff", "#b06a3b"


class Pen:
    """A line that shakes a little, always in the same way for the same seed."""

    def __init__(self, seed):
        self.random, self.paths = random.Random(seed), []

    def shake(self, points, amount):
        a, b, c, d = (self.random.uniform(0, 6.28) for _ in range(4))
        n = len(points)
        return [(x + amount * math.sin(a + 10.2 * i / n) + amount * .6 * math.sin(c + 13 * i / n), y + amount * math.sin(b + 8.6 * i / n) + amount * .6 * math.sin(d + 11 * i / n)) for i, (x, y) in enumerate(points)]

    def line(self, points, thick=2.6, amount=.9, closed=False, fill=None, color=INK):
        """A smooth curve through the points (Catmull-Rom, written as Beziers)."""
        points = self.shake(points, amount)
        n = len(points)
        at = (lambda i: points[i % n]) if closed else (lambda i: points[min(max(i, 0), n - 1)])
        path = [f"M{points[0][0]:.1f},{points[0][1]:.1f}"]
        for i in range(n if closed else n - 1):
            p0, p1, p2, p3 = at(i - 1), at(i), at(i + 1), at(i + 2)
            path.append(f"C{p1[0] + (p2[0] - p0[0]) / 6:.1f},{p1[1] + (p2[1] - p0[1]) / 6:.1f} {p2[0] - (p3[0] - p1[0]) / 6:.1f},{p2[1] - (p3[1] - p1[1]) / 6:.1f} {p2[0]:.1f},{p2[1]:.1f}")
        self.paths.append(f'<path d="{"".join(path)}{"Z" if closed else ""}" fill="{fill or "none"}" stroke="{color}" stroke-width="{thick}"/>')

    def oval(self, x, y, rx, ry, n=16, square=2.0, **style):
        turn = self.random.uniform(-.25, .25)
        bend = lambda v: math.copysign(abs(v) ** (2 / square), v)
        self.line([(x + rx * bend(math.cos(t)), y + ry * bend(math.sin(t))) for t in (turn + 2 * math.pi * i / n for i in range(n))], closed=True, **style)


def draw(f, seed):
    pen = Pen(seed)
    rand = pen.random
    X, Y = 100, 112
    rx, ry = 40 + 19 * f["width"], 48 + 21 * f["height"]
    chin = Y + ry - 4
    # sweater, neck, collar
    pen.line([(8, 243), (14, 222), (34, 206), (64, 197), (82, 192), (118, 192), (136, 197), (166, 206), (186, 222), (192, 243)], thick=2.8, fill=f["sweater"], amount=.8)
    pen.line([(84, chin - 6), (84, 190), (80, 197), (100, 206), (120, 197), (116, 190), (116, chin - 6)], fill=SKIN, amount=.5)
    pen.line([(76, 195), (86, 206), (100, 211), (114, 206), (124, 195)], amount=.6)
    # ears and head
    for side in (-1, 1):
        pen.oval(X + side * (rx + 1), Y - ry * .02 + 6, 7.5, 11.5, n=10, thick=2.5, fill=SKIN, amount=.5)
    pen.oval(X, Y, rx, ry, square=2.35, thick=2.9, fill=SKIN, amount=1.0)
    # hair
    for j in range(f["hair"]):
        u = (j + .5) / f["hair"] * 2 - 1 + rand.uniform(-.05, .05)
        angle = u * 1.12
        x, y = X + rx * .98 * math.sin(angle), Y - ry * .985 * math.cos(angle) + 2
        length = rand.uniform(15, 27) * (1 - .25 * abs(u))
        lean = angle * .95 + rand.uniform(-.42, .42)
        up, across = (math.sin(lean), -math.cos(lean)), (math.cos(lean), math.sin(lean))
        q = rand.choice((-1, 1)) * rand.uniform(2.5, 5.5)
        pen.line([(x + up[0] * length * a + across[0] * q * b, y + up[1] * length * a + across[1] * q * b) for a, b in ((0, 0), (.4, 1), (.75, -.4), (1, 0))], thick=2.2, amount=.4)
    # eyes and eyebrows
    size, gap, eye = 5.2 + 8.6 * f["eyes"], rx * .43, Y - ry * .1
    for side in (-1, 1):
        pen.oval(X + side * gap, eye, size, size * 1.12, n=12, thick=2.3, fill=WHITE, amount=.35)
        pen.oval(X + side * gap + 1.2, eye + 1, 2.2 + size * .22, 2.4 + size * .22, n=8, thick=1, fill=INK, amount=.1)
        brow, half = eye - size * 1.12 - 5 - 13 * f["brows"], 8 + size * .45
        pen.line([(X + side * (gap - half), brow + .6), (X + side * gap, brow - 2), (X + side * (gap + half), brow + 3.4)], thick=3.1, amount=.4)
    if f["glasses"]:
        lens = min(max(size + 5, 13), gap - 1.5)
        for side in (-1, 1):
            pen.oval(X + side * gap, eye, lens, lens, n=14, thick=2.5, amount=.4)
        pen.line([(X - gap + lens, eye - 1), (X, eye - 4), (X + gap - lens, eye - 1)], thick=2.3, amount=.2)
        for side in (-1, 1):
            pen.line([(X + side * (gap + lens), eye - 1), (X + side * (rx - .5), eye + 1)], thick=2.3, amount=.2)
    # nose
    tip = Y + ry * .2
    pen.line([(X + 1, eye + 7), (X + 6, tip - 2), (X + 4, tip + 4), (X - 3, tip + 4)], thick=2.2, amount=.4)
    # freckles
    for side in (-1, 1):
        for j in range(round(6 * f["freckles"])):
            q = 2.6 * math.sqrt(j + .4)
            pen.oval(X + side * rx * .62 + q * math.cos(j * 2.4), Y + ry * .23 + q * .8 * math.sin(j * 2.4), .95, .95, n=6, thick=.6, fill=FRECKLE, amount=.05, color=FRECKLE)
    # mouth
    mouth, half, g = Y + ry * .52, (9 + 24 * f["mouth"]) * (rx / 52), f["smile"]
    if f["silent"]:
        pen.line([(X - 7, mouth), (X, mouth + .3), (X + 7, mouth)], amount=.2)
    elif g < .55:
        pen.line([(X - half, mouth - 9 * g), (X - half * .5, mouth + 4 * g), (X, mouth + 8 * g), (X + half * .5, mouth + 4 * g), (X + half, mouth - 9 * g)], thick=2.7, amount=.35)
    else:
        h = 9 + 12 * (g - .55) / .45
        pen.line([(X - half, mouth - 5), (X - half * .5, mouth - 2.5), (X, mouth - 1.6), (X + half * .5, mouth - 2.5), (X + half, mouth - 5), (X + half * .66, mouth + h * .55), (X, mouth + h), (X - half * .66, mouth + h * .55)], closed=True, fill=WHITE, amount=.3)
        pen.line([(X - half * .82, mouth + h * .22), (X, mouth + h * .42), (X + half * .82, mouth + h * .22)], thick=1.6, amount=.2)
        for side in (-1, 1):
            pen.line([(X + side * (half + 2.5), mouth - 8.5), (X + side * (half + 1), mouth - 5), (X + side * (half + 3), mouth - 2)], thick=2, amount=.1)
    return pen.paths


def portrait(f, seed):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 240" stroke-linecap="round" stroke-linejoin="round">' + "".join(draw(f, seed)) + "</svg>"
