#!/usr/bin/env python3
"""
S2, the About band: a three panel triptych picked on the board on 2026-12-09.

Left: "Currently building" with a live node network. Centre: the statement, two
rows of tool logos looping in opposite directions, base, focus, an open line and
a quiet button. Right: a turning globe and what he is into.

The layout is HTML inside a <foreignObject>, so it flows like the board preview.
GitHub runs CSS keyframes and SMIL inside an <img> SVG but loads nothing
external, so the serif (Instrument Serif, OFL, subset to the glyphs used) is
embedded as data: URIs. Logos are simple-icons (CC0) paths in a sprite.

Markup and CSS live in scripts/about/body.xhtml; edit copy there.
"""
from __future__ import annotations

import base64
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SRC = os.path.join(HERE, "about")
OUT = os.path.join(ROOT, "assets", "02-about.svg")

W, H = 846, 496


def font(name: str) -> str:
    with open(os.path.join(SRC, name), "rb") as f:
        return base64.b64encode(f.read()).decode()


def main() -> None:
    with open(os.path.join(SRC, "body.xhtml")) as f:
        body = f.read()
    faces = (
        "@font-face{font-family:ISI;font-style:italic;src:url(data:font/woff2;base64,"
        + font("instrument-serif-italic.subset.woff2") + ") format('woff2')}"
        "@font-face{font-family:ISN;src:url(data:font/woff2;base64,"
        + font("instrument-serif.subset.woff2") + ") format('woff2')}"
    )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'role="img" aria-label="Full stack engineer. I make AI do useful work, and make it look good while it does.">'
        "<title>About Cameron</title>"
        f'<foreignObject x="0" y="0" width="{W}" height="{H}">'
        f'<div xmlns="http://www.w3.org/1999/xhtml"><style>{faces}</style>{body}</div>'
        "</foreignObject></svg>\n"
    )
    with open(OUT, "w") as f:
        f.write(svg)
    print(f"wrote {OUT} ({len(svg) // 1024} KB)")


if __name__ == "__main__":
    main()
