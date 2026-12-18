"""Draw every image on github.com/akshit9162, once for each GitHub theme.

Dark is an oscilloscope: green phosphor on a graticule. Light is the same drawing on a
pen plotter's graph paper. All text is single-stroke Hershey vector type turned into
paths, so nothing depends on the viewer's fonts.

    pip install Hershey-Fonts
    python3 build.py               # writes assets/<name>-{dark,light}.svg
    python3 build.py tidegate rayo  # only some of them

Every number on a card is the measured number from the README; change both together.
"""
from __future__ import annotations

import random
import sys
from math import cos, exp, pi, sin
from pathlib import Path
from xml.sax.saxutils import escape

from HersheyFonts import HersheyFonts

OUT = Path(__file__).parent / "assets"

THEMES = {
    "dark": dict(bg="#06110c", bezel="#0b1a13", minor="#123323", major="#1b4a33", ink="#8dffc1",
                 dim="#3f8f66", accent="#ffb347", glow=True, rest=.38),
    "light": dict(bg="#f8f3e8", bezel="#f8f3e8", minor="#efdcc9", major="#e3bd9c", ink="#1c2c4c",
                  dim="#8a6f58", accent="#b5452b", glow=False, rest=.6),
}

GLOW = ('<filter id="glow" x="-5%" y="-30%" width="110%" height="160%">'
        '<feGaussianBlur stdDeviation="2.2" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')

_fonts: dict[str, HersheyFonts] = {}


def strokes(text: str, font: str, height: float, x: float, baseline: float) -> list[list[tuple[float, float]]]:
    """Hershey text as pen-down polylines, in SVG coordinates."""
    f = HersheyFonts()
    f.load_default_font(font)
    f.normalize_rendering(height)
    runs: list[list[tuple[float, float]]] = []
    for (x1, y1), (x2, y2) in f.lines_for_text(text):
        a, b = (x + x1, baseline - y1), (x + x2, baseline - y2)
        if runs and runs[-1][-1] == a:
            runs[-1].append(b)
        else:
            runs.append([a, b])
    return runs


def width(text: str, font: str, height: float) -> float:
    xs = [p[0] for r in strokes(text, font, height, 0, 0) for p in r]
    return max(xs) if xs else 0.0


def wrap(text: str, font: str, height: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and width(trial, font, height) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def d_of(runs) -> str:
    return " ".join("M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in r) for r in runs)


def poly(pts) -> str:
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def frame(t: dict, w: int, h: int, label: str, body: str, css: str) -> str:
    fl = ' filter="url(#glow)"' if t["glow"] else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label, {'"': '&quot;'})}">
<defs>{GLOW if t['glow'] else ''}</defs>
<style>
.g{{stroke:{t['minor']};stroke-width:1}}.gM{{stroke:{t['major']};stroke-width:1}}
.ink{{fill:none;stroke:{t['ink']};stroke-linecap:round;stroke-linejoin:round}}
.dim{{fill:none;stroke:{t['dim']};stroke-width:1.1;stroke-linecap:round;stroke-linejoin:round}}
.acc{{fill:none;stroke:{t['accent']};stroke-linecap:round;stroke-linejoin:round}}
.dot{{fill:{t['ink']}}}.adot{{fill:{t['accent']}}}
.draw{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2.4s .3s ease-out forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.late{{opacity:0;animation:late .5s 2.4s forwards}}
@keyframes late{{to{{opacity:1}}}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.draw{{stroke-dashoffset:0}}.late{{opacity:1}}}}
</style>
<rect width="{w}" height="{h}" rx="18" fill="{t['bezel']}"/>
<rect x="14" y="10" width="{w - 28}" height="{h - 20}" rx="12" fill="{t['bg']}"/>
<g{fl}>{body}</g>
</svg>
"""


def graticule(x0, y0, x1, y1, cols=10, rows=4) -> str:
    out = []
    for i in range(cols + 1):
        x = x0 + i * (x1 - x0) / cols
        out.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" class="g{"M" if i in (0, cols) else ""}"/>')
    for j in range(rows + 1):
        y = y0 + j * (y1 - y0) / rows
        out.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" class="g{"M" if j in (0, rows) else ""}"/>')
    return "".join(out)


# --------------------------------------------------------------------------- header

def header(t: dict) -> str:
    W, H, LOOP = 1000, 240, 12
    name = strokes("Akshit Gupta", "scripts", 74, 58, 118)
    tag = strokes("I build the tools that make AI agents safe to change.", "futural", 17, 62, 150)
    readout = strokes("CH1  200mV/div     M 5ms     TRIG  RISE", "futural", 10, 44, 30)
    stamp = strokes("EEE   BITS PILANI HYDERABAD", "futural", 10, W - 238, 30)

    def step_response() -> str:
        x0, x1, low, high = 40, W - 40, 200, 118
        step_at = x0 + 0.6 * (x1 - x0)
        pts = []
        for i in range(481):
            x = x0 + (x1 - x0) * i / 480
            u = (x - step_at) / 34
            y = low if u < 0 else high + (low - high) * exp(-0.5 * u) * cos(2.6 * u)
            pts.append((x, y))
        return poly(pts)

    grid = []
    for i in range(11):
        x = 40 + i * (W - 80) / 10
        grid.append(f'<line x1="{x:.1f}" y1="40" x2="{x:.1f}" y2="{H - 20}" class="g{"M" if i in (0, 5, 10) else ""}"/>')
    for j in range(5):
        y = 40 + j * (H - 60) / 4
        grid.append(f'<line x1="40" y1="{y:.1f}" x2="{W - 40}" y2="{y:.1f}" class="g{"M" if j in (0, 2, 4) else ""}"/>')
    ticks = []
    cy, cx = 40 + 2 * (H - 60) / 4, W / 2
    for k in range(51):
        x = 40 + k * (W - 80) / 50
        ticks.append(f'<line x1="{x:.1f}" y1="{cy - 3}" x2="{x:.1f}" y2="{cy + 3}" class="gM"/>')
    for k in range(21):
        y = 40 + k * (H - 60) / 20
        ticks.append(f'<line x1="{cx - 3}" y1="{y:.1f}" x2="{cx + 3}" y2="{y:.1f}" class="gM"/>')

    glow = GLOW if t["glow"] else ""
    fl = ' filter="url(#glow)"' if t["glow"] else ""
    p = LOOP / 100
    css = f"""
.g{{stroke:{t['minor']};stroke-width:1}}.gM{{stroke:{t['major']};stroke-width:1}}
.ink{{fill:none;stroke:{t['ink']};stroke-linecap:round;stroke-linejoin:round}}
.dim{{fill:none;stroke:{t['dim']};stroke-width:1.1;stroke-linecap:round}}
.sig{{stroke-width:1.8;stroke-dasharray:1;stroke-dashoffset:1;animation:sig {LOOP}s linear infinite}}
@keyframes sig{{0%{{stroke-dashoffset:1;opacity:1}}{2.2/p:.1f}%{{stroke-dashoffset:0;opacity:1}}
 {5/p:.1f}%{{opacity:{t['rest']}}}{10.4/p:.1f}%{{stroke-dashoffset:0;opacity:{t['rest']}}}{11.4/p:.1f}%,100%{{stroke-dashoffset:0;opacity:0}}}}
.name{{stroke-width:2.6}}.tag{{stroke-width:1.5}}
.wipe{{animation:wipe {LOOP}s linear infinite}}
@keyframes wipe{{0%,{1.6/p:.1f}%{{transform:scaleX(0)}}{4.6/p:.1f}%,100%{{transform:scaleX(1)}}}}
.write{{animation:write {LOOP}s linear infinite}}
@keyframes write{{0%,{1.6/p:.1f}%{{opacity:1}}{10.4/p:.1f}%{{opacity:1}}{11.4/p:.1f}%,100%{{opacity:0}}}}
.beam{{fill:{t['ink']};animation:beam {LOOP}s linear infinite}}
@keyframes beam{{0%,{1.6/p:.1f}%{{transform:translateX(0);opacity:0}}{1.7/p:.1f}%{{opacity:1}}
 {4.5/p:.1f}%{{opacity:1}}{4.6/p:.1f}%,100%{{transform:translateX({W - 80}px);opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.sig,.wipe,.write,.beam{{animation:none}}.sig{{stroke-dashoffset:0;opacity:{t['rest']}}}.beam{{opacity:0}}}}
"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Akshit Gupta. I build the tools that make AI agents safe to change.">
<defs>{glow}<clipPath id="sweep"><rect class="wipe" x="40" y="0" width="{W - 80}" height="{H}" style="transform-origin:40px 0"/></clipPath></defs>
<style>{css}</style>
<rect width="{W}" height="{H}" rx="18" fill="{t['bezel']}"/>
<rect x="28" y="14" width="{W - 56}" height="{H - 22}" rx="12" fill="{t['bg']}"/>
{''.join(grid)}{''.join(ticks)}
<path class="dim" d="{d_of(readout)}"/><path class="dim" d="{d_of(stamp)}"/>
<path class="ink sig" pathLength="1" d="{step_response()}"{fl}/>
<g class="write" clip-path="url(#sweep)"{fl}>
<path class="ink name" d="{d_of(name)}"/>
<path class="ink tag" d="{d_of(tag)}"/>
</g>
<rect class="beam" x="38" y="40" width="3" height="{H - 60}" rx="1.5" opacity="0"{fl}/>
</svg>
"""


# --------------------------------------------------------------------------- project cards

CW, CH = 1000, 200
SX0, SY0, SX1, SY1 = 520, 30, 966, 170  # the screen on the right of each card


def card(t: dict, name: str, blurb: str, big: str, unit: str, readout: str, plot: str, label: str,
         css: str = "") -> str:
    left = [f'<path class="ink" style="stroke-width:2.2" d="{d_of(strokes(name, "futuram", 26, 40, 58))}"/>']
    lines = wrap(blurb, "futural", 12.5, 450)
    if len(lines) > 2:
        raise SystemExit(f"{name}: blurb wraps to {len(lines)} lines, keep it to 2: {blurb!r}")
    for i, line in enumerate(lines):
        left.append(f'<path class="dim" d="{d_of(strokes(line, "futural", 12.5, 41, 86 + i * 19))}"/>')
    left.append(f'<path class="acc late" style="stroke-width:2.6" d="{d_of(strokes(big, "futuram", 40, 40, 168))}"/>')
    bw = width(big, "futuram", 40)
    left.append(f'<path class="dim late" d="{d_of(strokes(unit, "futural", 12.5, 40 + bw + 14, 168))}"/>')
    screen = (graticule(SX0, SY0, SX1, SY1)
              + f'<path class="dim" style="opacity:.8" d="{d_of(strokes(readout, "futural", 9, SX0 + 6, SY0 - 7 + 0))}"/>')
    return frame(t, CW, CH, label, "".join(left) + screen + plot, css)


def sx(f: float) -> float:
    return SX0 + (SX1 - SX0) * f


def sy(f: float) -> float:
    return SY1 - (SY1 - SY0) * f


def tidegate(t: dict) -> str:
    # Each deploy replays real inputs on the new and live version; it goes live only if it does
    # no worse. So the live score is a staircase that never steps down: 12 versions.
    levels = [.18, .18, .26, .31, .31, .38, .44, .44, .52, .58, .63, .70]
    pts, marks = [], []
    for i, lv in enumerate(levels):
        a, b = sx(.03 + i * .078), sx(.03 + (i + 1) * .078)
        if pts:
            pts.append((a, sy(lv)))
        pts += [(a, sy(lv)), (b, sy(lv))]
        marks.append(f'<circle class="adot late" cx="{a:.1f}" cy="{sy(lv):.1f}" r="2.6"/>')
    floor = f'<line x1="{sx(0):.1f}" y1="{sy(.18):.1f}" x2="{sx(1):.1f}" y2="{sy(.18):.1f}" class="dim" stroke-dasharray="3 5"/>'
    plot = floor + f'<path class="ink draw" style="stroke-width:1.9" pathLength="1" d="{poly(pts)}"/>' + "".join(marks)
    return card(t, "Tidegate", "A deploy gate for AI agents. A new version replays real inputs and goes live only if it "
                "does no worse.", "12", "versions gated, none worse",
                "CH1  LIVE SCORE     DEPLOYS  12     TRIG  NO-WORSE", plot,
                "Tidegate: a deploy gate for AI agents. 12 versions of my PR agent deployed through it. "
                "The trace is a staircase of the live score that never steps down, one step per deploy.")


def skillscout(t: dict) -> str:
    rnd = random.Random(7)
    n, bars = 56, []
    for i in range(n):
        x = sx(.02 + i * .96 / n)
        h = .12 + .78 * (rnd.random() ** 1.6) * (1 - .55 * i / n)
        bars.append(f'<line class="ink draw" pathLength="1" style="stroke-width:3.2;animation-delay:{.3 + i * .025:.2f}s" '
                    f'x1="{x:.1f}" y1="{sy(0):.1f}" x2="{x:.1f}" y2="{sy(h):.1f}"/>')
    return card(t, "skillscout", "A weekly index of agent skills, scored on your machine for each kind of work, "
                "and scanned before install.", "32,895", "agent skills indexed",
                "SPECTRUM  SKILLS BY KIND OF WORK     SWEEP  WEEKLY", "".join(bars),
                "skillscout: a weekly index of 32,895 agent skills, scored on your machine for each kind of "
                "work and scanned before install. Drawn as a spectrum analyser.")


def gst_env(t: dict) -> str:
    rows = [("do nothing", 0.0, "0%"), ("guess", 0.0, "0%"), ("best open-weight model", .53, "53%")]
    out = []
    for i, (lab, v, txt) in enumerate(rows):
        y = SY0 + 30 + i * 42
        out.append(f'<path class="dim" d="{d_of(strokes(lab, "futural", 11, SX0 + 8, y - 8))}"/>')
        x1 = sx(.02 + .9 * v) if v else sx(.02) + 1
        cls = "acc" if v else "ink"
        out.append(f'<line class="{cls} draw" pathLength="1" style="stroke-width:7;animation-delay:{.3 + i * .35:.2f}s" '
                   f'x1="{sx(.02):.1f}" y1="{y + 4}" x2="{x1:.1f}" y2="{y + 4}"/>')
        out.append(f'<path class="ink late" d="{d_of(strokes(txt, "futural", 11, x1 + 10, y + 8))}"/>')
    return card(t, "gst-env", "An RL environment for India's GSTR-3B tax filing, graded on the outcome, with checks "
                "against reward hacking.", "53%", "best open-weight model; doing nothing scores 0",
                "PASS RATE  GSTR-3B TASKS     GRADED ON OUTCOME", "".join(out),
                "gst-env: an RL environment for India's GSTR-3B tax filing. Doing nothing scores 0 percent, "
                "guessing scores 0 percent, and the best open-weight model passes 53 percent.")


def rayo(t: dict) -> str:
    rnd = random.Random(294)
    cx, cy, r = (SX0 + SX1) / 2, (SY0 + SY1) / 2, (SY1 - SY0) / 2 - 4
    rings = "".join(f'<circle cx="{cx}" cy="{cy}" r="{r * k / 3:.1f}" fill="none" class="gM"/>' for k in (1, 2, 3))
    dots = []
    for _ in range(294):  # one blip per agent network crawled
        a, d = rnd.random() * 2 * pi, r * (rnd.random() ** .55)
        dots.append(f'<circle class="dot" cx="{cx + d * cos(a):.1f}" cy="{cy + d * sin(a):.1f}" r="1.25"/>')
    sweep = (f'<g class="sweep" style="transform-origin:{cx}px {cy}px">'
             f'<line x1="{cx}" y1="{cy}" x2="{cx + r}" y2="{cy}" class="acc" style="stroke-width:1.6"/></g>')
    css = ".sweep{animation:spin 6s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}"
    return card(t, "Rayo", "A search engine for the open agentic web. It crawls agent links every day and ranks "
                "sites on evidence.", "294", "agent networks crawled daily",
                "XY MODE  ONE BLIP PER NETWORK     SWEEP  DAILY", rings + "".join(dots) + sweep,
                "Rayo: a search engine for the open agentic web. It crawls 294 agent networks daily and ranks "
                "them on evidence. Drawn as a radar with one blip per network.", css)


def kv(t: dict) -> str:
    kills = [.17, .36, .52, .71, .86]
    pts = [(sx(f), sy(.08 + .8 * f)) for f in [i / 200 for i in range(201)]]
    marks = []
    for k in kills:
        x = sx(k)
        marks.append(f'<line x1="{x:.1f}" y1="{SY0 + 4}" x2="{x:.1f}" y2="{SY1}" class="acc late" stroke-dasharray="2 4"/>')
        marks.append(f'<path class="acc late" d="{d_of(strokes("kill -9", "futural", 8.5, x + 3, SY0 + 14))}"/>')
    plot = "".join(marks) + f'<path class="ink draw" style="stroke-width:1.9" pathLength="1" d="{poly(pts)}"/>'
    return card(t, "logkv + raftkv", "A crash-safe key-value store in C++20, and Raft from scratch in Go.",
                "0", "acknowledged writes lost under kill -9",
                "CH1  ACKED WRITES     KILLS  5     LOSS  0", plot,
                "logkv and raftkv: a crash-safe key-value store in C++20 and Raft from scratch in Go. "
                "Zero acknowledged writes lost under kill -9 in both. The trace of acknowledged writes keeps "
                "climbing straight through each kill.")


def fourtheye(t: dict) -> str:
    rnd = random.Random(4)
    trig = .5
    spikes = {38: .6, 91: .47, 140: .66, 176: .28, 205: .52}
    pts, wakes = [], []
    for i in range(241):
        v = .2 + .05 * (rnd.random() - .5)
        for c, h in spikes.items():
            v += h * exp(-((i - c) / 2.2) ** 2)
        pts.append((sx(i / 240), sy(v)))
    for c, h in spikes.items():
        if .2 + h > trig:
            x = sx(c / 240)
            wakes.append(f'<circle class="adot late" cx="{x:.1f}" cy="{sy(.2 + h) - 8:.1f}" r="3"/>')
    line = (f'<line x1="{sx(0):.1f}" y1="{sy(trig):.1f}" x2="{sx(1):.1f}" y2="{sy(trig):.1f}" class="acc" '
            f'stroke-dasharray="4 5" style="opacity:.8"/>')
    plot = line + f'<path class="ink draw" style="stroke-width:1.5" pathLength="1" d="{poly(pts)}"/>' + "".join(wakes)
    return card(t, "fourtheye", "Listeners for AI agents. It watches email, GitHub, feeds and APIs and wakes the agent "
                "when it matters.", "0", "required dependencies; on npm and the MCP registry",
                "CH1  EVENTS     TRIG LEVEL  CARES     ACTION  WAKE AGENT", plot,
                "fourtheye: listeners for AI agents with zero required dependencies, on npm and the MCP registry. "
                "Drawn as a noisy event trace with a trigger level; each spike above it wakes the agent.")


IMAGES = {"header": header, "tidegate": tidegate, "skillscout": skillscout, "gst-env": gst_env,
          "rayo": rayo, "kv": kv, "fourtheye": fourtheye}


def main(argv: list[str]) -> None:
    names = argv or list(IMAGES)
    OUT.mkdir(exist_ok=True)
    for n in names:
        for theme_name, theme in THEMES.items():
            (OUT / f"{n}-{theme_name}.svg").write_text(IMAGES[n](theme))
    print("wrote", len(names) * 2, "files:", ", ".join(names))


if __name__ == "__main__":
    main(sys.argv[1:])
