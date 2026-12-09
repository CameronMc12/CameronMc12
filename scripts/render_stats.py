#!/usr/bin/env python3
"""
S3, the stats band (option B3 on the board, picked 2026-12-09).

Contributions with the calendar across the top, then repositories, code time and
shipping, then languages and shipping velocity. Same card grammar as the About
band: HTML in a <foreignObject>, serif embedded, no script (an <img> SVG runs
none), every chart drawn as SVG here.

Inputs, all in data/:
- contributions.json  daily, refreshed by CI (calendar, streaks, active days)
- stats.json          local, scripts/fetch_stats.py (repos, history, code hours)
- stack.json          local, scripts/fetch_stack.py (languages)
In CI the public repo count is re-read from the public API, so "(N public)"
updates itself when a repo goes public.
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "assets", "04-stats.svg")
W, H = 846, 604

RAMP = ["#141A1D", "#0A3D1B", "#0B7A2C", "#12B24A", "#00FF41", "#D8FFE4"]
LEVELS = (0, 5, 15, 35, 70)   # same cuts as the original calendar
LANG_C = ["#00FF41", "#12B24A", "#0B7A2C", "#7FE39C", "#D8FFE4", "#26333A"]
MONO = "ui-monospace,SFMono-Regular,Menlo,monospace"


def load(name: str) -> dict:
    with open(os.path.join(ROOT, "data", name)) as f:
        return json.load(f)


def level(n: int) -> int:
    if n == 0:
        return 0
    for i, cut in enumerate(LEVELS[1:], start=1):
        if n <= cut:
            return i
    return 5


def public_repos(fallback: int) -> int:
    if not os.environ.get("CI"):
        return fallback
    try:
        import requests
        r = requests.get("https://api.github.com/users/CameronMc12", timeout=20)
        return int(r.json()["public_repos"])
    except Exception:
        return fallback


def fmt(n: int) -> str:
    return f"{n:,}"


def mon(d: dt.date) -> str:
    return d.strftime("%b")


def heatmap(days: list[dict]) -> str:
    first = dt.date.fromisoformat(days[0]["date"])
    off = (first.weekday() + 1) % 7          # Sunday first, like GitHub
    cell, gap = 7.6, 2.2
    step = cell + gap
    cols = math.ceil((len(days) + off) / 7)
    w, h = cols * step - gap, 7 * step - gap
    rects, labels, last = [], [], None
    for i, d in enumerate(days):
        k = i + off
        c, r = divmod(k, 7)
        lv = level(d["count"])
        glow = ' filter="url(#gw)"' if lv == 5 else ""
        rects.append(f'<rect x="{c*step:.1f}" y="{r*step:.1f}" width="{cell}" height="{cell}" rx="1.7" fill="{RAMP[lv]}"{glow}/>')
        date = dt.date.fromisoformat(d["date"])
        if date.month != last and date.day <= 7 and 1 < c < cols - 2:
            labels.append(f'<text x="{c*step:.1f}" y="-7" fill="#495D54" font-size="9" font-family="{MONO}">{mon(date).upper()}</text>')
        last = date.month
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -18 {w:.1f} {h+18:.1f}" width="100%" style="display:block;overflow:visible">'
            '<defs><filter id="gw" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="1.4" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
            + "".join(labels) + "".join(rects) + "</svg>")


def ring(total: int, pub: int) -> str:
    r, parts = 38, []
    for i in range(total):
        a0 = i / total * 2 * math.pi - math.pi / 2 + .025
        a1 = (i + 1) / total * 2 * math.pi - math.pi / 2 - .025
        x0, y0 = 50 + r * math.cos(a0), 50 + r * math.sin(a0)
        x1, y1 = 50 + r * math.cos(a1), 50 + r * math.sin(a1)
        on = i < pub
        parts.append(f'<path d="M{x0:.2f} {y0:.2f}A{r} {r} 0 0 1 {x1:.2f} {y1:.2f}" stroke="{"#00FF41" if on else "#1E2A26"}" '
                     f'stroke-width="7" fill="none"{" filter=\"url(#rg)\"" if on else ""}/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="96" height="96">'
            '<defs><filter id="rg"><feGaussianBlur stdDeviation="1.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
            + "".join(parts) +
            f'<text x="50" y="49" text-anchor="middle" fill="#E7F0EA" font-size="20" font-weight="600" font-family="system-ui,sans-serif" letter-spacing="-1">{total}</text>'
            '<text x="50" y="62" text-anchor="middle" fill="#7E9188" font-size="7.5" font-family="system-ui,sans-serif">repos</text></svg>')


def code_bars(weeks: list[dict]) -> str:
    bw, bg, bh = 14, 5, 132
    mx = max([w["hours"] for w in weeks] + [1])
    out, prev = [], None
    width = len(weeks) * (bw + bg) - bg
    for i, w in enumerate(weeks):
        h = max(2, round(w["hours"] / mx * bh))
        last = i == len(weeks) - 1
        out.append(f'<rect x="{i*(bw+bg)}" y="{bh-h}" width="{bw}" height="{h}" rx="3" fill="{"#00FF41" if last else "#12B24A"}" fill-opacity="{1 if last else .7}"/>')
        m = mon(dt.date.fromisoformat(w["start"]))
        if m != prev:
            out.append(f'<text x="{i*(bw+bg)}" y="{bh+13}" fill="#495D54" font-size="9" font-family="{MONO}">{m.upper()}</text>')
        prev = m
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {bh+16}" width="100%" style="display:block">'
            + "".join(out) + f'<line x1="0" y1="{bh+.5}" x2="{width}" y2="{bh+.5}" stroke="rgba(231,240,234,.1)"/></svg>')


def velocity(monthly: list[tuple[str, int]]) -> str:
    vw, vh = 560, 96
    cum, acc = [], 0
    for _, n in monthly:
        acc += n
        cum.append(acc)
    mx = max(cum + [1])
    n = len(cum)
    pts = [((i / max(n - 1, 1)) * vw, vh - 3 - (v / mx) * (vh - 14)) for i, v in enumerate(cum)]
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cx = (x0 + x1) / 2
        d += f" C{cx:.1f} {y0:.1f} {cx:.1f} {y1:.1f} {x1:.1f} {y1:.1f}"
    ticks = [f'<text x="0" y="{vh+14}" fill="#495D54" font-size="9" font-family="{MONO}">{dt.date.fromisoformat(monthly[0][0]+"-01").strftime("%b %Y").upper()}</text>']
    for i, (m, _) in enumerate(monthly):
        if m.endswith("-01") and i > 1:
            ticks.append(f'<text x="{pts[i][0]:.1f}" y="{vh+14}" fill="#495D54" font-size="9" font-family="{MONO}">{m[:4]}</text>')
    ticks.append(f'<text x="{vw}" y="{vh+14}" text-anchor="end" fill="#495D54" font-size="9" font-family="{MONO}">NOW</text>')
    ex, ey = pts[-1]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vh+18}" width="100%" style="display:block;overflow:visible">'
            '<defs><linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#00FF41" stop-opacity=".22"/>'
            '<stop offset="1" stop-color="#00FF41" stop-opacity="0"/></linearGradient></defs>'
            f'<line x1="0" y1="{vh}" x2="{vw}" y2="{vh}" stroke="rgba(231,240,234,.08)"/>' + "".join(ticks) +
            f'<path d="{d} L{vw} {vh} L0 {vh}Z" fill="url(#ar)"/>'
            f'<path d="{d}" fill="none" stroke="#00FF41" stroke-width="1.6" stroke-linecap="round"/>'
            f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="3" fill="#D8FFE4"/>'
            f'<text x="{ex-8:.1f}" y="{ey+3:.1f}" text-anchor="end" fill="#E7F0EA" font-size="11" font-weight="600" font-family="system-ui,sans-serif">{fmt(cum[-1])}</text></svg>')


def main() -> None:
    con, st, stack = load("contributions.json"), load("stats.json"), load("stack.json")
    days = con["days"]
    daily = dict(st["history"])
    for d in days:
        daily[d["date"]] = d["count"]
    lifetime = sum(daily.values())
    today = dt.date.fromisoformat(days[-1]["date"])
    this_year = sum(v for k, v in daily.items() if k.startswith(str(today.year)))

    months: dict[str, int] = {}
    start = dt.date.fromisoformat(st["since"]).replace(day=1)
    m = start
    while m <= today:
        months[m.strftime("%Y-%m")] = 0
        m = (m + dt.timedelta(days=32)).replace(day=1)
    for k, v in daily.items():
        if k[:7] in months:
            months[k[:7]] += v
    cur = today.strftime("%Y-%m")
    full = [(k, v) for k, v in months.items() if k != cur]
    run = 0
    for k, v in reversed(list(months.items())):
        if v > 0:
            run += 1
        elif k != cur:
            break
    per_month = round(full[-1][1], -2) if full else 0

    pub = public_repos(st["repos_public"])
    total = max(st["repos_total"], pub)
    langs = stack["languages"][:5]
    other = round(100 - sum(l["pct"] for l in langs), 1)
    langs = [(l["name"], l["pct"]) for l in langs] + ([("Other", other)] if other > 0 else [])
    lng = con["longest_streak"]

    kv = [("Current streak", f'{con["current_streak"]["length"]} days'),
          ("Active days", f'{con["active_days"]} of 365'),
          ("Months in a row", str(run)),
          ("Repos shipped to", f'{st["repos_contributed_year"]} this year'),
          ("Last 30 days", fmt(con["last_30_total"]))]

    with open(os.path.join(HERE, "stats", "body.css")) as f:
        css = f.read()
    def b64(name):
        with open(os.path.join(HERE, "about", name), "rb") as f:
            return base64.b64encode(f.read()).decode()
    css = ("@font-face{font-family:ISI;font-style:italic;src:url(data:font/woff2;base64,"
           + b64("instrument-serif-italic.latin.woff2") + ") format('woff2')}" + css)

    key = "".join(f'<i style="background:{c}"></i>' for c in RAMP)
    bar = "".join(f'<span style="width:{p}%;background:{LANG_C[i]}"></span>' for i, (_, p) in enumerate(langs))
    legend = "".join(f'<div><span><i style="background:{LANG_C[i]}"></i>{n}</span><span class="mut">{p:g}%</span></div>' for i, (n, p) in enumerate(langs))
    since = dt.date.fromisoformat(st["since"]).strftime("%B %Y")

    body = f"""<div class="z">
<div class="card p life"><div class="l"><span class="lbl">Lifetime contributions</span><span class="n num">{fmt(lifetime)}</span><span class="sub">since {since}</span><span class="serif yr">{fmt(this_year)} this year</span></div>
<div class="hmw">{heatmap(days)}<div class="key">Less {key} More</div></div></div>
<div class="g3">
<div class="card p col"><span class="lbl">Repositories</span><div class="rp">{ring(total, pub)}<div class="s"><div><i class="dg on"></i><b>{pub}</b> public</div><div><i class="dg"></i><b>{total-pub}</b> private</div></div></div><div class="lnk bot"><span>Open source projects</span><span class="ar">&#8595;</span></div></div>
<div class="card p col"><span class="lbl">Code time</span><span class="n num">{fmt(st["code_hours"]["last_12_months"])}<span class="unit"> h</span></span><span class="sub">Last 12 months</span><div class="bot" style="padding-top:14px">{code_bars(st["code_hours"]["weekly"])}</div></div>
<div class="card p col"><span class="lbl">Shipping</span><span class="n num">{lng["length"]}<span class="unit"> days</span></span><span class="sub">best streak</span><div class="kv">{"".join(f"<div><span>{a}</span><span>{b}</span></div>" for a, b in kv)}</div></div>
</div>
<div class="g2"><div class="card p"><span class="lbl">Languages</span><div class="lbar">{bar}</div><div class="legend">{legend}</div></div>
<div class="card p"><div class="vh"><span class="lbl">Shipping velocity</span><span class="sub"><span class="serif">{fmt(int(per_month))} a month</span> now</span></div><div style="margin-top:18px">{velocity(full)}</div></div></div>
</div>"""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="{fmt(lifetime)} contributions since {since}. {total} repositories, {pub} public.">'
           "<title>Stats</title>"
           f'<foreignObject x="0" y="0" width="{W}" height="{H}"><div xmlns="http://www.w3.org/1999/xhtml">'
           f"<style>{css}</style>{body}</div></foreignObject></svg>\n")
    with open(OUT, "w") as f:
        f.write(svg)
    print(f"wrote {OUT} ({len(svg)//1024} KB): {fmt(lifetime)} lifetime, {total} repos ({pub} public)")


if __name__ == "__main__":
    main()
