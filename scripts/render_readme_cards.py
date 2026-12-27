"""Render the animated SVG cards used by README.md.

Every card is a self-contained SVG: fonts are subset to the exact characters
the card uses and embedded as base64 WOFF2, animations are CSS keyframes, and
a prefers-reduced-motion rule shows the finished state without motion.

    python3 scripts/render_readme_cards.py           # animated cards
    STATIC=1 python3 scripts/render_readme_cards.py  # final frame only (for previews)

Needs: fonttools, brotli.
"""
import base64, datetime as dt, html, io, json, os, textwrap
from collections import OrderedDict
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
import logging
logging.getLogger("fontTools").setLevel(logging.ERROR)

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
CARDS = ROOT / "cards"
STATIC = os.environ.get("STATIC") == "1"

# ---- theme: nord surface + sky-blue accent (matches the stats cards) ----
BG = "#2e3440"
PANEL = "#3b4252"
LINE = "#434c5e"
TEXT = "#eceff4"
MUTED = "#a3adbf"
DIM = "#6b778d"
ACCENT = "#7dd3fc"
HEAT = ["#3b4252", "#1e4a63", "#2b7299", "#4fa8d4", "#7dd3fc"]

FONT_FILES = {
    "serif": ("InstrumentSerif-Regular.ttf", None),
    "sans": ("Geist-Variable.ttf", 400),
    "sansb": ("Geist-Variable.ttf", 600),
    "mono": ("GeistMono-Variable.ttf", 400),
}
FAMILY = {"serif": "IS", "sans": "GS", "sansb": "GSB", "mono": "GM"}


def font_face(key, chars):
    """Subset one font to `chars` and return an @font-face rule."""
    fname, wght = FONT_FILES[key]
    font = TTFont(FONTS / fname)
    if wght is not None and "fvar" in font:
        font = instancer.instantiateVariableFont(font, {"wght": wght})
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(set(chars))) or " ")
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:{FAMILY[key]};src:url(data:font/woff2;base64,{b64}) format('woff2');}}"


class Card:
    """Collects SVG elements and the characters each font must carry."""

    def __init__(self, w, h, title, rx=14):
        self.w, self.h, self.title, self.rx = w, h, title, rx
        self.parts = []
        self.chars = {k: set() for k in FONT_FILES}
        self.css = []

    def text(self, x, y, s, font="sans", size=14, fill=TEXT, cls="", anchor="start", extra=""):
        self.chars[font].update(s)
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        c = f' class="{cls}"' if cls else ""
        self.parts.append(
            f'<text x="{x}" y="{y}" font-family="{FAMILY[font]}" font-size="{size}" fill="{fill}"{a}{c}{extra}>'
            f"{html.escape(s)}</text>")

    def raw(self, s):
        self.parts.append(s)

    def render(self):
        faces = "".join(font_face(k, v) for k, v in self.chars.items() if v)
        motion = "" if STATIC else "".join(self.css)
        reduce = "@media (prefers-reduced-motion: reduce){*{animation:none!important;}}"
        # In STATIC mode, or with reduced motion, every element shows its final frame,
        # because each animated element starts from its final state (no fill-mode backwards
        # trick is needed when the animation is removed).
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{html.escape(self.title)}">'
            f"<title>{html.escape(self.title)}</title>"
            f"<style>{faces}{motion}{reduce}</style>"
            f'<rect x="0.5" y="0.5" width="{self.w-1}" height="{self.h-1}" rx="{self.rx}" fill="{BG}" stroke="{ACCENT}" stroke-opacity="0.45"/>'
            + "".join(self.parts) + "</svg>\n")


def anim(card, cls, keyframes, dur, delay=0.0, ease="cubic-bezier(.2,.7,.2,1)", extra=""):
    """Register a CSS animation for elements with class `cls` (fill-mode both)."""
    name = "k" + cls
    card.css.append(f"@keyframes {name}{{{keyframes}}}")
    card.css.append(f".{cls}{{animation:{name} {dur}s {ease} {delay:.2f}s both;{extra}}}")


FADE_UP = "from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}"
FADE = "from{opacity:0}to{opacity:1}"


# ------------------------------------------------------------------ hero
def hero():
    c = Card(1000, 360, "Farhan Abid — CS Student @ FAST-NUCES Karachi")
    c.text(48, 62, "~/farhan  $ whoami", "mono", 14, DIM, "h0")
    anim(c, "h0", FADE, .5, .1)
    c.text(46, 138, "Farhan Abid", "serif", 78, TEXT, "h1")
    anim(c, "h1", FADE_UP, .8, .35)
    c.text(48, 176, "CS Student @ FAST-NUCES Karachi", "sans", 20, ACCENT, "h2")
    anim(c, "h2", FADE_UP, .7, .6)
    rows = [
        ("building", "FLAMEPRINT · ChronoDB · Stack Smash Lab"),
        ("hacking", "NASA Space Apps 2026 · YE Digital Hackathon"),
        ("learning", "AI engineering · cybersecurity · systems"),
        ("stack", "C++ · Python · TypeScript · x86 Assembly"),
    ]
    for i, (k, v) in enumerate(rows):
        y = 228 + i * 28
        cls = f"r{i}"
        c.raw(f'<g class="{cls}">')
        c.raw(f'<circle cx="52" cy="{y-5}" r="3" fill="{ACCENT}"/>')
        c.text(66, y, k, "mono", 13, DIM)
        c.text(150, y, v, "sans", 15, TEXT)
        c.raw("</g>")
        anim(c, cls, FADE_UP, .5, .9 + i * .15)
    # blinking cursor after the last row
    c.raw(f'<rect class="cur" x="48" y="{228 + 4*28 - 12}" width="9" height="15" fill="{ACCENT}"/>')
    if not STATIC:
        c.css.append("@keyframes kcur{0%,49%{opacity:1}50%,100%{opacity:0}}"
                     ".cur{animation:kcur 1.1s steps(1) 1.6s infinite;}")

    # ASCII portrait, printed row by row with a scan line
    lines = (ROOT / "data" / "portrait.txt").read_text().rstrip("\n").split("\n")
    size, lh = 9.4, 10.3
    cw = size * 0.6
    x0 = 1000 - 40 - max(len(l) for l in lines) * cw
    y0 = 40
    ramp = " .:-=+*#%@"
    shade = {0: .30, 1: .30, 2: .45, 3: .55, 4: .65, 5: .75, 6: .85, 7: .95, 8: 1, 9: 1}
    c.raw(f'<g font-family="{FAMILY["mono"]}" font-size="{size}" fill="{ACCENT}" xml:space="preserve">')
    for i, line in enumerate(lines):
        c.chars["mono"].update(line)
        spans, j = [], 0
        while j < len(line):  # group runs of equal brightness into one tspan
            k = j
            lv = ramp.find(line[j])
            while k < len(line) and ramp.find(line[k]) == lv:
                k += 1
            seg = html.escape(line[j:k])
            if line[j] != " ":  # explicit x per run, so leading spaces never collapse
                spans.append(f'<tspan x="{x0 + j*cw:.1f}" fill-opacity="{shade[lv]}">{seg}</tspan>')
            j = k
        c.raw(f'<text class="p{i}" x="{x0:.1f}" y="{y0 + i*lh:.1f}">{"".join(spans)}</text>')
        anim(c, f"p{i}", FADE, .25, .5 + i * .05, "linear")
    c.raw("</g>")
    end = y0 + len(lines) * lh
    c.raw(f'<rect class="scan" x="{x0-6:.1f}" y="{y0-10}" width="{1000-44-x0+12:.1f}" height="2" fill="{ACCENT}" opacity="0"/>')
    if not STATIC:
        c.css.append(f"@keyframes kscan{{0%{{opacity:.9;transform:translateY(0)}}96%{{opacity:.9}}"
                     f"100%{{opacity:0;transform:translateY({end-y0+6:.0f}px)}}}}"
                     f".scan{{animation:kscan {.5+len(lines)*.05:.2f}s linear .5s both;}}")
    return c


# ------------------------------------------------------------------ tiles
TILES = {
    "build": ("01", "BUILD", "things I made", [
        ("FLAMEPRINT", "NASA fire-safety insights"),
        ("ChronoDB", "time-travel key-value store"),
        ("Stack Smash Lab", "x86 buffer-overflow simulator"),
    ], "see the repos"),
    "hack": ("02", "HACK", "where I competed", [
        ("NASA Space Apps 2026", "Galactic Problem Solver"),
        ("YE Digital Hackathon", "2026 participant"),
        ("FLAMEPRINT", "our Space Apps entry"),
    ], "open FLAMEPRINT"),
    "learn": ("03", "LEARN", "what I am studying", [
        ("FAST-NUCES CS", "DSA · COAL · Discrete · LA"),
        ("AI engineering", "roadmap in progress"),
        ("Cybersecurity", "roadmap in progress"),
    ], "see coursework"),
}


def tile(key):
    num, word, sub, items, cta = TILES[key]
    c = Card(325, 250, f"{word} — {sub}")
    c.text(26, 42, num, "mono", 13, ACCENT, "t0")
    c.text(299, 42, sub, "mono", 12, DIM, "t0", anchor="end")
    anim(c, "t0", FADE, .5, .1)
    c.text(24, 96, word, "serif", 52, TEXT, "t1")
    anim(c, "t1", FADE_UP, .7, .25)
    c.raw(f'<rect class="t2" x="26" y="110" width="273" height="1" fill="{LINE}"/>')
    c.raw(f'<rect class="t3" x="26" y="110" width="60" height="1.5" fill="{ACCENT}"/>')
    anim(c, "t2", FADE, .4, .45)
    anim(c, "t3", "from{transform:scaleX(0)}to{transform:scaleX(1)}", .8, .5, extra="transform-origin:26px 110px")
    for i, (a, b) in enumerate(items):
        y = 138 + i * 32
        c.raw(f'<g class="i{i}">')
        c.text(26, y, a, "sansb", 14, TEXT)
        c.text(26, y + 15, b, "sans", 12, MUTED)
        c.raw("</g>")
        anim(c, f"i{i}", FADE_UP, .5, .7 + i * .14)
    c.text(299, 232, cta + "  →", "mono", 11, ACCENT, "t4", anchor="end")
    anim(c, "t4", FADE, .5, 1.3)
    return c


# ------------------------------------------------------------------ contributions
def load_days():
    data = json.loads((ROOT / "data" / "contributions.json").read_text())
    days = [(dt.date.fromisoformat(d["date"]), d["count"]) for d in data["days"]]
    return days, data.get("total", sum(n for _, n in days))


def level(n, peak):
    if n <= 0:
        return 0
    if peak <= 4:
        return min(4, n)
    q = n / peak
    return 1 if q <= .25 else 2 if q <= .5 else 3 if q <= .75 else 4


def heatmap():
    days, total = load_days()
    c = Card(1000, 232, "Contribution calendar for the last 12 months")
    c.text(32, 46, "Contributions", "serif", 30, TEXT, "a0")
    c.text(968, 44, f"{total} in the last year", "mono", 13, ACCENT, "a0", anchor="end")
    anim(c, "a0", FADE_UP, .6, .1)
    peak = max([n for _, n in days] or [1])
    cell, gap = 13, 3.4
    start = days[0][0]
    x0, y0 = 66, 78
    # weekday labels
    for wd, lab in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        c.text(30, y0 + wd * (cell + gap) + 11, lab, "mono", 10, DIM)
    last_month = None
    first_wd = (start.weekday() + 1) % 7  # Sunday = 0, like GitHub
    for i, (d, n) in enumerate(days):
        idx = i + first_wd
        col, row = idx // 7, idx % 7
        x, y = x0 + col * (cell + gap), y0 + row * (cell + gap)
        if d.day <= 7 and row == 0 or (i == 0):
            if d.month != last_month and col < 52:
                c.text(x, y0 - 10, d.strftime("%b"), "mono", 10, DIM)
                last_month = d.month
        lv = level(n, peak)
        cls = f"c{col}"
        c.raw(f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3" fill="{HEAT[lv]}">'
              f"<title>{d.isoformat()}: {n}</title></rect>")
    ncols = (len(days) + first_wd + 6) // 7
    for col in range(ncols):
        anim(c, f"c{col}", "from{opacity:0;transform:scale(.4)}to{opacity:1;transform:none}",
             .4, .3 + col * .025, extra="transform-box:fill-box;transform-origin:center")
    # legend
    lx = 968 - 5 * (cell + 3) - 70
    c.text(lx - 8, 214, "less", "mono", 10, DIM, anchor="end")
    for k, col in enumerate(HEAT):
        c.raw(f'<rect x="{lx + k*(cell+3)}" y="203" width="{cell}" height="{cell}" rx="3" fill="{col}"/>')
    c.text(lx + 5 * (cell + 3) + 4, 214, "more", "mono", 10, DIM)
    return c


def streaks(days):
    longest = cur = run = 0
    for _, n in days:
        run = run + 1 if n > 0 else 0
        longest = max(longest, run)
    counts = [n for _, n in days]
    if counts and counts[-1] == 0:  # today may not have activity yet
        counts = counts[:-1]
    for n in reversed(counts):
        if not n:
            break
        cur += 1
    return longest, cur


def activity():
    days, total = load_days()
    c = Card(1000, 250, "Monthly activity and streaks")
    c.text(32, 46, "Activity", "serif", 30, TEXT, "b0")
    c.text(32, 70, "contributions per month, last 12 months", "mono", 11, DIM, "b0")
    anim(c, "b0", FADE_UP, .6, .1)
    months = OrderedDict()
    for d, n in days:
        months[(d.year, d.month)] = months.get((d.year, d.month), 0) + n
    months = list(months.items())[-12:]
    peak = max([n for _, n in months] + [1])
    bx, by, bw, bh = 34, 214, 40, 112
    for i, ((y, m), n) in enumerate(months):
        x = bx + i * (bw + 14)
        h = max(3, bh * n / peak) if n else 3
        cls = f"m{i}"
        c.raw(f'<rect x="{x}" y="{by-bh}" width="{bw}" height="{bh}" rx="5" fill="{PANEL}"/>')
        c.raw(f'<rect class="{cls}" x="{x}" y="{by-h:.1f}" width="{bw}" height="{h:.1f}" rx="5" fill="{ACCENT if n else LINE}">'
              f"<title>{dt.date(y, m, 1):%B %Y}: {n}</title></rect>")
        anim(c, cls, "from{transform:scaleY(0)}to{transform:scaleY(1)}", .7, .3 + i * .06,
             extra=f"transform-box:fill-box;transform-origin:50% 100%")
        if n:
            c.text(x + bw / 2, by - h - 6, str(n), "mono", 10, TEXT, f"v{i}", anchor="middle")
            anim(c, f"v{i}", FADE, .4, .9 + i * .06)
        c.text(x + bw / 2, by + 18, dt.date(y, m, 1).strftime("%b"), "mono", 10, DIM, anchor="middle")

    longest, cur = streaks(days)
    active = sum(1 for _, n in days if n)
    busiest = max(days, key=lambda t: t[1]) if days else (None, 0)
    weekday = OrderedDict((k, 0) for k in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    for d, n in days:
        weekday[d.strftime("%a")] += n
    best_wd = max(weekday, key=weekday.get) if total else "—"
    stats = [
        (str(total), "total contributions"),
        (f"{longest} d", "longest streak"),
        (f"{cur} d", "current streak"),
        (str(active), "active days"),
        (best_wd, "busiest weekday"),
        (busiest[0].strftime("%d %b") if busiest[1] else "—", "busiest day"),
    ]
    sx = 702
    c.raw(f'<rect x="{sx-26}" y="34" width="1" height="196" fill="{LINE}"/>')
    for i, (v, lab) in enumerate(stats):
        col, row = i % 2, i // 2
        x, y = sx + col * 150, 70 + row * 60
        cls = f"s{i}"
        c.raw(f'<g class="{cls}">')
        c.text(x, y, v, "serif", 30, ACCENT if i == 0 else TEXT)
        c.text(x, y + 18, lab, "mono", 10, DIM)
        c.raw("</g>")
        anim(c, cls, FADE_UP, .5, .5 + i * .1)
    return c


# ------------------------------------------------------------------ stats, repos, badges
LANG_COLORS = ["#7dd3fc", "#a3be8c", "#ebcb8b", "#b48ead", "#d08770", "#6b778d"]


def load_stats():
    return json.loads((ROOT / "data" / "stats.json").read_text())


def wrap(s, width):
    """Wrap to at most two lines of `width` characters, with an ellipsis if cut."""
    lines = textwrap.wrap(s, width)
    if len(lines) > 2:
        lines = [lines[0], textwrap.shorten(" ".join(lines[1:]), width, placeholder=" …")]
    return lines


def repo_card(name, label, st):
    p = st["projects"].get(name, {"description": "", "language": "", "stars": 0, "forks": 0})
    c = Card(490, 150, f"{label}: {p['description']}")
    c.text(26, 46, label, "serif", 30, TEXT, "q0")
    anim(c, "q0", FADE_UP, .6, .1)
    for i, line in enumerate(wrap(p["description"], 62)):
        c.text(26, 74 + i * 19, line, "sans", 13.5, MUTED, "q1")
    anim(c, "q1", FADE_UP, .6, .3)
    c.raw(f'<circle class="q2" cx="31" cy="124" r="5" fill="{ACCENT}"/>')
    c.text(44, 128, p["language"] or "code", "mono", 12, TEXT, "q2")
    c.text(464, 128, f"{p['stars']} stars · {p['forks']} forks", "mono", 12, DIM, "q2", anchor="end")
    anim(c, "q2", FADE, .5, .55)
    return c


def stats_card(st):
    c = Card(490, 210, "GitHub stats")
    c.text(26, 46, "GitHub stats", "serif", 30, TEXT, "g")
    anim(c, "g", FADE_UP, .6, .1)
    cells = [("commits", "commits, last year"), ("prs", "pull requests"), ("issues", "issues"),
             ("repos", "public repos"), ("stars", "stars"), ("followers", "followers")]
    for i, (k, lab) in enumerate(cells):
        x, y = 26 + (i % 3) * 158, 98 + (i // 3) * 66
        c.raw(f'<g class="g{i}">')
        c.text(x, y, str(st[k]), "serif", 34, ACCENT if i == 0 else TEXT)
        c.text(x, y + 19, lab, "mono", 11, DIM)
        c.raw("</g>")
        anim(c, f"g{i}", FADE_UP, .5, .3 + i * .1)
    return c


def langs_card(st):
    c = Card(490, 210, "Top languages in public repos")
    c.text(26, 46, "Top languages", "serif", 30, TEXT, "l")
    c.text(464, 44, "public repos", "mono", 11, DIM, "l", anchor="end")
    anim(c, "l", FADE_UP, .6, .1)
    items = list(st["languages"].items())
    total = sum(n for _, n in items) or 1
    top = items[:5]
    if len(items) > 5:
        top.append(("Other", sum(n for _, n in items[5:])))
    c.raw('<clipPath id="bar"><rect x="26" y="68" width="438" height="10" rx="5"/></clipPath><g clip-path="url(#bar)">')
    c.raw(f'<rect x="26" y="68" width="438" height="10" fill="{PANEL}"/><g class="lb">')
    x = 26
    for (_, n), col in zip(top, LANG_COLORS):
        w = 438 * n / total
        c.raw(f'<rect x="{x:.2f}" y="68" width="{w:.2f}" height="10" fill="{col}"/>')
        x += w
    c.raw("</g></g>")
    anim(c, "lb", "from{transform:scaleX(0)}to{transform:scaleX(1)}", .9, .3, extra="transform-origin:26px 73px")
    for i, ((name, n), col) in enumerate(zip(top, LANG_COLORS)):
        x, y = 26 + (i % 2) * 226, 112 + (i // 2) * 32
        c.raw(f'<g class="l{i}"><circle cx="{x+5}" cy="{y-4}" r="5" fill="{col}"/>')
        c.text(x + 18, y, name, "sans", 14, TEXT)
        c.text(x + 212, y, f"{100*n/total:.1f}%", "mono", 12, MUTED, anchor="end")
        c.raw("</g>")
        anim(c, f"l{i}", FADE_UP, .5, .5 + i * .08)
    return c


def badge(label, value):
    """Small two-part badge. Geist Mono is 0.6 em wide, so widths are exact."""
    size, pad = 12, 12
    lw, vw = len(label) * size * .6 + 2 * pad, len(value) * size * .6 + 2 * pad
    c = Card(round(lw + vw), 28, f"{label}: {value}", rx=6)
    c.raw(f'<path d="M{lw:.1f} .5H6A5.5 5.5 0 0 0 .5 6V22A5.5 5.5 0 0 0 6 27.5H{lw:.1f}Z" fill="{ACCENT}"/>')
    c.text(pad, 18, label, "mono", size, BG)
    c.text(round(lw + pad, 1), 18, value, "mono", size, TEXT)
    return c


def main():
    CARDS.mkdir(exist_ok=True)
    out = {"hero": hero(), "heatmap": heatmap(), "activity": activity()}
    for k in TILES:
        out[f"tile-{k}"] = tile(k)
    st = load_stats()
    out["repo-flameprint"] = repo_card("flameprint", "FLAMEPRINT", st)
    out["repo-chronodb"] = repo_card("chronodb", "ChronoDB", st)
    out["stats"], out["languages"] = stats_card(st), langs_card(st)
    out["badge-followers"] = badge("Followers", str(st["followers"]))
    out["badge-code"] = badge("Code", "GitHub")
    out["badge-gmail"] = badge("Gmail", "mfarhannabid@gmail.com")
    for name, card in out.items():
        svg = card.render()
        (CARDS / f"{name}.svg").write_text(svg)
        print(f"cards/{name}.svg  {len(svg)/1024:.0f} KB")


if __name__ == "__main__":
    main()
