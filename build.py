"""Draw every image on github.com/akshit9162 and write README.md, from profile.json.

Cards are black panels with a lit top edge (one file, the same on both GitHub themes); each
holds a softly lit picture with the project's real terminal output on it. The hero, the
link chips, the headings and the footer have a dark and a light version.

Type: Geist and Geist Mono (SIL OFL 1.1, fonts/OFL.txt), subset and embedded in each SVG.
The footer is a scope that writes my name in single-stroke Hershey type.

    pip install fonttools brotli Hershey-Fonts
    python3 build.py                 # every image and README.md
    python3 build.py tidegate hero   # only some images (README.md is always written)

Wording, versions and the merged-upstream list live in profile.json; refresh.py updates
the versions and the list, and the daily workflow runs both.
"""
from __future__ import annotations

import base64
import io
import json
import sys
from functools import lru_cache
from math import cos, exp
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from HersheyFonts import HersheyFonts

ROOT = Path(__file__).parent
OUT = ROOT / "assets"
DATA = json.loads((ROOT / "profile.json").read_text())
FONTS = {"sans": ROOT / "fonts" / "Geist-VF.ttf", "mono": ROOT / "fonts" / "GeistMono-VF.ttf"}

# Card surfaces are the same on both themes; the page around them follows GitHub's.
CARD = dict(bg="#0a0a0b", line="rgba(214,235,253,0.19)", ink="#f0f0f0", soft="#a1a4a5",
            faint="#6c6c6c", frag="#151618", frag_line="rgba(255,255,255,0.12)")
THEMES = {
    "dark": dict(ink="#f0f6fc", soft="#9198a1", head_a="#ffffff", head_b="#ffffff", head_b_op=0.5,
                 chip_bg="rgba(255,255,255,0.05)", chip_line="rgba(255,255,255,0.2)"),
    "light": dict(ink="#1f2328", soft="#59636e", head_a="#1f2328", head_b="#1f2328", head_b_op=0.55,
                  chip_bg="#f6f8fa", chip_line="#d1d9e0"),
}
# Lit grounds for the pictures: light enough to be the brightest thing on a dark card.
PANELS = {
    "sky": dict(bg="#c6d3df", surface="#d6e0e9", accent="#7f9fbd"),
    "sage": dict(bg="#cdd6c6", surface="#dce3d6", accent="#6c8e63"),
    "sand": dict(bg="#d9ccb7", surface="#e9e0d2", accent="#a8794a"),
}
TERM = dict(cmd="#f0f0f0", out="#a1a4a5", prompt="#6c6c6c", bright="#ffffff", coral="#ff8a7a")


# --------------------------------------------------------------------------- type

@lru_cache(None)
def static_font(family: str, weight: int) -> TTFont:
    f = instancer.instantiateVariableFont(TTFont(FONTS[family]), {"wght": weight}, inplace=False)
    f.recalcTimestamp = False  # same bytes on every build, so the daily job only commits real changes
    return f


@lru_cache(None)
def advance(family: str, weight: int, ch: str) -> float:
    f = static_font(family, weight)
    gid = f.getBestCmap().get(ord(ch))
    if gid is None:
        return 0.6
    return f["hmtx"][gid][0] / f["head"].unitsPerEm


def measure(text: str, family: str, weight: int, size: float, track: float = 0) -> float:
    return sum(advance(family, weight, c) for c in text) * size + track * size * len(text)


def _greedy(text, family, weight, size, width, track):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and measure(trial, family, weight, size, track) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def wrap(text, family, weight, size, width, track=0.0) -> list[str]:
    """Wrap to `width`, then narrow it while the line count holds, so lines come out even."""
    lines = _greedy(text, family, weight, size, width, track)
    lo, hi = width * 0.5, width
    for _ in range(14):
        mid = (lo + hi) / 2
        if len(_greedy(text, family, weight, size, mid, track)) == len(lines):
            hi = mid
        else:
            lo = mid
    return _greedy(text, family, weight, size, hi, track)


def woff2_b64(family: str, weight: int, chars: str) -> str:
    buf = io.BytesIO()
    static_font(family, weight).save(buf)
    buf.seek(0)
    f = TTFont(buf, recalcTimestamp=False)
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
    def __init__(self, w: int, h: int, label: str):
        self.w, self.h, self.label = w, h, label
        self.parts: list[str] = []
        self.defs: list[str] = []
        self.css: list[str] = []
        self.used: dict[tuple[str, int], set[str]] = {}

    def add(self, s: str) -> None:
        self.parts.append(s)

    def text(self, x, y, s, size, fill, family="sans", weight=400, anchor="start", track=0.0, extra=""):
        self.used.setdefault((family, weight), set()).update(s)
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        ls = f' letter-spacing="{track}em"' if track else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}{weight}" font-size="{size}" '
                 f'fill="{fill}"{a}{ls}{extra} xml:space="preserve">{escape(s)}</text>')
        return measure(s, family, weight, size, track)

    def render(self) -> str:
        faces = "".join(
            f'@font-face{{font-family:"{fam}{wt}";src:url(data:font/woff2;base64,'
            f'{woff2_b64(fam, wt, "".join(sorted(ch)))}) format("woff2")}}'
            for (fam, wt), ch in sorted(self.used.items()))
        css = faces + "".join(self.css)
        lab = attr(self.label)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{lab}">\n'
                f'<defs>{"".join(self.defs)}</defs><style>{css}</style>\n'
                + "\n".join(self.parts) + "\n</svg>\n")


def poly(pts) -> str:
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def heading_lines(svg: Svg, x, y, lines, size, theme, lh=1.12, gid="hg"):
    """Resend-style heading: tight tracking, filled from full ink to a softer tone."""
    t = theme
    svg.defs.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
                    f'<stop offset="0.3" stop-color="{t["head_a"]}"/>'
                    f'<stop offset="1" stop-color="{t["head_b"]}" stop-opacity="{t["head_b_op"]}"/></linearGradient>')
    for line in lines:
        svg.text(x, y, line, size, f"url(#{gid})", "sans", 400, track=-0.05)
        y += size * lh
    return y


# --------------------------------------------------------------------------- page pieces (themed)

def hero(theme):
    t = THEMES[theme]
    h = DATA["hero"]
    svg = Svg(1000, 250, f'{h["headline"]} {h["line"]}')
    lines = wrap(h["headline"], "sans", 400, 72, 960, -0.05)
    y = heading_lines(svg, 0, 92, lines, 72, t, 1.02)
    svg.text(0, y + 22, h["line"], 20, t["soft"], "sans", 400)
    return svg.render()


def chip(link):
    def f(theme):
        t = THEMES[theme]
        w = int(measure(link["label"], "sans", 500, 15) + 40)
        svg = Svg(w, 48, link["alt"])
        svg.add(f'<rect x="0.5" y="4.5" width="{w - 1}" height="39" rx="12" fill="{t["chip_bg"]}" stroke="{t["chip_line"]}"/>')
        svg.text(20, 29, link["label"], 15, t["ink"], "sans", 500)
        return svg.render()
    return f


def heading(a: str, b: str):
    def f(theme):
        t = THEMES[theme]
        svg = Svg(1000, 120, f"{a} {b}")
        svg.text(0, 50, a, 40, t["ink"], "sans", 400, track=-0.05)
        svg.text(0, 96, b, 40, t["soft"], "sans", 400, track=-0.05)
        return svg.render()
    return f


# --------------------------------------------------------------------------- project cards (one file each)

def lit_panel(svg: Svg, pid: str, x0, y0, x1, y1, r, palette):
    p = PANELS[palette]
    w, h = x1 - x0, y1 - y0
    svg.defs.append(
        f'<clipPath id="{pid}c"><rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
        f'<radialGradient id="{pid}a" cx="0.25" cy="0.2" r="0.8"><stop offset="0" stop-color="{p["surface"]}"/>'
        f'<stop offset="1" stop-color="{p["surface"]}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="{pid}b" cx="0.85" cy="0.9" r="0.7"><stop offset="0" stop-color="{p["accent"]}" stop-opacity="0.55"/>'
        f'<stop offset="1" stop-color="{p["accent"]}" stop-opacity="0"/></radialGradient>'
        f'<filter id="{pid}n" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9" '
        f'numOctaves="2" seed="7"/><feColorMatrix values="0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0.07 0"/></filter>')
    svg.add(f'<g clip-path="url(#{pid}c)"><rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="{p["bg"]}"/>'
            f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="url(#{pid}a)"/>'
            f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="url(#{pid}b)"/>'
            f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" filter="url(#{pid}n)"/></g>')


def terminal(svg: Svg, pid: str, frag, x0, y0, x1, y1, fx, fy):
    """The product's real output in a dark window that sits inside the lit panel. Long lines
    wrap the way a terminal wraps them; if the window is taller than the panel, the panel's
    bottom edge cuts it and the cut fades into the ground."""
    lines, acc, loop = frag["lines"], frag.get("accent"), frag.get("loop", False)
    hot = TERM[frag.get("accent_colour", "bright")]
    lh, size, pad = 21, 12.5, 18
    fw = (x1 - x0) - 2 * (fx - x0)
    cols = int((fw - 2 * pad) / measure("0", "mono", 400, size))
    rows: list[tuple[int, str]] = []   # (source line, text)
    for i, line in enumerate(lines):
        lead = len(line) - len(line.lstrip(" "))
        indent = " " * (lead + 2)
        cur = " " * lead
        for word in line.lstrip(" ").split(" "):
            while len(word) > cols - len(indent):           # a URL longer than a row
                room = cols - len(cur) - (1 if cur.strip() else 0)
                if room < 8:
                    rows.append((i, cur)); cur = indent; continue
                cur = (f"{cur} " if cur.strip() else cur) + word[:room]
                rows.append((i, cur)); cur = indent; word = word[room:]
            trial = (f"{cur} {word}" if cur.strip() else cur + word)
            if cur.strip() and len(trial) > cols:
                rows.append((i, cur))
                cur = indent + word
            else:
                cur = trial
        rows.append((i, cur))
    fh = 44 + lh * len(rows) + 14
    cut = fy + fh > y1 - 24
    if cut:
        svg.defs.append(
            f'<linearGradient id="{pid}fb" x1="0" y1="0" x2="0" y2="1"><stop offset="{1 - 56 / (y1 - fy):.3f}" stop-color="#fff"/>'
            f'<stop offset="1" stop-color="#000"/></linearGradient>'
            f'<mask id="{pid}mb" maskUnits="userSpaceOnUse" x="{x0}" y="{fy}" width="{x1 - x0}" height="{y1 - fy}">'
            f'<rect x="{x0}" y="{fy}" width="{x1 - x0}" height="{y1 - fy}" fill="url(#{pid}fb)"/></mask>')
        svg.add(f'<g mask="url(#{pid}mb)">')
    svg.add(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="12" fill="{CARD["frag"]}" stroke="{CARD["frag_line"]}"/>')
    for k in range(3):
        svg.add(f'<circle cx="{fx + pad + k * 14}" cy="{fy + 19}" r="4" fill="none" stroke="{CARD["faint"]}"/>')
    if loop:
        svg.css.append(".ev{opacity:0;animation:ev 3.4s cubic-bezier(.22,1,.36,1) 2 forwards}"
                       "@keyframes ev{0%{opacity:0}14%,100%{opacity:1}}"
                       "@media (prefers-reduced-motion:reduce){.ev{animation:none;opacity:1}}")
    y = fy + 50
    seen = set()
    for i, text in rows:
        first = i not in seen
        seen.add(i)
        cls = f' class="ev" style="animation-delay:{0.4 + (i - 2) * 0.5:.1f}s"' if loop and i >= 2 else ""
        tx = fx + pad
        if first and lines[i].startswith("$ "):
            svg.text(tx, y, "$", size, TERM["prompt"], "mono", 400)
            svg.text(tx + measure("$ ", "mono", 400, size), y, text[2:], size, TERM["cmd"], "mono", 400)
        else:
            colour = hot if i == acc else (TERM["cmd"] if lines[i].startswith("$ ") else TERM["out"])
            svg.text(tx, y, text, size, colour, "mono", 400, extra=cls)
        y += lh
    if cut:
        svg.add("</g>")


def card_text(svg: Svg, p, x, y, width, tag_size, reg_right):
    c = CARD
    svg.text(x, y, p["name"], 20, c["ink"], "sans", 500)
    reg = p["registry"]
    label = f'{reg["type"]} {reg["version"]}' if reg["type"] in ("npm", "pypi") else reg["label"]
    svg.text(reg_right, y, label, 13, c["faint"], "mono", 400, anchor="end")
    theme = dict(head_a="#ffffff", head_b="#ffffff", head_b_op=0.5)
    y = heading_lines(svg, x, y + tag_size + 30, wrap(p["tagline"], "sans", 400, tag_size, width, -0.05),
                      tag_size, theme, 1.1, gid=f'{p["id"]}g')
    desc = wrap(p["description"], "sans", 400, 16, width)
    if len(desc) > 2:
        raise SystemExit(f'{p["id"]}: description wraps to {len(desc)} lines; keep it to two')
    y += 4
    for line in desc:
        svg.text(x, y, line, 16, c["soft"], "sans", 400)
        y += 24
    return y


def card_frame(svg: Svg):
    c = CARD
    w, h = svg.w, svg.h
    svg.defs.append('<linearGradient id="lit" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8f8f8f" stop-opacity="0"/>'
                    '<stop offset="0.5" stop-color="#8f8f8f" stop-opacity="0.67"/><stop offset="1" stop-color="#8f8f8f" stop-opacity="0"/></linearGradient>'
                    '<linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#505050" stop-opacity="0.15"/>'
                    '<stop offset="0.7" stop-color="#000" stop-opacity="0"/></linearGradient>')
    svg.add(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="24" fill="{c["bg"]}" stroke="{c["line"]}"/>')
    svg.add(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="24" fill="url(#sheen)"/>')
    svg.add(f'<rect x="{w * 0.2:.0f}" y="0" width="{w * 0.6:.0f}" height="1" fill="url(#lit)"/>')


def alt_for(p) -> str:
    return f'{p["name"]}: {p["tagline"]} {p["description"]}'


# size: canvas, text block (x, y, width, tagline size, version label right edge), picture panel, terminal inset
LAYOUT = {
    "full": dict(w=1000, h=400, text=(40, 64, 340, 38, 410), panel=(440, 8, 992, 392), inset=(32, 36)),
    "half": dict(w=500, h=560, text=(32, 56, 436, 30, 468), panel=(8, 252, 492, 552), inset=(24, 28)),
}


def card(p) -> str:
    L = LAYOUT[p["size"]]
    svg = Svg(L["w"], L["h"], alt_for(p))
    card_frame(svg)
    card_text(svg, p, *L["text"])
    x0, y0, x1, y1 = L["panel"]
    lit_panel(svg, p["id"], x0, y0, x1, y1, 16, p["panel"])
    svg.add(f'<g clip-path="url(#{p["id"]}c)">')
    terminal(svg, p["id"], p["fragment"], x0, y0, x1, y1, x0 + L["inset"][0], y0 + L["inset"][1])
    svg.add("</g>")
    svg.add(f'<rect x="{x0 + 0.5}" y="{y0 + 0.5}" width="{x1 - x0 - 1}" height="{y1 - y0 - 1}" rx="16" '
            f'fill="none" stroke="rgba(255,255,255,0.18)"/>')
    return svg.render()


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


def footer(theme: str):
    t = SCOPE[theme]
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

THEMED = {
    "hero": hero,
    **{l["id"]: chip(l) for l in DATA["links"]},
    "h-built": heading("Things I've built.", "Each one is in use."),
    "h-upstream": heading("Merged upstream.", "Fixes the maintainers took."),
    "footer": footer,
}
CARDS = {p["id"]: p for p in DATA["projects"]}


def attr(s: str) -> str:
    return escape(s, {'"': "&quot;"})


def picture(name: str, alt: str, attrs: str) -> str:
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
            f'<img src="assets/{name}-light.svg" {attrs} alt="{attr(alt)}"></picture>')


def card_img(p, width: str) -> str:
    return (f'<a href="https://github.com/{p["repo"]}"><img src="assets/{p["id"]}.svg" '
            f'width="{width}" alt="{attr(alt_for(p))}"></a>')


def upstream_md() -> list[str]:
    up = DATA["upstream"]
    groups: dict[str, list[str]] = {}
    for key in up["merged"]:
        repo, num = key.split("#")
        note = up["notes"].get(key) or up["titles"].get(key) or f"#{num}"
        groups.setdefault(repo, []).append(f"{note} ([#{num}](https://github.com/{repo}/pull/{num}))")
    out = []
    for repo, items in groups.items():
        meta = up["repos"].get(repo, {})
        name = f'[{meta.get("name", repo.split("/")[1])}](https://github.com/{repo})'
        head = f'**{meta["org"]}** {name}' if "org" in meta else f"**{name}**"
        first = items[0]
        items[0] = first if first.startswith("`") else first[0].upper() + first[1:]
        out.append(f"- {head}: {', '.join(items)}.")
    return out


def card_rows() -> list[str]:
    rows, pair = [], []
    for p in DATA["projects"]:
        if p["size"] == "half":
            pair.append(card_img(p, "49%"))
            if len(pair) == 2:
                rows.append("<p>" + "".join(pair) + "</p>")
                pair = []
        else:
            rows.append(f"<p>{card_img(p, '100%')}</p>")
    if pair:
        rows.append("<p>" + "".join(pair) + "</p>")
    return [r for row in rows for r in (row, "")]


def readme() -> str:
    h = DATA["hero"]
    chips = "\n".join(f'<a href="{l["href"]}">{picture(l["id"], l["alt"], "height=\"48\"")}</a>' for l in DATA["links"])
    parts = [
        "<!-- Generated by build.py from profile.json; edit those, not this file. -->",
        "",
        f'<a href="https://akshit9162.github.io">{picture("hero", h["headline"] + " " + h["line"], "width=\"100%\"")}</a>',
        "",
        f"<p>\n{chips}\n</p>",
        "",
        DATA["intro"],
        "",
        picture("h-built", "Things I've built. Each one is in use.", 'width="100%"'),
        "",
        *card_rows(),
        picture("h-upstream", "Merged upstream. Fixes the maintainers took.", 'width="100%"'),
        "",
        *upstream_md(),
        "",
        "<br>",
        "",
        picture("footer", "Akshit Gupta, written by an oscilloscope beam. Built on a scope. Shipped with proof.", 'width="100%"'),
        "",
    ]
    return "\n".join(parts)


def main(argv: list[str]) -> None:
    names = argv or [*THEMED, *CARDS]
    OUT.mkdir(exist_ok=True)
    for n in names:
        if n in CARDS:
            (OUT / f"{n}.svg").write_text(card(CARDS[n]))
        else:
            for th in THEMES:
                (OUT / f"{n}-{th}.svg").write_text(THEMED[n](th))
    (ROOT / "README.md").write_text(readme())
    print("wrote", ", ".join(names), "and README.md")


if __name__ == "__main__":
    main(sys.argv[1:])
