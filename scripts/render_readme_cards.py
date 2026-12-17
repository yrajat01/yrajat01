"""Draw the Studio Ink README cards as self-contained SVGs in cards/.

  hero.svg      README card: heading, intro, core stack, current focus
  activity.svg  three impact tiles (contributions, stars, merged PRs)
  pinned.svg    "Pinned repositories" section header
  project1-3    pinned repository cards
  heatmap.svg   contribution graph card

Fonts are embedded as base64 data URIs and motion is limited to a short,
staggered entrance. Set STATIC=1 to switch every animation off.
"""
import base64
import calendar
import datetime as dt
import json
import math
import os
from html import escape
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config" / "profile.json").read_text())
CARDS = ROOT / "cards"
STATIC = os.environ.get("STATIC") == "1"
W = 830

# ---------------------------------------------------------------- tokens --
CSS = """
:root{--bg:#FBF8FF;--lowest:#FFFFFF;--low:#F4F2FD;--cont:#EEEDF7;--ink:#1A1B22;--var:#594143;
--outline:#8C7072;--ghost:#E0BEC1;--primary:#780026;--tint:#FDDADC;--success:#1B6A52;
--c0:#EEEDF7;--c1:#BBFFE2;--c2:#70B99D;--c3:#1B6A52;--c4:#004231}
@media (prefers-color-scheme:dark){:root{--bg:#12131A;--lowest:#0D0E15;--low:#1A1B22;--cont:#1E1F26;
--ink:#E3E1EC;--var:#E0BEC1;--outline:#A8898C;--ghost:#594143;--primary:#FFB2BA;--tint:#4A2A30;
--success:#8BD5B8;--c0:#1E1F26;--c1:#004B38;--c2:#1B6A52;--c3:#70B99D;--c4:#BBFFE2}}
.display{font-family:'Syne',Georgia,sans-serif;font-weight:700}
.ui{font-family:'Commissioner',system-ui,-apple-system,'Segoe UI',sans-serif;font-weight:400}
.ui6{font-family:'Commissioner',system-ui,-apple-system,'Segoe UI',sans-serif;font-weight:600}
.mono{font-family:'Red Hat Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-weight:400}
.mono5{font-family:'Red Hat Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-weight:500}
.ink{fill:var(--ink)}.var{fill:var(--var)}.outline{fill:var(--outline)}.primary{fill:var(--primary)}.success{fill:var(--success)}
.ico{fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
@keyframes enter{from{opacity:0;transform:translateY(8px)}}
.enter{animation:enter .22s cubic-bezier(.2,0,0,1) backwards;animation-delay:var(--d,0s)}
.cell{animation:enter .22s cubic-bezier(.2,0,0,1) backwards;animation-delay:var(--d,0s)}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""
if STATIC:
    CSS += "*{animation:none!important}"

FONTS = {
    "syne": ("Syne", 700, "syne-700.woff"),
    "comm4": ("Commissioner", 400, "comm-400.woff"),
    "comm6": ("Commissioner", 600, "comm-600.woff"),
    "mono4": ("Red Hat Mono", 400, "mono-400.woff"),
    "mono5": ("Red Hat Mono", 500, "mono-500.woff"),
}
_metrics = {}


def metric(key):
    if key not in _metrics:
        t = TTFont(ROOT / "fonts" / FONTS[key][2])
        _metrics[key] = (t.getBestCmap(), t["hmtx"], t["head"].unitsPerEm)
    return _metrics[key]


def tw(key, size, text, spacing=0.0):
    """Width of text in px (no kerning, 2% safety margin)."""
    cmap, hmtx, upm = metric(key)
    w = sum(hmtx[cmap.get(ord(c), cmap[ord("?")])][0] for c in text) * size / upm
    return (w + spacing * len(text)) * 1.02


def wrap(key, size, text, width):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if tw(key, size, trial) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def font_css(keys):
    out = []
    for k in keys:
        fam, wt, fn = FONTS[k]
        b64 = base64.b64encode((ROOT / "fonts" / fn).read_bytes()).decode()
        out.append(f"@font-face{{font-family:'{fam}';font-weight:{wt};src:url(data:font/woff;base64,{b64}) format('woff')}}")
    return "".join(out)


def svg(w, h, body, fonts, label, frame=True):
    shell = (
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="16" fill="var(--lowest)" '
        f'stroke="var(--ghost)" stroke-opacity=".7"/>' if frame else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
        f"<style>{font_css(fonts)}{CSS}</style>{shell}{body}</svg>"
    )


# ----------------------------------------------------------------- icons --
ICONS = {
    "doc": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M9.5 12.5h5M9.5 16.5h5"/>',
    "bolt": '<path d="M13 3 5 13.5h6L10 21l8-10.5h-6z"/>',
    "terminal": '<path d="m5 8 4 4-4 4M12 17h7"/>',
    "star": '<path d="m12 3.6 2.6 5.4 5.9.8-4.3 4.2 1 5.9L12 17l-5.2 2.9 1-5.9L3.5 9.8l5.9-.8z"/>',
    "book": '<path d="M6 4h11.5a.5.5 0 0 1 .5.5V19H7.5A1.5 1.5 0 0 1 6 17.5z"/><path d="M6 17.5A1.5 1.5 0 0 1 7.5 16H18"/>',
    "fork": '<circle cx="6.5" cy="5.5" r="2"/><circle cx="17.5" cy="5.5" r="2"/><circle cx="12" cy="19" r="2"/><path d="M6.5 7.5v1.5a3 3 0 0 0 3 3h5a3 3 0 0 0 3-3V7.5M12 12v5"/>',
    "merge": '<circle cx="6.5" cy="5.5" r="2"/><circle cx="6.5" cy="18.5" r="2"/><circle cx="17.5" cy="14" r="2"/><path d="M6.5 7.5v9M6.5 8.5c0 3 4 5.5 9 5.5"/>',
    "out": '<path d="M7 17 17 7M8.5 7H17v8.5"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
}


def icon(name, x, y, size, color="var(--outline)"):
    s = size / 24
    return f'<g class="ico" transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" style="color:{color}">{ICONS[name]}</g>'


def pill(text, x, y, key="mono4", fs=12, pad=10, h=24, fill="var(--low)", color="ink"):
    w = tw(key, fs, text) + pad * 2
    cls = "mono" if key == "mono4" else "mono5"
    return (
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="{fill}" stroke="var(--ghost)" stroke-opacity=".6"/>'
        f'<text class="{cls} {color}" x="{x + pad:.1f}" y="{y + h / 2 + fs * 0.35:.1f}" font-size="{fs}">{escape(text)}</text>',
        w,
    )


# ------------------------------------------------------------------ data --
def load_data():
    path = ROOT / "data" / "contributions.json"
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text())
        except Exception:
            data = {}
    days = [(dt.date.fromisoformat(d["date"]), int(d["count"])) for d in data.get("days", [])]
    if not days:
        end = dt.date.today()
        days = [(end - dt.timedelta(days=i), 0) for i in range(370, -1, -1)]
    days.sort()
    return days, data.get("stats", {}), data.get("repos", {})


def longest_streak(days):
    best = run = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        best = max(best, run)
    return best


# ------------------------------------------------------------------ hero --
def hero():
    pad, cw = 32, W - 64
    parts = []

    def block(inner, delay):
        return f'<g class="enter" style="--d:{delay:.2f}s">{inner}</g>'

    user = CFG["username"]
    parts.append(
        f'<path d="M.5 52V16A15.5 15.5 0 0 1 16 .5H{W - 16}A15.5 15.5 0 0 1 {W - .5} 16V52z" fill="var(--low)" stroke="var(--ghost)" stroke-opacity=".7"/>'
        f'<path d="M.5 52.5H{W - .5}" stroke="var(--ghost)" stroke-opacity=".7"/>'
        + icon("doc", 22, 15, 22, color="var(--primary)")
        + f'<text class="mono var" x="54" y="31" font-size="13">{escape(user)} / </text>'
        + f'<text class="mono5 ink" x="{54 + tw("mono4", 13, user + " / "):.1f}" y="31" font-size="13">README.md</text>'
    )

    y = 52 + 28
    hl = wrap("syne", 28, CFG["heading"], cw)
    parts.append(block("".join(
        f'<text class="display ink" x="{pad}" y="{y + 28 + i * 34}" font-size="28" letter-spacing="-0.25">{escape(l)}</text>'
        for i, l in enumerate(hl)), 0.0))
    y += 28 + (len(hl) - 1) * 34 + 16
    pl = wrap("comm4", 15, CFG["intro"], cw - 20)
    parts.append(block("".join(
        f'<text class="ui var" x="{pad}" y="{y + 16 + i * 24}" font-size="15">{escape(l)}</text>'
        for i, l in enumerate(pl)), 0.08))
    y += 16 + (len(pl) - 1) * 24 + 8

    y += 28
    parts.append(block(f'<text class="ui6 outline" x="{pad}" y="{y + 12}" font-size="12" letter-spacing="0.2">Core stack</text>', 0.16))
    y += 30
    colw = (cw - 2 * 24) / 3
    stack_h, stack_svg = 0, ""
    for ci, (label, items) in enumerate(CFG["stack"]):
        x0 = pad + ci * (colw + 24)
        yy = y
        col = f'<text class="ui6 ink" x="{x0:.1f}" y="{yy + 12}" font-size="13">{escape(label)}</text>'
        yy += 26
        cx = x0
        for it in items:
            p, w = pill(it, cx, yy)
            if cx + w > x0 + colw and cx > x0:
                cx, yy = x0, yy + 30
                p, w = pill(it, cx, yy)
            col += p
            cx += w + 6
        stack_svg += col
        stack_h = max(stack_h, yy + 24 - y)
    parts.append(block(stack_svg, 0.24))
    y += stack_h + 28

    parts.append(f'<path d="M{pad} {y}H{W - pad}" stroke="var(--ghost)" stroke-opacity=".7"/>')
    y += 28
    fw = (cw - 32) / 2
    focus_svg, fh = "", 0
    for i, f in enumerate(CFG["focus"][:2]):
        x0 = pad + i * (fw + 32)
        lines = wrap("comm4", 13, f["text"], fw - 56)
        focus_svg += (
            f'<rect x="{x0:.1f}" y="{y}" width="40" height="40" rx="12" fill="var(--tint)"/>'
            + icon(f["icon"], x0 + 10, y + 10, 20, color="var(--primary)")
            + f'<text class="ui6 ink" x="{x0 + 56:.1f}" y="{y + 15}" font-size="14">{escape(f["title"])}</text>'
            + "".join(f'<text class="ui var" x="{x0 + 56:.1f}" y="{y + 37 + j * 20}" font-size="13">{escape(l)}</text>' for j, l in enumerate(lines))
        )
        fh = max(fh, 37 + (len(lines) - 1) * 20 + 6)
    parts.append(block(focus_svg, 0.32))
    y += fh + 30
    return svg(W, y, "".join(parts), ["syne", "comm4", "comm6", "mono4", "mono5"], f"README: {CFG['heading']}")


# ---------------------------------------------------------------- impact --
def impact(days, stats):
    total = sum(c for _, c in days)
    active = sum(1 for _, c in days if c > 0)
    num = lambda v: "-" if v is None else f"{v:,}"
    tiles = [
        ("Contributions, last year", f"{total:,}", f"{active} active days", "out"),
        ("Stars earned", num(stats.get("stars")), f"{num(stats.get('repos'))} public repositories", "star"),
        ("Pull requests merged", num(stats.get("prs")), "across GitHub", "merge"),
    ]
    gap, h = 16, 112
    tile_w = (W - 2 * gap) / 3
    body = ""
    for i, (label, value, sub, ic) in enumerate(tiles):
        x = i * (tile_w + gap)
        body += (
            f'<g class="enter" style="--d:{i * 0.06:.2f}s">'
            f'<rect x="{x + .5:.1f}" y=".5" width="{tile_w - 1:.1f}" height="{h - 1}" rx="16" fill="var(--lowest)" stroke="var(--ghost)" stroke-opacity=".7"/>'
            f'<text class="ui6 var" x="{x + 20:.1f}" y="34" font-size="12" letter-spacing="0.2">{escape(label)}</text>'
            + icon(ic, x + tile_w - 38, 17, 18)
            + f'<text class="display ink" x="{x + 20:.1f}" y="76" font-size="28" letter-spacing="-0.25">{escape(value)}</text>'
            + f'<text class="mono success" x="{x + 20:.1f}" y="97" font-size="12">{escape(sub)}</text></g>'
        )
    return svg(W, h, body, ["syne", "comm6", "mono4"], "Impact: contributions, stars and merged pull requests", frame=False)


# ---------------------------------------------------------------- pinned --
def pinned_header(stats):
    n = stats.get("repos")
    label = f"View all {n} repositories" if n else "View all repositories"
    lw = tw("comm6", 14, label)
    body = (
        '<text class="display ink" x="2" y="30" font-size="22" letter-spacing="-0.15">Pinned repositories</text>'
        f'<text class="ui6 primary" x="{W - 26 - lw:.1f}" y="29" font-size="14">{escape(label)}</text>'
        + icon("arrow", W - 20, 14, 16, color="var(--primary)")
    )
    return svg(W, 44, body, ["syne", "comm6"], "Pinned repositories", frame=False)


def project(p, idx, repos):
    w, h = 270, 196
    live = repos.get(p["repo"].lower(), {})
    lang = live.get("language") or p["language"]
    color = live.get("color") or p["color"]
    stars, forks = live.get("stars", 0), live.get("forks", 0)
    lines = wrap("comm4", 13, p["text"], w - 40)[:3]
    pub_w = tw("mono4", 11, "Public") + 18
    pp, _ = pill("Public", w - 20 - pub_w, 21, fs=11, h=22, pad=9, color="var")
    fy = h - 24
    body = (
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="16" fill="var(--lowest)" stroke="var(--ghost)" stroke-opacity=".7"/>'
        f'<g class="enter" style="--d:{idx * 0.06:.2f}s">'
        + icon("book", 20, 21, 18)
        + f'<text class="mono5 primary" x="46" y="35" font-size="13">{escape(p["repo"])}</text>'
        + pp
        + "".join(f'<text class="ui var" x="20" y="{74 + i * 20}" font-size="13">{escape(l)}</text>' for i, l in enumerate(lines))
        + f'<path d="M20 {h - 48}H{w - 20}" stroke="var(--ghost)" stroke-opacity=".6"/>'
        + f'<circle cx="26" cy="{fy - 4}" r="5" fill="{escape(color)}"/>'
        + f'<text class="mono ink" x="38" y="{fy}" font-size="11.5">{escape(lang)}</text>'
    )
    x = 38 + tw("mono4", 11.5, lang) + 14
    body += icon("star", x, fy - 13, 14) + f'<text class="mono ink" x="{x + 18:.1f}" y="{fy}" font-size="11.5">{stars}</text>'
    x += 18 + tw("mono4", 11.5, str(stars)) + 12
    body += icon("fork", x, fy - 13, 14) + f'<text class="mono ink" x="{x + 18:.1f}" y="{fy}" font-size="11.5">{forks}</text></g>'
    return svg(w, h, body, ["comm4", "mono4", "mono5"], f"{p['repo']}: {p['text']}", frame=False)


# --------------------------------------------------------------- heatmap --
def heatmap(days):
    step, cell, left, top = 14.0, 11.0, 58, 92
    H = int(top + 7 * step + 62)
    total = sum(c for _, c in days)
    offset = (days[0][0].weekday() + 1) % 7
    mx = max(c for _, c in days)

    def level(c):
        return 0 if c == 0 or mx == 0 else min(4, math.ceil(4 * c / mx))

    cells, month_col = [], {}
    for i, (d, c) in enumerate(days):
        col, row = divmod(i + offset, 7)
        month_col.setdefault((d.year, d.month), col)
        cells.append(
            f'<rect class="cell" x="{left + col * step:.2f}" y="{top + row * step:.2f}" width="{cell}" height="{cell}" rx="3" '
            f'fill="var(--c{level(c)})" style="--d:{0.2 + col * 0.01:.2f}s"><title>{d.isoformat()}: {c}</title></rect>'
        )
    ordered = sorted(month_col.items(), key=lambda kv: kv[1])
    if len(ordered) > 1 and ordered[1][1] - ordered[0][1] < 3:
        ordered = ordered[1:]
    marks = "".join(
        f'<text class="ui var" x="{left + col * step:.1f}" y="{top - 10}" font-size="11">{calendar.month_abbr[m]}</text>'
        for (_, m), col in ordered if col <= 51
    )
    rows = "".join(
        f'<text class="ui var" x="24" y="{top + r * step + 9.5:.1f}" font-size="11">{n}</text>'
        for r, n in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )
    title = f"{total:,} contributions in the last year"
    streak = f"{longest_streak(days)}-day longest streak"
    sp, _ = pill(streak, W - 32 - (tw("mono4", 12, streak) + 24), 26, fs=12, h=26, pad=12, color="success")
    head = f'<text class="display ink" x="32" y="45" font-size="22" letter-spacing="-0.15">{escape(title)}</text>' + sp
    lx = W - 32 - (5 * 16 + 70)
    legend = f'<text class="ui var" x="{lx}" y="{H - 24}" font-size="12">Less</text>'
    for i in range(5):
        legend += f'<rect x="{lx + 34 + i * 16}" y="{H - 34}" width="12" height="12" rx="3" fill="var(--c{i})"/>'
    legend += f'<text class="ui var" x="{lx + 34 + 5 * 16 + 4}" y="{H - 24}" font-size="12">More</text>'
    foot = f'<text class="ui var" x="32" y="{H - 24}" font-size="12">Updated daily from GitHub.</text>'
    return svg(W, H, head + marks + rows + "".join(cells) + foot + legend, ["syne", "comm4", "mono4"], title)


# ------------------------------------------------------------------ main --
def main():
    CARDS.mkdir(exist_ok=True)
    days, stats, repos = load_data()
    out = {
        "activity.svg": impact(days, stats),
        "hero.svg": hero(),
        "pinned.svg": pinned_header(stats),
        "heatmap.svg": heatmap(days),
    }
    for i, p in enumerate(CFG["projects"][:3]):
        out[f"project{i + 1}.svg"] = project(p, i, repos)
    for name, content in out.items():
        (CARDS / name).write_text(content, encoding="utf-8")
        print(f"wrote cards/{name} ({len(content) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
