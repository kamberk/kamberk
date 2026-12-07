#!/usr/bin/env python3
"""
Builds every SVG that README.md shows and writes it to ../assets.

    pip install -r scripts/requirements.txt   # pinned, so local and CI output match
    python scripts/generate.py              # contribution graph dated today
    python scripts/generate.py 2026-12-07   # contribution graph dated a fixed day

To change the content, edit the data below (TERMINAL, CHIPS, PROJECTS,
BUTTONS, GRAPH_TEXT) and run the script again. Every SVG comes in a dark and
a light version, and README.md picks the one that matches the reader's
GitHub theme.

Fonts: Inter Tight and JetBrains Mono, SIL Open Font License 1.1 (see
scripts/fonts). Each SVG embeds only the glyphs it uses, because GitHub
shows SVGs as images and images cannot load outside fonts.
"""
from __future__ import annotations

import base64
import datetime as dt
import io
import random
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "scripts" / "fonts"
OUT = ROOT / "assets"

# --------------------------------------------------------------------------
# Content
# --------------------------------------------------------------------------

HEADLINE = [
    [("Software and websites", "ink")],
    [("that keep working while", "ink")],
    [("the ", "ink"), ("front desk sleeps.", "sig_text")],
]
EYEBROW = "KAMBER KAMBEROVIĆ · FOUNDER OF KAVON"
SUBLINE = ("One developer, from sketch to server. Websites, web apps and Windows "
           "software for clients in Serbia, Montenegro and Germany.")
CHIPS = ["since 2017", "17 case studies", "clients in RS · ME · DE"]
STATUS = "AVAILABLE FOR NEW PROJECTS"

# (command, output) pairs typed into the hero terminal, in order.
TERMINAL = [
    ("whoami", "kambo, founder @ kavon.dev"),
    ("ls stack/", "web/ backend/ mobile/ desktop/"),
    ("uptime", "coding since 2017 · clients since 2021"),
    ("hours", "mon-fri 09:00-17:00 CET · same-day reply"),
]

# Figures come from the case studies on kavon.dev/en/projects/.
PROJECTS = [
    dict(slug="bkc-lpfr", name="BKC L-PFR", kind="Fiscalisation", year=2026,
         desc="A Windows service that signs fiscal receipts with a smart card, "
              "keeps working offline and updates itself.",
         metric=("476", "automated tests"), tags=["TaxCore", "Windows 7 → 11"]),
    dict(slug="hotel-lane", name="Hotel Lane", kind="Online booking", year=2025,
         desc="The website and the front desk software share one list of rooms, "
              "so no room is ever sold twice.",
         metric=("24", "rooms and apartments"), tags=["Halkbank 3D Secure"]),
    dict(slug="ecoled", name="EcoLED", kind="Online store", year=2025,
         desc="Products from 3 suppliers arrive with no manual entry and sell on "
              "ecoled.rs, Ananas and Shoppster.",
         metric=("1,700", "products"), tags=["OTP Bank", "IPS QR"]),
    dict(slug="relax-home", name="Relax Home", kind="Website and SEO", year=2026,
         desc="Prefab houses and log cabins. A blog built on real searches took "
              "Google clicks from 200 to 1,302 a month.",
         metric=("1,302", "clicks a month"), tags=["Next.js", "SEO"]),
    dict(slug="efakture", name="efakture.exe", kind="Government integration", year=2023,
         desc="Point of sale software sends invoices to SEF and delivery notes to "
              "eOtpremnice, without a rewrite.",
         metric=("10,000+", "invoices sent"), tags=["Go", "SEF"]),
    dict(slug="licentra", name="Licentra", kind="Android app", year=2026,
         desc="Customers, licence renewals and margin in one app that works "
              "offline and keeps its data on the phone.",
         metric=("96", "automated tests"), tags=["Android", "offline"]),
]

BUTTONS = [
    dict(id="site", label="kavon.dev", icon="logo", primary=True),
    dict(id="email", label="office@kavon.dev", icon="mail"),
    dict(id="whatsapp", label="WhatsApp", icon="chat"),
    dict(id="location", label="Sjenica, Serbia", icon="pin"),
]

GRAPH_TEXT = "kavon.dev"
GRAPH_TITLE = "kamberk — contributions"
GRAPH_HEADLINE = [("Every commit points to ", "ink"), ("kavon.dev", "sig_text")]
GRAPH_FOOTER = "Pushed from Sjenica, Serbia · Mon-Fri 09:00-17:00 CET"

# 7-row pixel font for the graph. Row 0 is Sunday, the top row on GitHub.
GLYPHS = {
    "k": ["X...", "X...", "X..X", "X.X.", "XX..", "X.X.", "X..X"],
    "a": ["....", "....", ".XX.", "...X", ".XXX", "X..X", ".XXX"],
    "v": [".....", ".....", "X...X", "X...X", ".X.X.", ".X.X.", "..X.."],
    "o": ["....", "....", ".XX.", "X..X", "X..X", "X..X", ".XX."],
    "n": ["....", "....", "XXX.", "X..X", "X..X", "X..X", "X..X"],
    ".": [".", ".", ".", ".", ".", ".", "X"],
    "d": ["...X", "...X", ".XXX", "X..X", "X..X", "X..X", ".XXX"],
    "e": ["....", "....", ".XX.", "X..X", "XXXX", "X...", ".XXX"],
}

# --------------------------------------------------------------------------
# Colours (taken from kavon.dev)
# --------------------------------------------------------------------------

THEMES = {
    "dark": dict(
        bg="#07090e", panel="#0e121a", deep="#0b0f16",
        line="rgba(255,255,255,.08)", line2="rgba(255,255,255,.15)", grid="rgba(255,255,255,.05)",
        ink="#e8ecf3", mute="#8a93a6", dim="#5f687b",
        sig="#3df5a6", sig_text="#3df5a6", sig_soft="rgba(61,245,166,.08)", sig_line="rgba(61,245,166,.38)",
        blue="#6b83ff", glow=0.20, shadow=False, cell_glow=True,
        cells=("#151b25", "#0f3d2d", "#13714d", "#22b07a", "#3df5a6"), flash="#d2ffeb",
    ),
    "light": dict(
        bg="#f7f8fa", panel="#ffffff", deep="#f2f4f7",
        line="rgba(11,15,22,.09)", line2="rgba(11,15,22,.16)", grid="rgba(11,15,22,.06)",
        ink="#0b0f16", mute="#4f586a", dim="#7a8396",
        sig="#12b375", sig_text="#067a4a", sig_soft="rgba(18,179,117,.09)", sig_line="rgba(18,179,117,.45)",
        blue="#4a63e6", glow=0.16, shadow=True, cell_glow=False,
        cells=("#ebedf0", "#bdf2d8", "#69dfab", "#1fb877", "#0a8a55"), flash="#3df5a6",
    ),
}

# The hero terminal is dark in both themes.
TERM = dict(body="#0a0d13", bar="#10151d", border="rgba(255,255,255,.10)",
            ink="#e8ecf3", mute="#8a93a6", dim="#5f687b", sig="#3df5a6")
BRAND_GREEN = "#3df5a6"
INK_DARK = "#07090e"

# --------------------------------------------------------------------------
# Fonts
# --------------------------------------------------------------------------


class Face:
    def __init__(self, family: str, file: str, wmin: int, wmax: int):
        self.family, self.wmin, self.wmax = family, wmin, wmax
        self.path = FONT_DIR / file
        self.upm = TTFont(self.path)["head"].unitsPerEm
        self._metrics: dict[int, tuple] = {}

    def _at(self, wght: int):
        if wght not in self._metrics:
            font = instancer.instantiateVariableFont(TTFont(self.path), {"wght": wght})
            self._metrics[wght] = (font.getBestCmap(), font["hmtx"].metrics)
        return self._metrics[wght]

    def width(self, text: str, size: float, wght: int = 400, ls: float = 0.0) -> float:
        cmap, hmtx = self._at(wght)
        units = 0
        for ch in text:
            if ord(ch) not in cmap:
                raise SystemExit(f"{self.family} has no glyph for {ch!r} (in {text!r})")
            units += hmtx[cmap[ord(ch)]][0]
        return units * size / self.upm + ls * len(text)

    def css(self, chars: set[str]) -> str:
        # Keep the font's own timestamp so the same input always gives the same SVG.
        font = TTFont(self.path, recalcTimestamp=False)
        opts = subset.Options()
        opts.hinting = False
        opts.desubroutinize = True
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(chars | {" "})))
        sub.subset(font)
        font.flavor = "woff2"
        buf = io.BytesIO()
        font.save(buf)
        data = base64.b64encode(buf.getvalue()).decode("ascii")
        return (f"@font-face{{font-family:'{self.family}';font-weight:{self.wmin} {self.wmax};"
                f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")


FACES = {
    "s": Face("Kavon Sans", "InterTight.woff2", 400, 800),
    "m": Face("Kavon Mono", "JetBrainsMono.woff2", 400, 600),
}


def tw(text, size, font="s", wght=400, ls=0.0):
    return FACES[font].width(text, size, wght, ls)


def wrap(text, size, max_w, font="s", wght=400):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and tw(trial, size, font, wght) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur]


# --------------------------------------------------------------------------
# SVG writer
# --------------------------------------------------------------------------

BASE_CSS = (
    ".s{font-family:'Kavon Sans','Inter Tight',Inter,'Segoe UI',system-ui,sans-serif}"
    ".m{font-family:'Kavon Mono','JetBrains Mono',ui-monospace,Consolas,monospace}"
    "@keyframes show{from{opacity:0}to{opacity:1}}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


def n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


class Svg:
    def __init__(self, w, h, theme, title, desc):
        self.w, self.h, self.t = w, h, theme
        self.title, self.desc = title, desc
        self.defs: list[str] = []
        self.css: list[str] = []
        self.body: list[str] = []
        self.chars = {"s": set(), "m": set()}

    def add(self, *parts):
        self.body.extend(parts)

    def color(self, key):
        return self.t.get(key, key)

    def text(self, x, y, parts, *, font="s", size=16, weight=400, fill="ink",
             anchor="start", ls=0.0, style="", to=None):
        """parts: a string, or a list of (text, colour) pairs drawn as tspans."""
        if isinstance(parts, str):
            parts = [(parts, None)]
        inner = []
        for txt, col in parts:
            self.chars[font].update(txt)
            inner.append(f'<tspan fill="{self.color(col)}">{escape(txt)}</tspan>' if col else escape(txt))
        attrs = [f'x="{n(x)}"', f'y="{n(y)}"', f'class="{font}"', f'font-size="{n(size)}"']
        if weight != 400:
            attrs.append(f'font-weight="{weight}"')
        attrs.append(f'fill="{self.color(fill)}"')
        if anchor != "start":
            attrs.append(f'text-anchor="{anchor}"')
        if ls:
            attrs.append(f'letter-spacing="{n(ls)}"')
        if style:
            attrs.append(f'style="{style}"')
        el = f'<text {" ".join(attrs)}>{"".join(inner)}</text>'
        (to if to is not None else self.body).append(el)

    def render(self) -> str:
        fonts = "".join(FACES[k].css(v) for k, v in self.chars.items() if v)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="title desc">'
            f'<title id="title">{escape(self.title)}</title><desc id="desc">{escape(self.desc)}</desc>'
            f'<defs><style>{fonts}{BASE_CSS}{"".join(self.css)}</style>{"".join(self.defs)}</defs>'
            f'{"".join(self.body)}</svg>\n'
        )


def logo(x, y, size):
    """The K mark from kavon.dev/favicon.svg."""
    return (
        f'<svg x="{n(x)}" y="{n(y)}" width="{n(size)}" height="{n(size)}" viewBox="-18 -6 84 84">'
        '<rect x="-18" y="-6" width="84" height="84" rx="18.375" fill="#0b0c0e"/>'
        '<g fill="none" stroke="#c9b79c" stroke-width="12" stroke-linecap="butt" '
        'stroke-linejoin="miter" stroke-miterlimit="1.2">'
        '<path d="M6 0V72"/><path d="M42 0 6 36"/><path d="M6 36 42 72"/></g></svg>'
    )


def traffic_lights(x, y):
    return "".join(
        f'<circle cx="{n(x + i * 18)}" cy="{n(y)}" r="5.5" fill="{c}"/>'
        for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840"))
    )


def chip(s: Svg, x, y, label, *, size=12, h=30, font="m", fill="rgba(0,0,0,0)",
         stroke="line2", color="mute", pad=14, anchor="start"):
    w = tw(label, size, font) + pad * 2
    if anchor == "end":
        x -= w
    s.add(f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{n(w - 1)}" height="{n(h - 1)}" '
          f'rx="{n((h - 1) / 2)}" fill="{s.color(fill)}" stroke="{s.color(stroke)}"/>')
    s.text(x + w / 2, y + h / 2 + size * 0.36, label, font=font, size=size, fill=color, anchor="middle")
    return w


# --------------------------------------------------------------------------
# Hero
# --------------------------------------------------------------------------


def hero(t) -> str:
    # Lay out the left column first; the card height follows from it.
    # GitHub shows a profile README about 790 px wide, so 1000 keeps small text readable.
    W, L = 1000, 48
    tW, tH = 380, 322
    tx = W - L - tW
    col_w = tx - 40 - L
    eyebrow_y = 150
    hs = 52
    while max(tw("".join(p for p, _ in line), hs, "s", 600, -hs * .03) for line in HEADLINE) > col_w:
        hs -= 1
    head_ys = [eyebrow_y + hs * 1.2 + i * hs * 1.07 for i in range(len(HEADLINE))]
    sub = wrap(SUBLINE, 17, col_w)
    sub_ys = [head_ys[-1] + 44 + i * 26 for i in range(len(sub))]
    chips_y = sub_ys[-1] + 30
    H = round(chips_y + 30 + 54)

    s = Svg(W, H, t, "Kamber Kamberović, founder of Kavon",
            "Software and websites that keep working while the front desk sleeps. "
            "One developer, from sketch to server, in Sjenica, Serbia.")
    s.defs += [
        f'<clipPath id="card"><rect width="{W}" height="{H}" rx="28"/></clipPath>',
        f'<pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse">'
        f'<path d="M48 .5H.5V48" fill="none" stroke="{t["grid"]}"/></pattern>',
        '<radialGradient id="fade" cx=".78" cy=".1" r=".8"><stop offset="0" stop-color="#fff"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>',
        f'<mask id="gm"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>',
        f'<radialGradient id="g1" cx=".88" cy="-.05" r=".7"><stop offset="0" stop-color="{t["sig"]}" '
        f'stop-opacity="{t["glow"]}"/><stop offset="1" stop-color="{t["sig"]}" stop-opacity="0"/></radialGradient>',
        f'<radialGradient id="g2" cx="0" cy="1.1" r=".6"><stop offset="0" stop-color="{t["blue"]}" '
        f'stop-opacity="{n(t["glow"] * .55)}"/><stop offset="1" stop-color="{t["blue"]}" stop-opacity="0"/></radialGradient>',
    ]
    s.add(
        '<g clip-path="url(#card)">',
        f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>',
        f'<rect width="{W}" height="{H}" fill="url(#grid)" mask="url(#gm)"/>',
        f'<rect width="{W}" height="{H}" fill="url(#g1)"/>',
        f'<rect width="{W}" height="{H}" fill="url(#g2)"/>',
        '</g>',
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="27.5" fill="none" stroke="{t["line"]}"/>',
    )

    # Top bar: logo, wordmark, status pill.
    s.add(logo(L, 38, 36))
    s.text(L + 50, 63, "Kavon", size=22, weight=600, ls=-0.3)
    x = L + 50 + tw("Kavon", 22, "s", 600, -0.3) + 14
    s.add(f'<path d="M{n(x)} 47V65" stroke="{t["line2"]}"/>')
    s.text(x + 14, 62, "kavon.dev", font="m", size=13, fill="dim")

    size, ls = 11.5, 1.3
    pw = 34 + tw(STATUS, size, "m", 400, ls) + 14
    px = W - L - pw
    s.css.append("@keyframes ping{from{transform:scale(1);opacity:.7}to{transform:scale(3);opacity:0}}"
                 ".ping{transform-box:fill-box;transform-origin:center;animation:ping 2s cubic-bezier(0,0,.2,1) infinite}")
    s.add(f'<rect x="{n(px + .5)}" y="41.5" width="{n(pw - 1)}" height="29" rx="14.5" '
          f'fill="{t["sig_soft"]}" stroke="{t["sig_line"]}"/>',
          f'<circle class="ping" cx="{n(px + 19)}" cy="56" r="3.5" fill="{t["sig"]}"/>',
          f'<circle cx="{n(px + 19)}" cy="56" r="3.5" fill="{t["sig"]}"/>')
    s.text(px + 34, 60.2, STATUS, font="m", size=size, ls=ls, fill="sig_text")

    # Left column.
    s.text(L, eyebrow_y, EYEBROW, font="m", size=12.5, ls=1.6, fill="sig_text")
    for y, line in zip(head_ys, HEADLINE):
        s.text(L, y, line, size=hs, weight=600, ls=-hs * .03)
    for y, line in zip(sub_ys, sub):
        s.text(L, y, line, size=17, fill="mute")
    cx = L
    for label in CHIPS:
        cx += chip(s, cx, chips_y, label) + 10
    if cx - 10 > L + col_w:
        raise SystemExit("hero chips are wider than the left column")

    # Terminal, centred on the left column's content.
    ty = round((eyebrow_y - 12 + chips_y + 30) / 2 - tH / 2)
    fs = 13.5
    cw = tw("a", fs, "m")
    s.defs.append(f'<clipPath id="term"><rect x="{tx}" y="{ty}" width="{tW}" height="{tH}" rx="16"/></clipPath>')
    if t["shadow"]:
        s.defs.append('<filter id="sh" x="-20%" y="-20%" width="140%" height="150%">'
                      '<feDropShadow dx="0" dy="18" stdDeviation="22" flood-color="#0b0f16" flood-opacity=".22"/></filter>')
        s.add(f'<rect x="{tx}" y="{ty}" width="{tW}" height="{tH}" rx="16" fill="{TERM["body"]}" filter="url(#sh)"/>')
    s.add('<g clip-path="url(#term)">',
          f'<rect x="{tx}" y="{ty}" width="{tW}" height="{tH}" fill="{TERM["body"]}"/>',
          f'<rect x="{tx}" y="{ty}" width="{tW}" height="38" fill="{TERM["bar"]}"/>',
          f'<path d="M{tx} {ty + 38.5}H{tx + tW}" stroke="rgba(255,255,255,.07)"/>',
          traffic_lights(tx + 20, ty + 19))
    s.text(tx + tW / 2, ty + 23.5, "kambo@sjenica: ~", font="m", size=12, fill=TERM["dim"], anchor="middle")

    lx, ly, step = tx + 22, ty + 38 + 34, 27
    clock = 0.8
    widest = max(tw(f"$ {c}", fs, "m") for c, _ in TERMINAL)
    widest = max([widest] + [tw(o, fs, "m") for _, o in TERMINAL])
    if lx + widest > tx + tW - 16:
        raise SystemExit("a terminal line is wider than the terminal")
    for i, (cmd, out) in enumerate(TERMINAL):
        y = ly + i * 2 * step
        cmd_x = lx + 2 * cw
        width = tw(cmd, fs, "m")
        dur = 0.08 * len(cmd) + 0.1
        s.add(f'<g style="animation:show .01s {n(clock)}s both">')
        s.text(lx, y, [("$", TERM["sig"]), (" ", None), (cmd, TERM["ink"])], font="m", size=fs, fill=TERM["ink"])
        s.css.append(f"@keyframes tp{i}{{from{{transform:translateX(-{n(width + 2)}px)}}to{{transform:none}}}}")
        s.add(f'<rect x="{n(cmd_x + width + 1)}" y="{n(y - 14)}" width="{n(width + 3)}" height="20" '
              f'fill="{TERM["body"]}" style="animation:tp{i} {n(dur)}s steps({len(cmd)}) {n(clock)}s both"/>',
              '</g>')
        clock += dur + 0.2
        s.text(lx, y + step, out, font="m", size=fs, fill=TERM["mute"],
               style=f"animation:show .01s {n(clock)}s both")
        clock += 0.45
    y = ly + len(TERMINAL) * 2 * step
    s.css.append("@keyframes blink{50%{opacity:0}}")
    s.text(lx, y, "$", font="m", size=fs, fill=TERM["sig"], style=f"animation:show .01s {n(clock)}s both")
    s.add(f'<rect x="{n(lx + 2 * cw)}" y="{n(y - 12.5)}" width="{n(cw)}" height="16" rx="1" fill="{TERM["sig"]}" '
          f'style="animation:show .01s {n(clock)}s both,blink 1.1s step-end {n(clock)}s infinite"/>',
          '</g>',
          f'<rect x="{tx + .5}" y="{ty + .5}" width="{tW - 1}" height="{tH - 1}" rx="15.5" fill="none" stroke="{TERM["border"]}"/>')
    return s.render()


# --------------------------------------------------------------------------
# Project cards
# --------------------------------------------------------------------------


CARD_W, CARD_P, DESC_SIZE = 480, 24, 15


def desc_lines(p):
    return wrap(p["desc"], DESC_SIZE, CARD_W - 2 * CARD_P)


def card(t, p, index, rows) -> str:
    """rows: description lines of the longest card, so every card has the same height."""
    W, P = CARD_W, CARD_P
    lines = desc_lines(p)
    if rows > 3:
        raise SystemExit(f"a project description needs {rows} lines, keep it to 3")
    div_y = 108 + (rows - 1) * 21 + 24
    metric_y = div_y + 41
    H = metric_y + 23
    s = Svg(W, H, t, f'{p["name"]}, {p["kind"].lower()}, {p["year"]}',
            f'{p["desc"]} {p["metric"][0]} {p["metric"][1]}.')
    s.defs += [
        f'<clipPath id="c"><rect width="{W}" height="{H}" rx="20"/></clipPath>',
        f'<radialGradient id="g" cx="1" cy="0" r=".9"><stop offset="0" stop-color="{t["sig"]}" '
        f'stop-opacity="{n(t["glow"] * .45)}"/><stop offset="1" stop-color="{t["sig"]}" stop-opacity="0"/></radialGradient>',
    ]
    s.add('<g clip-path="url(#c)">',
          f'<rect width="{W}" height="{H}" fill="{t["panel"]}"/>',
          f'<rect width="{W}" height="{H}" fill="url(#g)"/>',
          '</g>',
          f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="19.5" fill="none" stroke="{t["line"]}"/>')
    s.text(P, 40, f'{index + 1:02d} / {p["kind"].upper()} · {p["year"]}', font="m", size=12, ls=1.1, fill="sig_text")
    s.text(W - P, 43, "↗", size=19, fill="dim", anchor="end")
    s.text(P, 80, p["name"], size=27, weight=600, ls=-0.5)
    for i, line in enumerate(lines):
        s.text(P, 108 + i * 21, line, size=DESC_SIZE, fill="mute")
    s.add(f'<path d="M{P} {div_y + .5}H{W - P}" stroke="{t["line"]}"/>')
    num, label = p["metric"]
    s.text(P, metric_y, num, size=28, weight=600, ls=-0.5, fill="sig_text")
    label_x = P + tw(num, 28, "s", 600, -0.5) + 9
    s.text(label_x, metric_y - 3, label, font="m", size=12, fill="mute")
    right = W - P
    left_limit = label_x + tw(label, 12, "m") + 14
    for tag in reversed(p["tags"]):
        w = tw(tag, 11.5, "m") + 22
        if right - w < left_limit:
            raise SystemExit(f'tags of {p["name"]} collide with its metric')
        chip(s, right, metric_y - 20, tag, size=11.5, h=24, pad=11, fill="deep", stroke="line", anchor="end")
        right -= w + 7
    return s.render()


# --------------------------------------------------------------------------
# Contact buttons
# --------------------------------------------------------------------------

ICONS = {
    "mail": '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="m4 7.5 8 5.5 8-5.5"/>',
    "chat": '<path d="M20.5 11.6a8.4 8.4 0 0 1-12.3 7.5L3.5 20.5l1.4-4.5a8.4 8.4 0 1 1 15.6-4.4z"/>'
            '<path d="M9 9.2c.2 2.4 2.6 4.8 5 5"/>',
    "pin": '<path d="M12 21s-6.5-5.7-6.5-11.2a6.5 6.5 0 0 1 13 0C18.5 15.3 12 21 12 21z"/>'
           '<circle cx="12" cy="9.8" r="2.4"/>',
}


def button(t, b) -> str:
    H, size, wght = 44, 15.5, 500
    primary = b.get("primary", False)
    label = b["label"] + ("  ↗" if primary else "")
    W = round(18 + 20 + 10 + tw(label, size, "s", wght) + 20)
    s = Svg(W, H, t, b["label"], b["label"])
    if primary:
        fill, stroke, color = BRAND_GREEN, ("rgba(6,122,74,.35)" if t["shadow"] else BRAND_GREEN), INK_DARK
    else:
        fill, stroke, color = t["panel"], t["line2"], t["ink"]
    s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="{n((H - 1) / 2)}" fill="{fill}" stroke="{stroke}"/>')
    if b["icon"] == "logo":
        s.add(logo(18, 12, 20))
    else:
        ic = INK_DARK if primary else t["sig_text"]
        s.add(f'<g transform="translate(18 12) scale(.8333)" fill="none" stroke="{ic}" stroke-width="1.9" '
              f'stroke-linecap="round" stroke-linejoin="round">{ICONS[b["icon"]]}</g>')
    s.text(48, H / 2 + size * 0.35, label, size=size, weight=wght, fill=color)
    return s.render()


# --------------------------------------------------------------------------
# Contribution graph
# --------------------------------------------------------------------------

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def letter_cells(text):
    """Returns (width, {(col, row)}) for text drawn with GLYPHS."""
    cells, col = set(), 0
    for i, ch in enumerate(text):
        g = GLYPHS[ch]
        for r, row in enumerate(g):
            for c, px in enumerate(row):
                if px == "X":
                    cells.add((col + c, r))
        col += len(g[0]) + (1 if i < len(text) - 1 else 0)
    return col, cells


def graph(t, today: dt.date) -> str:
    # Close to GitHub's own graph once the README scales it to ~790 px.
    W, H = 972, 309
    COLS, STEP, CELL = 53, 16, 13
    gx, gy = 80, 128
    PAD = 32
    s = Svg(W, H, t, f"{GRAPH_TEXT} written in a GitHub style contribution graph",
            f"A year of contribution squares, {GRAPH_TEXT} spelled out in the brightest green.")

    last_sunday = today - dt.timedelta(days=(today.weekday() + 1) % 7)
    first = last_sunday - dt.timedelta(weeks=COLS - 1)

    width, letters = letter_cells(GRAPH_TEXT)
    start = (COLS - 1 - width) // 2
    letters = {(c + start, r) for c, r in letters}
    halo = {(c + dc, r + dr) for c, r in letters for dc in (-1, 0, 1) for dr in (-1, 0, 1)}

    rng = random.Random(2017)
    levels = {}
    for c in range(COLS):
        for r in range(7):
            roll = rng.random()
            if (c, r) in letters:
                levels[(c, r)] = 4
            elif (c, r) in halo:
                levels[(c, r)] = 0
            else:
                levels[(c, r)] = 1 if roll < .085 else 2 if roll < .115 else 3 if roll < .125 else 0

    # Window.
    s.defs += [
        f'<clipPath id="win"><rect width="{W}" height="{H}" rx="20"/></clipPath>',
        f'<radialGradient id="g" cx=".5" cy=".55" r=".6"><stop offset="0" stop-color="{t["sig"]}" '
        f'stop-opacity="{n(t["glow"] * .35)}"/><stop offset="1" stop-color="{t["sig"]}" stop-opacity="0"/></radialGradient>',
    ]
    s.add('<g clip-path="url(#win)">',
          f'<rect width="{W}" height="{H}" fill="{t["panel"]}"/>',
          f'<rect width="{W}" height="{H}" fill="url(#g)"/>',
          f'<rect width="{W}" height="40" fill="{t["deep"]}"/>',
          f'<path d="M0 40.5H{W}" stroke="{t["line"]}"/>',
          traffic_lights(22, 20),
          '</g>',
          f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="19.5" fill="none" stroke="{t["line2"]}"/>')
    s.text(W / 2, 24.5, GRAPH_TITLE, font="m", size=12, fill="dim", anchor="middle")

    s.text(PAD, 77, GRAPH_HEADLINE, size=18, weight=500)
    span = f"{MONTHS[first.month - 1]} {first.year} — {MONTHS[today.month - 1]} {today.year}"
    s.text(W - PAD, 76, span, font="m", size=12, fill="dim", anchor="end")

    box_y, box_h = 96, 185
    s.add(f'<rect x="{PAD + .5}" y="{box_y + .5}" width="{W - 2 * PAD - 1}" height="{box_h - 1}" rx="12" '
          f'fill="{t["bg"]}" stroke="{t["line"]}"/>')

    # Month labels where a new month starts, skipped when they would crowd.
    marks, prev = [], None
    for c in range(COLS):
        month = (first + dt.timedelta(weeks=c)).month
        if month != prev:
            marks.append((c, MONTHS[month - 1]))
            prev = month
    marks = [m for i, m in enumerate(marks) if i + 1 == len(marks) or marks[i + 1][0] - m[0] >= 3]
    for c, name in marks:
        s.text(gx + c * STEP, gy - 8, name, font="m", size=11.5, fill="dim")
    for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        s.text(gx - 8, gy + r * STEP + 10.5, name, font="m", size=11.5, fill="dim", anchor="end")

    # Cells.
    base, lit = [], []
    for c in range(COLS):
        for r in range(7):
            if first + dt.timedelta(days=c * 7 + r) > today:
                continue
            x, y = gx + c * STEP, gy + r * STEP
            lvl = levels[(c, r)]
            if (c, r) in letters:
                base.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{t["cells"][0]}"/>')
                k = c - start
                pop = .4 + k * .055 + r * .015
                wave = 3.4 + k * .035
                lit.append(f'<rect class="lt" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" '
                           f'fill="{t["cells"][4]}" style="animation-delay:{n(pop)}s,{n(wave)}s"/>')
            else:
                base.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{t["cells"][lvl]}"/>')
    s.css.append(
        "@keyframes pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:none}}"
        f'@keyframes wave{{0%,14%,100%{{fill:{t["cells"][4]}}}7%{{fill:{t["flash"]}}}}}'
        ".lt{transform-box:fill-box;transform-origin:center;"
        "animation:pop .5s cubic-bezier(.2,.7,.2,1) both,wave 7s ease-in-out infinite}"
    )
    s.add(*base)
    if t["cell_glow"]:
        s.defs.append(
            f'<filter id="glow" filterUnits="userSpaceOnUse" x="{gx - 30}" y="{gy - 30}" '
            f'width="{COLS * STEP + 60}" height="{7 * STEP + 60}">'
            '<feGaussianBlur stdDeviation="6" result="b"/>'
            '<feComponentTransfer in="b" result="b"><feFuncA type="linear" slope=".5"/></feComponentTransfer>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
        s.add('<g filter="url(#glow)">', *lit, '</g>')
    else:
        s.add(*lit)

    # Footer row: note on the left, legend on the right.
    fy = gy + 7 * STEP - 3 + 28
    s.text(PAD + 14, fy, GRAPH_FOOTER, font="m", size=11.5, fill="dim")
    right = gx + COLS * STEP - 3
    s.text(right, fy, "More", font="m", size=11, fill="dim", anchor="end")
    x = right - tw("More", 11, "m") - 8 - 5 * 14 + 3
    for lvl in range(5):
        s.add(f'<rect x="{x + lvl * 14}" y="{fy - 9.5}" width="11" height="11" rx="2" fill="{t["cells"][lvl]}"/>')
    s.text(x - 8, fy, "Less", font="m", size=11, fill="dim", anchor="end")
    return s.render()


# --------------------------------------------------------------------------


def main():
    today = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    OUT.mkdir(exist_ok=True)
    files = {}
    for name, t in THEMES.items():
        files[f"hero-{name}.svg"] = hero(t)
        files[f"contributions-{name}.svg"] = graph(t, today)
        rows = max(len(desc_lines(p)) for p in PROJECTS)
        for i, p in enumerate(PROJECTS):
            files[f'project-{p["slug"]}-{name}.svg'] = card(t, p, i, rows)
        for b in BUTTONS:
            files[f'button-{b["id"]}-{name}.svg'] = button(t, b)
    for fname, svg in files.items():
        (OUT / fname).write_text(svg, encoding="utf-8", newline="\n")
    print(f"wrote {len(files)} files to {OUT.relative_to(ROOT)}/ (graph dated {today})")


if __name__ == "__main__":
    main()
