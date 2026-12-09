#!/usr/bin/env python3
"""Render every section, then shoot the baselines. One command after any change."""
from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Retired 2026-12-09 (scripts kept, not run): render_heatmap, render_stack, render_momentum,
# render_hours, render_week, render_shipped, render_contact. Stats (S3) carries their job.
STEPS = [
    "render_hero.py",       # 01
    "render_about.py",      # 02
    # render_projects.py (03) retired 2026-12-09: the About band carries "Currently building"
    "render_opensource.py", # S4, also rewrites the README rows
    "render_stats.py",      # 04 stats band (replaced the bare calendar 2026-12-09)
    "render_buttons.py",    # btn-*
]

for step in STEPS:
    r = subprocess.run([sys.executable, os.path.join(HERE, step)])
    if r.returncode:
        sys.exit(r.returncode)

if "--no-shots" not in sys.argv:
    subprocess.run([sys.executable, os.path.join(HERE, "shoot.py")])
