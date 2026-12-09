#!/usr/bin/env python3
"""
S4, Open source: a table of every public repo (board option 2, picked 2026-12-09).

Columns: project, description, stars, arrow. Links inside an <img> SVG never
fire on GitHub, so the section is cut into strips: one header image, one image
per project wrapped in <a href> (the whole row, arrow included, opens the repo),
and one footer image. This script also rewrites the README between the
<!-- os:start --> and <!-- os:end --> markers, so a repo that goes public gets
its own row on the next daily run with no hand edit.

Public data only, so it runs in CI without a token.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request

from theme import esc

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
ASSETS = os.path.join(ROOT, "assets")
USER = os.environ.get("GH_PROFILE_USER", "CameronMc12")
W, PADX = 846, 30
X0, X1 = PADX, W - PADX                 # card edges
C_NAME, C_DESC, C_STAR, C_ARROW = X0 + 20, X0 + 196, X1 - 92, X1 - 34
ROW_H, HEAD_H, FOOT_H = 52, 76, 30
SANS = "system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,monospace"
BORDER = "rgba(231,240,234,.08)"
CARD = "#090C0D"


def repos() -> list[dict]:
    req = urllib.request.Request(f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&sort=pushed",
                                 headers={"User-Agent": "cameronmc12-profile"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    with open(os.path.join(ROOT, "data", "opensource.json")) as f:
        cfg = json.load(f)
    out = []
    for r in data:
        if r.get("private") or r.get("fork") or r["name"] in cfg["hide"]:
            continue
        out.append({"name": r["name"], "url": r["html_url"], "stars": r["stargazers_count"],
                    "desc": cfg["descriptions"].get(r["name"]) or (r.get("description") or "")})
    # the profile repo last: it is the frame, not the work
    out.sort(key=lambda r: (r["name"] == USER, -r["stars"]))
    return out


def clip(s: str, n: int) -> str:
    return s if len(s) <= n else s[: n - 1].rstrip() + "\u2026"


def svg(h: int, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" '
            f'aria-label="{esc(title)}"><title>{esc(title)}</title><rect width="{W}" height="{h}" fill="#07090A"/>{body}</svg>\n')


def head(count: int) -> str:
    y = 34                     # card top
    r = 16
    card = (f'<path d="M{X0} {HEAD_H} V{y+r} Q{X0} {y} {X0+r} {y} H{X1-r} Q{X1} {y} {X1} {y+r} V{HEAD_H} Z" fill="{CARD}"/>'
            f'<path d="M{X0} {HEAD_H} V{y+r} Q{X0} {y} {X0+r} {y} H{X1-r} Q{X1} {y} {X1} {y+r} V{HEAD_H}" fill="none" stroke="{BORDER}"/>')
    lab = (f'<text x="{X0}" y="18" fill="#12B24A" font-family="{MONO}" font-size="9" letter-spacing="2.2">OPEN SOURCE</text>'
           f'<text x="{X1}" y="18" text-anchor="end" fill="#7E9188" font-family="{SANS}" font-size="11">'
           f'{count} public {"project" if count == 1 else "projects"}, free to fork</text>')
    cols = "".join(f'<text x="{x}" y="{y+28}" {a} fill="#495D54" font-family="{MONO}" font-size="8.5" letter-spacing="1.8">{t}</text>'
                   for x, t, a in [(C_NAME, "PROJECT", ""), (C_DESC, "DESCRIPTION", ""), (C_STAR + 26, "STARS", 'text-anchor="end"')])
    return svg(HEAD_H, card + lab + cols + f'<line x1="{X0}" y1="{HEAD_H-.5}" x2="{X1}" y2="{HEAD_H-.5}" stroke="{BORDER}"/>', "Open source projects")


def row(r: dict) -> str:
    m = ROW_H / 2
    body = (f'<rect x="{X0}" y="0" width="{X1-X0}" height="{ROW_H}" fill="{CARD}"/>'
            f'<line x1="{X0+.5}" y1="0" x2="{X0+.5}" y2="{ROW_H}" stroke="{BORDER}"/><line x1="{X1-.5}" y1="0" x2="{X1-.5}" y2="{ROW_H}" stroke="{BORDER}"/>'
            f'<line x1="{X0}" y1="{ROW_H-.5}" x2="{X1}" y2="{ROW_H-.5}" stroke="rgba(231,240,234,.05)"/>'
            f'<text x="{C_NAME}" y="{m+5}" fill="#E7F0EA" font-family="{SANS}" font-size="13.5" font-weight="600" letter-spacing="-.2">{esc(clip(r["name"], 24))}</text>'
            f'<text x="{C_DESC}" y="{m+4}" fill="#9AAAA2" font-family="{SANS}" font-size="11.5">{esc(clip(r["desc"], 78))}</text>'
            f'<text x="{C_STAR+26}" y="{m+4}" text-anchor="end" fill="#C9D6CF" font-family="{SANS}" font-size="11.5">'
            f'<tspan fill="#00FF41">\u2605</tspan> {r["stars"]:,}</text>'
            f'<circle cx="{C_ARROW}" cy="{m}" r="13" fill="#0F1A13" stroke="rgba(0,255,65,.3)"/>'
            f'<path d="M{C_ARROW-4} {m+4} L{C_ARROW+4} {m-4} M{C_ARROW-2.5} {m-4} H{C_ARROW+4} V{m+2.5}" stroke="#00FF41" stroke-width="1.4" fill="none" stroke-linecap="round"/>')
    return svg(ROW_H, body, f'{r["name"]}: {r["desc"]}')


def foot() -> str:
    r, yb = 16, 16
    d = f'M{X0} 0 V{yb-r} Q{X0} {yb} {X0+r} {yb} H{X1-r} Q{X1} {yb} {X1} {yb-r} V0'
    return svg(FOOT_H, f'<path d="{d} Z" fill="{CARD}"/><path d="{d}" fill="none" stroke="{BORDER}"/>', "")


def main() -> None:
    rs = repos()
    for f in os.listdir(ASSETS):
        if f.startswith("os-row-"):
            os.remove(os.path.join(ASSETS, f))
    with open(os.path.join(ASSETS, "os-head.svg"), "w") as f:
        f.write(head(len(rs)))
    with open(os.path.join(ASSETS, "os-foot.svg"), "w") as f:
        f.write(foot())
    lines = ['<img src="./assets/os-head.svg" width="846" align="top" alt="Open source projects"><br>']
    for r in rs:
        slug = re.sub(r"[^a-z0-9-]", "-", r["name"].lower())
        with open(os.path.join(ASSETS, f"os-row-{slug}.svg"), "w") as f:
            f.write(row(r))
        lines.append(f'<a href="{r["url"]}"><img src="./assets/os-row-{slug}.svg" width="846" align="top" '
                     f'alt="{esc(r["name"])}: {esc(r["desc"])}"></a><br>')
    lines.append('<img src="./assets/os-foot.svg" width="846" align="top" alt="">')
    readme = os.path.join(ROOT, "README.md")
    with open(readme) as f:
        text = f.read()
    # markers stay inline: a line that STARTS with <!-- would open a new HTML
    # block on GitHub and break the flush stack with a paragraph gap
    block = "<!-- os:start -->" + "\n".join(lines) + "<!-- os:end -->"
    text = re.sub(r"<!-- os:start -->.*?<!-- os:end -->", lambda _: block, text, flags=re.S)
    with open(readme, "w") as f:
        f.write(text)
    print(f"open source: {len(rs)} rows")


if __name__ == "__main__":
    main()
