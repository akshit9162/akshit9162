"""Generate assets/header-{light,dark}.svg.

Dark: an oscilloscope. The beam sweeps a step response that rings and settles, then the
time base sweeps again and writes the name in single-stroke vector type, the way old
scopes drew text. Light: the same signal on a pen plotter's graph paper.

Needs: pip install Hershey-Fonts. Run: python3 make_header.py
"""
from math import cos, exp
from pathlib import Path

from HersheyFonts import HersheyFonts

W, H = 1000, 240
LOOP = 12  # seconds

THEMES = {
    "dark": dict(bg="#06110c", bezel="#0b1a13", minor="#123323", major="#1b4a33", ink="#8dffc1",
                 dim="#3f8f66", glow=True, rest=.38),
    "light": dict(bg="#f8f3e8", bezel="#f8f3e8", minor="#efdcc9", major="#e3bd9c", ink="#1c2c4c",
                  dim="#8a6f58", glow=False, rest=.6),
}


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


def d_of(runs) -> str:
    return " ".join("M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in r) for r in runs)


def step_response() -> str:
    """Flat, then a step at 60% of the screen that overshoots, rings and settles."""
    x0, x1, low, high = 40, W - 40, 200, 118
    step_at = x0 + 0.6 * (x1 - x0)
    pts = []
    for i in range(481):
        x = x0 + (x1 - x0) * i / 480
        t = (x - step_at) / 34
        y = low if t < 0 else high + (low - high) * exp(-0.5 * t) * cos(2.6 * t)
        pts.append((x, y))
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def svg(t: dict) -> str:
    name = strokes("Akshit Gupta", "scripts", 74, 58, 118)
    tag = strokes("I build the tools that make AI agents safe to change.", "futural", 17, 62, 150)
    readout = strokes("CH1  200mV/div     M 5ms     TRIG  RISE", "futural", 10, 44, 30)
    stamp = strokes("EEE   BITS PILANI HYDERABAD", "futural", 10, W - 238, 30)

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

    glow = ('<filter id="glow" x="-5%" y="-30%" width="110%" height="160%">'
            '<feGaussianBlur stdDeviation="2.2" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            if t["glow"] else "")
    fl = ' filter="url(#glow)"' if t["glow"] else ""
    p = LOOP / 100  # seconds per percent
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


out = Path(__file__).parent / "assets"
for theme_name, theme in THEMES.items():
    (out / f"header-{theme_name}.svg").write_text(svg(theme))
print("wrote", *sorted(p.name for p in out.glob("header-*.svg")))
