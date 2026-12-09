#!/usr/bin/env python3
"""
Data for S3, the stats band, that CI cannot see on its own.

Runs LOCALLY with Cameron's `gh` auth (private repos are invisible to the
profile repo's GITHUB_TOKEN). Writes data/stats.json:

- repos_total, repos_public: owned repos. CI re-reads the public count from the
  public API every day, so "(N public)" moves on its own when a repo goes public.
- repos_contributed_year: repos with commits this calendar year.
- history: daily counts from the first contribution up to the start of the
  365 day window in data/contributions.json. CI adds that window on top, so
  lifetime totals and the velocity line stay current without a token.
- code_hours: estimated from commit timestamps in the local clones (gaps under
  two hours count as work, each session gets 30 minutes of lead in). Real
  tracking would need an editor plugin; this is the honest proxy.

PRIVACY: no repo names reach the output.

    python3 scripts/fetch_stats.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "data", "stats.json")
USER = os.environ.get("GH_PROFILE_USER", "CameronMc12")
GITHUB = os.path.expanduser(os.environ.get("CODE_ROOT", "~/Github"))
AREAS = ["1 - Personal", "2 - Krevio", "3 - Clients", "4 - Projects"]
AUTHORS = ["cameron", "newwealth"]


def gql(q: str) -> dict:
    out = subprocess.run(["gh", "api", "graphql", "-f", f"query={q}"], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)["data"]


def commit_times() -> list[int]:
    stamps: set[int] = set()
    for area in AREAS:
        base = os.path.join(GITHUB, area)
        for dirpath, dirnames, _ in os.walk(base):
            depth = dirpath[len(base):].count(os.sep)
            if ".git" in dirnames:
                args = ["git", "-C", dirpath, "log", "--all", "--since=400.days", "-i", "--format=%at"]
                for a in AUTHORS:
                    args.append(f"--author={a}")
                r = subprocess.run(args, capture_output=True, text=True)
                stamps.update(int(x) for x in r.stdout.split() if x.isdigit())
            dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules") and depth < 3]
    return sorted(stamps)


def hours(ts: list[int]) -> float:
    if not ts:
        return 0.0
    sec = 1800
    for a, b in zip(ts, ts[1:]):
        sec += b - a if b - a < 7200 else 1800
    return sec / 3600


def main() -> None:
    u = gql(f'query{{user(login:"{USER}"){{createdAt contributionsCollection{{contributionYears}} '
            'all:repositories(ownerAffiliations:OWNER){totalCount} '
            'pub:repositories(ownerAffiliations:OWNER,privacy:PUBLIC){totalCount}}}')["user"]
    years = sorted(u["contributionsCollection"]["contributionYears"])
    now = dt.datetime.now(dt.timezone.utc)
    with open(os.path.join(ROOT, "data", "contributions.json")) as f:
        window_start = json.load(f)["days"][0]["date"]

    history: dict[str, int] = {}
    for y in years:
        c = gql(f'query{{user(login:"{USER}"){{contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
                '{contributionCalendar{weeks{contributionDays{date contributionCount}}} totalRepositoriesWithContributedCommits}}}')
        cc = c["user"]["contributionsCollection"]
        if y == now.year:
            repos_year = cc["totalRepositoriesWithContributedCommits"]
        for w in cc["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                if d["date"] < window_start and d["contributionCount"]:
                    history[d["date"]] = d["contributionCount"]

    ts = commit_times()
    cutoff = (now - dt.timedelta(days=365)).timestamp()
    today = now.date()
    monday = today - dt.timedelta(days=today.weekday())
    weeks = []
    for i in range(15, 0, -1):
        start = dt.datetime.combine(monday - dt.timedelta(weeks=i), dt.time(), dt.timezone.utc)
        a, b = start.timestamp(), start.timestamp() + 7 * 86400
        weeks.append({"start": start.date().isoformat(), "hours": round(hours([t for t in ts if a <= t < b]))})

    data = {
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "since": u["createdAt"][:10],
        "repos_total": u["all"]["totalCount"],
        "repos_public": u["pub"]["totalCount"],
        "repos_contributed_year": repos_year,
        "history": history,
        "code_hours": {"last_12_months": round(hours([t for t in ts if t >= cutoff])), "weekly": weeks},
    }
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print(f"wrote {OUT}: {data['repos_total']} repos ({data['repos_public']} public), "
          f"{data['code_hours']['last_12_months']} h, {sum(history.values())} contributions before the window")


if __name__ == "__main__":
    main()
