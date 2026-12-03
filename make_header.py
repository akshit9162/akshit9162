"""Generate assets/header-{light,dark}.svg: name + tagline, and a deploy gate that lets
two versions through and blocks the worse one. Pure CSS animation, 12 s loop."""
from pathlib import Path

THEMES = {
    "light": dict(bg="#ffffff", fg="#16181d", mu="#5b6170", line="#d0d7de", chip="#f3f4f6",
                  chip_fg="#16181d", ok="#1f8a5c", bad="#cf3b3b", idle="#8c959f"),
    "dark": dict(bg="#0d1117", fg="#e6edf3", mu="#8b949e", line="#30363d", chip="#161b22",
                 chip_fg="#e6edf3", ok="#3fb68b", bad="#f0605d", idle="#6e7681"),
}
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

# Track geometry (right side). Chips start at x0 and the gate sits at GATE.
X0, GATE, OUT, BACK = 595, 775, 870, 690
CHIPS = [("v13", "pass"), ("v14", "block"), ("v15", "pass")]


def svg(t: dict) -> str:
    to_gate = GATE - X0 - 54          # chip right edge stops just before the gate
    through = OUT - X0
    back = BACK - X0
    css = f"""
.chip{{animation:12s cubic-bezier(.45,.2,.25,1) infinite both;opacity:0}}
.chip rect{{fill:{t['chip']};stroke:{t['line']};animation:12s linear infinite both}}
.c0{{animation-delay:0s}}.c1{{animation-delay:4s}}.c2{{animation-delay:8s}}
.c0 rect{{animation-delay:0s}}.c1 rect{{animation-delay:4s}}.c2 rect{{animation-delay:8s}}
@keyframes pass{{0%{{transform:translateX(0);opacity:0}}3%{{opacity:1}}11%,18%{{transform:translateX({to_gate}px);opacity:1}}
 28%{{transform:translateX({through}px);opacity:0}}100%{{transform:translateX({through}px);opacity:0}}}}
@keyframes block{{0%{{transform:translateX(0);opacity:0}}3%{{opacity:1}}11%{{transform:translateX({to_gate}px)}}
 12.5%{{transform:translateX({to_gate - 6}px)}}14%{{transform:translateX({to_gate}px)}}15.5%{{transform:translateX({to_gate - 4}px)}}
 18%{{transform:translateX({to_gate}px);opacity:1}}28%{{transform:translateX({back}px);opacity:0}}100%{{transform:translateX({back}px);opacity:0}}}}
@keyframes okfill{{0%,11%{{stroke:{t['line']}}}12%,28%{{stroke:{t['ok']}}}100%{{stroke:{t['line']}}}}}
@keyframes badfill{{0%,11%{{stroke:{t['line']}}}12%,28%{{stroke:{t['bad']}}}100%{{stroke:{t['line']}}}}}
.lamp{{animation:12s linear infinite both;fill:{t['idle']}}}
@keyframes lamp{{0%,11%{{fill:{t['idle']}}}12%,26%{{fill:{t['ok']}}}27%,44.3%{{fill:{t['idle']}}}45.3%,59.3%{{fill:{t['bad']}}}
 60.3%,77.7%{{fill:{t['idle']}}}78.7%,92.7%{{fill:{t['ok']}}}93.7%,100%{{fill:{t['idle']}}}}}
.cap{{opacity:0;animation:12s linear infinite both}}
.k0{{animation-delay:0s}}.k1{{animation-delay:4s}}.k2{{animation-delay:8s}}
@keyframes cap{{0%,11%{{opacity:0}}13%,25%{{opacity:1}}28%,100%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.chip,.chip rect,.lamp,.cap{{animation:none}}.c0{{opacity:1;transform:translateX({to_gate}px)}}.k0{{opacity:1}}}}
"""
    chips = []
    for i, (label, kind) in enumerate(CHIPS):
        anim = "pass" if kind == "pass" else "block"
        fill = "okfill" if kind == "pass" else "badfill"
        chips.append(
            f'<g class="chip c{i}" style="animation-name:{anim}">'
            f'<rect x="{X0}" y="79" width="50" height="28" rx="7" stroke-width="1.5" style="animation-name:{fill}"/>'
            f'<text x="{X0 + 25}" y="98" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{t["chip_fg"]}">{label}</text></g>')
    caps = [("live: no worse", t["ok"]), ("blocked: worse on 2 inputs", t["bad"]), ("live: no worse", t["ok"])]
    captions = "".join(
        f'<text class="cap k{i}" style="animation-name:cap" x="{GATE}" y="150" text-anchor="middle" '
        f'font-family="{MONO}" font-size="12" fill="{c}">{s}</text>' for i, (s, c) in enumerate(caps))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="190" viewBox="0 0 900 190" role="img" aria-label="Akshit Gupta: I build the tools that make AI agents safe to change. A deploy gate lets two versions through and blocks the worse one.">
<style>{css}</style>
<rect width="900" height="190" fill="{t['bg']}"/>
<rect x="48" y="52" width="6" height="86" rx="3" fill="{t['ok']}"/>
<text x="76" y="92" font-family="{FONT}" font-size="44" font-weight="700" fill="{t['fg']}">Akshit Gupta</text>
<text x="78" y="128" font-family="{FONT}" font-size="20" fill="{t['mu']}">I build the tools that make AI agents safe to change.</text>
<line x1="{X0 - 10}" y1="93" x2="{OUT + 10}" y2="93" stroke="{t['line']}" stroke-width="2" stroke-dasharray="4 6"/>
<rect x="{GATE - 3}" y="62" width="6" height="62" rx="3" fill="{t['fg']}" opacity=".85"/>
<circle class="lamp" style="animation-name:lamp" cx="{GATE}" cy="50" r="7"/>
<text x="{GATE}" y="34" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{t['mu']}">gate</text>
{''.join(chips)}
{captions}
</svg>
"""


out = Path(__file__).parent / "assets"
for name, theme in THEMES.items():
    (out / f"header-{name}.svg").write_text(svg(theme))
print("wrote", *sorted(p.name for p in out.glob("header-*.svg")))
