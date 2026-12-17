"""Fetch the profile owner's contribution calendar, repo stats and merged PR
count from GitHub's GraphQL API and save them to data/contributions.json.
Runs inside the GitHub Action. If a request fails, the old file is kept."""
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config" / "profile.json").read_text())
OUT = ROOT / "data" / "contributions.json"

CALENDAR = """
contributionsCollection {
  contributionCalendar {
    totalContributions
    weeks { contributionDays { date contributionCount weekday } }
  }
}
"""
FULL = """
query($login: String!) {
  user(login: $login) {
    repoCount: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      nodes { name stargazerCount forkCount primaryLanguage { name color } }
    }
    pullRequests(states: MERGED) { totalCount }
    %s
  }
}
""" % CALENDAR
BASIC = "query($login: String!) { user(login: $login) { %s } }" % CALENDAR


def run(query, token):
    body = json.dumps({"query": query, "variables": {"login": CONFIG["username"]}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors") or not payload.get("data", {}).get("user"):
        raise RuntimeError(payload.get("errors") or "user not found")
    return payload["data"]["user"]


def main() -> int:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("No token set; keeping existing data.")
        return 0
    old = {}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text())
        except Exception:
            old = {}
    try:
        try:
            user = run(FULL, token)
        except Exception as exc:
            print(f"Full query failed ({exc}); trying calendar only.")
            user = run(BASIC, token)
    except Exception as exc:
        print(f"Could not fetch data: {exc}")
        return 0

    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [
        {"date": d["date"], "count": d["contributionCount"]}
        for week in cal["weeks"]
        for d in week["contributionDays"]
    ]
    data = {"total": cal["totalContributions"], "days": days,
            "stats": old.get("stats", {}), "repos": old.get("repos", {})}
    if "repositories" in user:
        nodes = user["repositories"]["nodes"]
        data["stats"] = {
            "repos": user["repoCount"]["totalCount"],
            "stars": sum(n["stargazerCount"] for n in nodes),
            "prs": user["pullRequests"]["totalCount"],
        }
        data["repos"] = {
            n["name"].lower(): {
                "stars": n["stargazerCount"],
                "forks": n["forkCount"],
                "language": (n["primaryLanguage"] or {}).get("name"),
                "color": (n["primaryLanguage"] or {}).get("color"),
            }
            for n in nodes
        }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data))
    print(f"Saved {len(days)} days, {cal['totalContributions']} contributions, stats {data['stats']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
