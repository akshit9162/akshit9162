"""Draw every image on github.com/akshit9162, once for each GitHub theme.

The type is Geist and Geist Mono (SIL OFL 1.1, fonts/OFL.txt), subset and embedded in each
SVG so it renders the same everywhere. The art is oscilloscope traces: every card draws its
project's measured number as a signal. The footer is a scope that writes my name in
single-stroke Hershey type.

    pip install fonttools brotli Hershey-Fonts
    python3 build.py                 # writes assets/<name>-{dark,light}.svg
    python3 build.py tidegate rayo   # only some of them

Every number on a card is a measured number; change it here and nowhere else.
"""
from __future__ import annotations

import base64
import io
import random
import sys
from functools import lru_cache
from math import cos, exp, pi, sin
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from HersheyFonts import HersheyFonts

ROOT = Path(__file__).parent
OUT = ROOT / "assets"
FONTS = {"sans": ROOT / "fonts" / "Geist-VF.ttf", "mono": ROOT / "fonts" / "GeistMono-VF.ttf"}

# GitHub's own surfaces, so the cards sit on the page instead of on top of it.
THEMES = {
    "dark": dict(bg="#0d1117", surface="#151b23", panel="#0b0f14", line="#262d36", grid="#17202a",
                 grid2="#1f2a36", ink="#f0f6fc", muted="#9198a1", faint="#5c6570",
                 sig="#5be49b", sig_dim="#2f7a55", amber="#ffb347", glow=True),
    "light": dict(bg="#ffffff", surface="#f6f8fa", panel="#ffffff", line="#d1d9e0", grid="#eef1f4",
                  grid2="#e1e6eb", ink="#1f2328", muted="#59636e", faint="#8c959f",
                  sig="#1a7f37", sig_dim="#8fc9a0", amber="#b35900", glow=False),
}

GLOW = ('<filter id="glow" x="-10%" y="-40%" width="120%" height="180%">'
        '<feGaussianBlur stdDeviation="2" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')


# --------------------------------------------------------------------------- type

@lru_cache(None)
def static_font(family: str, weight: int) -> TTFont:
    return instancer.instantiateVariableFont(TTFont(FONTS[family]), {"wght": weight}, inplace=False)


@lru_cache(None)
def advance(family: str, weight: int, ch: str) -> float:
    f = static_font(family, weight)
    gid = f.getBestCmap().get(ord(ch))
    if gid is None:
        return 0.5
    return f["hmtx"][gid][0] / f["head"].unitsPerEm


def measure(text: str, family: str, weight: int, size: float) -> float:
    return sum(advance(family, weight, c) for c in text) * size


def wrap(text: str, family: str, weight: int, size: float, width: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and measure(trial, family, weight, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def woff2_b64(family: str, weight: int, chars: str) -> str:
    buf = io.BytesIO()
    static_font(family, weight).save(buf)
    buf.seek(0)
    f = TTFont(buf)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    sub = subset.Subsetter(opts)
    sub.populate(text=chars + " ")
    sub.subset(f)
    out = io.BytesIO()
    f.flavor = "woff2"
    f.save(out)
    return base64.b64encode(out.getvalue()).decode()


class Svg:
    def __init__(self, w: int, h: int, t: dict, label: str):
        self.w, self.h, self.t, self.label = w, h, t, label
        self.parts: list[str] = []
        self.css: list[str] = []
        self.used: dict[tuple[str, int], set[str]] = {}

    def add(self, s: str) -> None:
        self.parts.append(s)

    def text(self, x, y, s, size, fill, family="sans", weight=400, anchor="start", cls="", extra=""):
        self.used.setdefault((family, weight), set()).update(s)
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        c = f' class="{cls}"' if cls else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}{weight}" font-size="{size}" '
                 f'fill="{fill}"{a}{c}{extra}>{escape(s)}</text>')
        return measure(s, family, weight, size)

    def render(self) -> str:
        faces = "".join(
            f'@font-face{{font-family:"{fam}{wt}";src:url(data:font/woff2;base64,'
            f'{woff2_b64(fam, wt, "".join(sorted(ch)))}) format("woff2")}}'
            for (fam, wt), ch in sorted(self.used.items()))
        css = f"""{faces}
.draw{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2.2s .2s ease-out forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.late{{opacity:0;animation:late .6s 2s forwards}}
@keyframes late{{to{{opacity:1}}}}
{''.join(self.css)}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.draw,.loop{{stroke-dashoffset:0}}.late{{opacity:1}}}}"""
        lab = escape(self.label, {'"': "&quot;"})
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{lab}">\n'
                f'<defs>{GLOW if self.t["glow"] else ""}</defs><style>{css}</style>\n'
                + "\n".join(self.parts) + "\n</svg>\n")


def poly(pts) -> str:
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def glow(t) -> str:
    return ' filter="url(#glow)"' if t["glow"] else ""


def graticule(svg: Svg, x0, y0, x1, y1, cols=10, rows=4, ticks=True) -> None:
    t = svg.t
    svg.add(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="10" fill="{t["panel"]}" stroke="{t["line"]}"/>')
    for i in range(1, cols):
        x = x0 + i * (x1 - x0) / cols
        svg.add(f'<line x1="{x:.1f}" y1="{y0 + 1}" x2="{x:.1f}" y2="{y1 - 1}" stroke="{t["grid"]}"/>')
    for j in range(1, rows):
        y = y0 + j * (y1 - y0) / rows
        svg.add(f'<line x1="{x0 + 1}" y1="{y:.1f}" x2="{x1 - 1}" y2="{y:.1f}" stroke="{t["grid"]}"/>')
    if ticks:
        cy = y0 + (y1 - y0) / 2
        for k in range(1, cols * 5):
            x = x0 + k * (x1 - x0) / (cols * 5)
            svg.add(f'<line x1="{x:.1f}" y1="{cy - 2.5:.1f}" x2="{x:.1f}" y2="{cy + 2.5:.1f}" stroke="{t["grid2"]}"/>')


def readout(svg: Svg, x, y, s) -> None:
    svg.text(x, y, s, 10.5, svg.t["faint"], "mono", 500, extra=' letter-spacing="0.6"')


def two_tone(svg: Svg, x, y, a: str, b: str, size: float, width: float, gap=1.12) -> float:
    """Headline: first part in ink, second in muted; returns the y of the next line."""
    t = svg.t
    for part, fill in ((a, t["ink"]), (b, t["muted"])):
        for line in wrap(part, "sans", 600, size, width):
            svg.text(x, y, line, size, fill, "sans", 600, extra=' letter-spacing="-0.02em"')
            y += size * gap
    return y


def para(svg: Svg, x, y, s, size, width, lh=1.5) -> float:
    for line in wrap(s, "sans", 400, size, width):
        svg.text(x, y, line, size, svg.t["muted"], "sans", 400)
        y += size * lh
    return y


def card_frame(svg: Svg, m=8):
    t = svg.t
    svg.add(f'<rect x="{m}" y="{m}" width="{svg.w - 2 * m}" height="{svg.h - 2 * m}" rx="16" '
            f'fill="{t["surface"]}" stroke="{t["line"]}"/>')
    return m, m, svg.w - m, svg.h - m


def card_top(svg: Svg, x, y, name, where, right) -> None:
    t = svg.t
    svg.add(f'<circle cx="{x + 5}" cy="{y - 5.5}" r="5" fill="{t["sig"]}"{glow(t)}/>')
    svg.text(x + 18, y, name, 17, t["ink"], "sans", 600)
    svg.text(right, y, where, 12, t["faint"], "mono", 400, anchor="end")


def proof(svg: Svg, x, y, big, unit) -> None:
    t = svg.t
    w = svg.text(x, y, big, 44, t["sig"], "sans", 600, cls="late", extra=' letter-spacing="-0.03em"')
    svg.text(x + w + 12, y - 4, unit, 14, t["muted"], "sans", 500, cls="late")


# --------------------------------------------------------------------------- art (one signal per project)

def art_staircase(svg, x0, y0, x1, y1):
    """Tidegate: the live score over 12 deploys. A deploy goes live only if it does no worse,
    so the trace never steps down."""
    t = svg.t
    levels = [.15, .15, .24, .3, .3, .38, .45, .45, .53, .6, .66, .74]
    sx = lambda f: x0 + (x1 - x0) * f
    sy = lambda f: y1 - (y1 - y0) * f
    pts, marks = [], []
    for i, lv in enumerate(levels):
        a, b = sx(.04 + i * .077), sx(.04 + (i + 1) * .077)
        if pts:
            pts.append((a, sy(lv)))
        pts += [(a, sy(lv)), (b, sy(lv))]
        marks.append(f'<circle class="late" cx="{a:.1f}" cy="{sy(lv):.1f}" r="3" fill="{t["amber"]}"/>')
    svg.add(f'<line x1="{sx(0):.1f}" y1="{sy(.15):.1f}" x2="{sx(1):.1f}" y2="{sy(.15):.1f}" stroke="{t["faint"]}" stroke-dasharray="3 5"/>')
    svg.add(f'<path class="draw" pathLength="1" d="{poly(pts)}" fill="none" stroke="{t["sig"]}" stroke-width="2.2" '
            f'stroke-linejoin="round"{glow(t)}/>')
    svg.add("".join(marks))


def art_spectrum(svg, x0, y0, x1, y1):
    t = svg.t
    rnd = random.Random(7)
    n = 44
    for i in range(n):
        x = x0 + (x1 - x0) * (.04 + i * .92 / n)
        h = .1 + .78 * (rnd.random() ** 1.6) * (1 - .5 * i / n)
        svg.add(f'<path class="draw" pathLength="1" style="animation-delay:{.2 + i * .03:.2f}s" '
                f'd="M{x:.1f} {y1 - 8} L{x:.1f} {y1 - 8 - (y1 - y0 - 14) * h:.1f}" stroke="{t["sig"]}" stroke-width="3.4" '
                f'stroke-linecap="round"{glow(t)}/>')


def art_passrate(svg, x0, y0, x1, y1):
    t = svg.t
    rows = [("do nothing", 0.0, "0%"), ("guess", 0.0, "0%"), ("best open-weight model", .53, "53%")]
    step = (y1 - y0) / 3
    for i, (lab, v, txt) in enumerate(rows):
        y = y0 + step * i + step * .38
        svg.text(x0 + 16, y, lab, 12, t["muted"], "mono", 400)
        bx0, bx1 = x0 + 16, x0 + 16 + (x1 - x0 - 90) * v
        if v:
            svg.add(f'<path class="draw" pathLength="1" style="animation-delay:{.3 + i * .3:.1f}s" '
                    f'd="M{bx0} {y + 14} L{bx1:.1f} {y + 14}" stroke="{t["sig"]}" stroke-width="8" stroke-linecap="round"{glow(t)}/>')
        else:
            svg.add(f'<circle cx="{bx0 + 4}" cy="{y + 14}" r="4" fill="{t["faint"]}"/>')
        svg.text((bx1 if v else bx0) + 16, y + 18, txt, 12, t["ink"], "mono", 500, cls="late")


def art_radar(svg, x0, y0, x1, y1):
    t = svg.t
    rnd = random.Random(294)
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) / 2 - 8
    for k in (1, 2, 3):
        svg.add(f'<circle cx="{cx}" cy="{cy}" r="{r * k / 3:.1f}" fill="none" stroke="{t["grid2"]}"/>')
    dots = []
    for _ in range(294):  # one blip per agent network crawled
        a, d = rnd.random() * 2 * pi, r * (rnd.random() ** .55)
        dots.append(f'<circle cx="{cx + d * cos(a):.1f}" cy="{cy + d * sin(a):.1f}" r="1.3"/>')
    svg.add(f'<g fill="{t["sig"]}"{glow(t)}>{"".join(dots)}</g>')
    svg.css.append(".sweep{animation:spin 6s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}")
    svg.add(f'<g class="sweep" style="transform-origin:{cx}px {cy}px"><line x1="{cx}" y1="{cy}" x2="{cx + r}" y2="{cy}" '
            f'stroke="{t["amber"]}" stroke-width="1.8"/></g>')


def art_kills(svg, x0, y0, x1, y1):
    t = svg.t
    for k in (.17, .36, .52, .71, .86):
        x = x0 + (x1 - x0) * k
        svg.add(f'<line class="late" x1="{x:.1f}" y1="{y0 + 20}" x2="{x:.1f}" y2="{y1 - 4}" stroke="{t["amber"]}" stroke-dasharray="2 4"/>')
        svg.text(x + 4, y0 + 14, "kill -9", 10, t["amber"], "mono", 500, cls="late")
    pts = [(x0 + 10 + (x1 - x0 - 20) * f, y1 - 12 - (y1 - y0 - 44) * f) for f in [i / 100 for i in range(101)]]
    svg.add(f'<path class="draw" pathLength="1" d="{poly(pts)}" fill="none" stroke="{t["sig"]}" stroke-width="2.2"{glow(t)}/>')


def art_events(svg, x0, y0, x1, y1):
    t = svg.t
    rnd = random.Random(4)
    trig = .5
    spikes = {38: .6, 91: .47, 140: .66, 176: .28, 205: .52}
    sx = lambda f: x0 + 8 + (x1 - x0 - 16) * f
    sy = lambda f: y1 - 6 - (y1 - y0 - 20) * f
    pts = []
    for i in range(241):
        v = .14 + .05 * (rnd.random() - .5) + sum(h * exp(-((i - c) / 2.2) ** 2) for c, h in spikes.items())
        pts.append((sx(i / 240), sy(v)))
    svg.add(f'<line x1="{sx(0):.1f}" y1="{sy(trig):.1f}" x2="{sx(1):.1f}" y2="{sy(trig):.1f}" stroke="{t["amber"]}" stroke-dasharray="4 5"/>')
    svg.add(f'<path class="draw" pathLength="1" d="{poly(pts)}" fill="none" stroke="{t["sig"]}" stroke-width="1.7"{glow(t)}/>')
    for c, h in spikes.items():
        if .14 + h > trig:
            svg.add(f'<circle class="late" cx="{sx(c / 240):.1f}" cy="{sy(.14 + h) - 9:.1f}" r="3.5" fill="{t["amber"]}"/>')


# --------------------------------------------------------------------------- pieces

def hero(t):
    svg = Svg(1000, 372, t, "Agents change every day. Mine ship with proof. I build the tools that make AI agents "
                            "safe to change. Below, an oscilloscope trace steps up, rings and settles.")
    y = two_tone(svg, 0, 52, "Agents change every day.", "Mine ship with proof.", 52, 980, 1.1)
    svg.text(0, y + 2, "I build the tools that make AI agents safe to change.", 18, t["ink"], "sans", 400)
    x0, y0, x1, y1 = 0, 200, 1000, 368
    graticule(svg, x0, y0, x1, y1, 20, 4)
    readout(svg, 14, y0 + 18, "CH1  DEPLOY      M 5ms      TRIG  RISE")
    step_at = x0 + .55 * (x1 - x0)
    low, high = y1 - 24, y0 + 50
    pts = []
    for i in range(501):
        x = x0 + 8 + (x1 - x0 - 16) * i / 500
        u = (x - step_at) / 30
        pts.append((x, low if u < 0 else high + (low - high) * exp(-0.5 * u) * cos(2.6 * u)))
    svg.css.append(".loop{stroke-dasharray:1;stroke-dashoffset:1;animation:loop 7s linear infinite}"
                   "@keyframes loop{0%{stroke-dashoffset:1;opacity:1}35%,92%{stroke-dashoffset:0;opacity:1}"
                   "100%{stroke-dashoffset:0;opacity:0}}")
    svg.add(f'<path class="loop" pathLength="1" d="{poly(pts)}" fill="none" stroke="{t["sig"]}" stroke-width="2.4"{glow(t)}/>')
    return svg.render()


def chip(label: str, glyph: str):
    def f(t):
        w = int(measure(label, "sans", 500, 15) + 62)
        svg = Svg(w, 48, t, label)
        svg.add(f'<rect x="4" y="4" width="{w - 8}" height="40" rx="20" fill="{t["surface"]}" stroke="{t["line"]}"/>')
        if glyph == "scope":
            svg.add(f'<path d="M18 28 L22 28 L24 18 L27 33 L30 23 L35 23" fill="none" stroke="{t["sig"]}" '
                    f'stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>')
        else:
            svg.text(27, 29.5, glyph, 14, t["sig"], "mono", 600, anchor="middle")
        svg.text(44, 29.5, label, 15, t["ink"], "sans", 500)
        return svg.render()
    return f


def heading(a: str, b: str):
    def f(t):
        svg = Svg(1000, 112, t, f"{a} {b}")
        two_tone(svg, 0, 54, a, b, 36, 1000, 1.18)
        return svg.render()
    return f


def full_card(name, where, head_a, head_b, blurb, big, unit, read, art, label):
    def f(t):
        svg = Svg(1000, 340, t, label)
        x0, y0, x1, y1 = card_frame(svg)
        card_top(svg, x0 + 32, y0 + 46, name, where, x1 - 32)
        y = two_tone(svg, x0 + 32, y0 + 106, head_a, head_b, 34, 400, 1.14)
        para(svg, x0 + 32, y + 6, blurb, 15, 380)
        proof(svg, x0 + 32, y1 - 32, big, unit)
        gx0, gy0, gx1, gy1 = x0 + 460, y0 + 70, x1 - 32, y1 - 32
        graticule(svg, gx0, gy0, gx1, gy1)
        readout(svg, gx0 + 12, gy0 + 18, read)
        art(svg, gx0, gy0 + 26, gx1, gy1)
        return svg.render()
    return f


def half_card(name, where, head_a, head_b, blurb, big, unit, read, art, label):
    def f(t):
        svg = Svg(500, 530, t, label)
        x0, y0, x1, y1 = card_frame(svg)
        gx0, gy0, gx1, gy1 = x0 + 24, y0 + 24, x1 - 24, y0 + 214
        graticule(svg, gx0, gy0, gx1, gy1, 8, 4)
        readout(svg, gx0 + 12, gy0 + 18, read)
        art(svg, gx0, gy0 + 26, gx1, gy1)
        card_top(svg, x0 + 28, gy1 + 46, name, where, x1 - 28)
        y = two_tone(svg, x0 + 28, gy1 + 96, head_a, head_b, 27, 420, 1.16)
        para(svg, x0 + 28, y + 4, blurb, 14, 420)
        proof(svg, x0 + 28, y1 - 30, big, unit)
        return svg.render()
    return f


# --------------------------------------------------------------------------- footer: the scope that writes the name

SCOPE = {
    "dark": dict(bg="#06110c", bezel="#0b1a13", minor="#123323", major="#1b4a33", ink="#8dffc1", dim="#3f8f66", glow=True, rest=.38),
    "light": dict(bg="#f6f8fa", bezel="#f6f8fa", minor="#e7ebef", major="#d1d9e0", ink="#1f2328", dim="#8c959f", glow=False, rest=.6),
}


def hershey(text, font, height, x, baseline) -> str:
    f = HersheyFonts()
    f.load_default_font(font)
    f.normalize_rendering(height)
    runs: list[list[tuple[float, float]]] = []
    for (a1, b1), (a2, b2) in f.lines_for_text(text):
        a, b = (x + a1, baseline - b1), (x + a2, baseline - b2)
        if runs and runs[-1][-1] == a:
            runs[-1].append(b)
        else:
            runs.append([a, b])
    return " ".join("M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in r) for r in runs)


def footer(theme):
    t = SCOPE["dark" if theme is THEMES["dark"] else "light"]
    W, H, LOOP = 1000, 240, 12
    name = hershey("Akshit Gupta", "scripts", 74, 58, 118)
    tag = hershey("Built on a scope. Shipped with proof.", "futural", 17, 62, 150)
    rd = hershey("CH1  200mV/div     M 5ms     TRIG  RISE", "futural", 10, 44, 30)
    stamp = hershey("EEE   BITS PILANI HYDERABAD", "futural", 10, W - 238, 30)
    x0, x1, low, high = 40, W - 40, 200, 118
    step_at = x0 + 0.6 * (x1 - x0)
    pts = []
    for i in range(481):
        x = x0 + (x1 - x0) * i / 480
        u = (x - step_at) / 34
        pts.append((x, low if u < 0 else high + (low - high) * exp(-0.5 * u) * cos(2.6 * u)))
    grid = []
    for i in range(11):
        x = 40 + i * (W - 80) / 10
        grid.append(f'<line x1="{x:.1f}" y1="40" x2="{x:.1f}" y2="{H - 20}" class="g{"M" if i in (0, 5, 10) else ""}"/>')
    for j in range(5):
        y = 40 + j * (H - 60) / 4
        grid.append(f'<line x1="40" y1="{y:.1f}" x2="{W - 40}" y2="{y:.1f}" class="g{"M" if j in (0, 2, 4) else ""}"/>')
    fl = ' filter="url(#g)"' if t["glow"] else ""
    flt = ('<filter id="g" x="-5%" y="-30%" width="110%" height="160%"><feGaussianBlur stdDeviation="2.2" result="b"/>'
           '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
           if t["glow"] else "")
    p = LOOP / 100
    css = f"""
.g{{stroke:{t['minor']};stroke-width:1}}.gM{{stroke:{t['major']};stroke-width:1}}
.ink{{fill:none;stroke:{t['ink']};stroke-linecap:round;stroke-linejoin:round}}
.dim{{fill:none;stroke:{t['dim']};stroke-width:1.1;stroke-linecap:round}}
.sig{{stroke-width:1.8;stroke-dasharray:1;stroke-dashoffset:1;animation:sig {LOOP}s linear infinite}}
@keyframes sig{{0%{{stroke-dashoffset:1;opacity:1}}{2.2/p:.1f}%{{stroke-dashoffset:0;opacity:1}}{5/p:.1f}%{{opacity:{t['rest']}}}{10.4/p:.1f}%{{stroke-dashoffset:0;opacity:{t['rest']}}}{11.4/p:.1f}%,100%{{stroke-dashoffset:0;opacity:0}}}}
.wipe{{animation:wipe {LOOP}s linear infinite}}
@keyframes wipe{{0%,{1.6/p:.1f}%{{transform:scaleX(0)}}{4.6/p:.1f}%,100%{{transform:scaleX(1)}}}}
.write{{animation:write {LOOP}s linear infinite}}
@keyframes write{{0%,{10.4/p:.1f}%{{opacity:1}}{11.4/p:.1f}%,100%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.sig,.wipe,.write{{animation:none}}.sig{{stroke-dashoffset:0;opacity:{t['rest']}}}}}
"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Akshit Gupta, written by an oscilloscope beam. Built on a scope. Shipped with proof.">
<defs>{flt}<clipPath id="sweep"><rect class="wipe" x="40" y="0" width="{W - 80}" height="{H}" style="transform-origin:40px 0"/></clipPath></defs>
<style>{css}</style>
<rect width="{W}" height="{H}" rx="18" fill="{t['bezel']}"/>
<rect x="28" y="14" width="{W - 56}" height="{H - 22}" rx="12" fill="{t['bg']}"/>
{''.join(grid)}
<path class="dim" d="{rd}"/><path class="dim" d="{stamp}"/>
<path class="ink sig" pathLength="1" d="{poly(pts)}"{fl}/>
<g class="write" clip-path="url(#sweep)"{fl}><path class="ink" style="stroke-width:2.6" d="{name}"/><path class="ink" style="stroke-width:1.5" d="{tag}"/></g>
</svg>
"""


# --------------------------------------------------------------------------- the page

IMAGES = {
    "hero": hero,
    "link-site": chip("akshit9162.github.io", "scope"),
    "link-x": chip("@aksh7ttt", "X"),
    "link-linkedin": chip("LinkedIn", "in"),
    "h-built": heading("Things I've built.", "Each with a number you can check."),
    "tidegate": full_card(
        "Tidegate", "npm · tidegate", "A deploy gate", "for AI agents.",
        "Every deploy replays real inputs on the new and the live version. It goes live only if it does no worse.",
        "12", "versions of my PR agent gated", "LIVE SCORE   DEPLOYS 12   TRIG NO-WORSE", art_staircase,
        "Tidegate, a deploy gate for AI agents. Every deploy replays real inputs on the new and the live version "
        "and goes live only if it does no worse. 12 versions of my PR agent went through it. The trace is the live "
        "score as a staircase that never steps down."),
    "skillscout": half_card(
        "skillscout", "PyPI", "Agent skills,", "kept current.",
        "A weekly index, scored on your machine for each kind of work and scanned before install.",
        "32,895", "skills indexed", "SPECTRUM   BY KIND OF WORK", art_spectrum,
        "skillscout keeps agent skills current: a weekly index of 32,895 skills, scored on your machine and "
        "scanned before install. Drawn as a spectrum analyser."),
    "gst-env": half_card(
        "gst-env", "RL environment", "GST filing,", "graded on the outcome.",
        "An RL environment for India's GSTR-3B return, with checks against reward hacking.",
        "53%", "best open-weight model", "PASS RATE   GSTR-3B", art_passrate,
        "gst-env, an RL environment for India's GSTR-3B tax filing graded on the outcome. Doing nothing scores "
        "0 percent, guessing scores 0 percent, and the best open-weight model passes 53 percent."),
    "rayo": half_card(
        "Rayo", "agentic web", "Search for", "the agentic web.",
        "It crawls agent links every day and ranks sites on evidence.",
        "294", "networks crawled daily", "XY MODE   ONE BLIP PER NETWORK", art_radar,
        "Rayo, a search engine for the open agentic web. It crawls 294 agent networks daily and ranks them on "
        "evidence. Drawn as a radar with one blip per network."),
    "kv": half_card(
        "logkv + raftkv", "C++20 · Go", "Storage that", "survives kill -9.",
        "A crash-safe key-value store in C++20, and Raft from scratch in Go.",
        "0", "acknowledged writes lost", "ACKED WRITES   KILLS 5   LOSS 0", art_kills,
        "logkv and raftkv: a crash-safe key-value store in C++20 and Raft from scratch in Go. Zero acknowledged "
        "writes lost under kill -9; the write trace climbs straight through five kills."),
    "fourtheye": full_card(
        "fourtheye", "npm · MCP registry", "Wake the agent", "when it matters.",
        "Listeners for AI agents. It watches email, GitHub, feeds and APIs, with limits and approvals before "
        "anything runs.", "0", "required dependencies", "EVENTS   TRIG LEVEL   ACTION WAKE AGENT", art_events,
        "fourtheye, listeners for AI agents with zero required dependencies. It watches email, GitHub, feeds and "
        "APIs and wakes the agent when something crosses its trigger."),
    "h-upstream": heading("Merged upstream.", "Fixes the maintainers took."),
    "footer": footer,
}


def main(argv: list[str]) -> None:
    names = argv or list(IMAGES)
    OUT.mkdir(exist_ok=True)
    for n in names:
        for theme_name, theme in THEMES.items():
            (OUT / f"{n}-{theme_name}.svg").write_text(IMAGES[n](theme))
    print("wrote", len(names) * 2, "files:", ", ".join(names))


if __name__ == "__main__":
    main(sys.argv[1:])
