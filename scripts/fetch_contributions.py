"""Fetch the last year of contributions into data/contributions.json.

Uses GH_TOKEN (or GITHUB_TOKEN). On any failure it keeps the existing file,
so the daily workflow never breaks the cards.
"""
import json, os, sys, urllib.request
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "mfarhanabid21987-cyber")
OUT = Path(__file__).resolve().parent.parent / "data" / "contributions.json"
QUERY = """query($login:String!){user(login:$login){
  contributionsCollection{contributionCalendar{totalContributions
    weeks{contributionDays{date contributionCount}}}}}}"""

def main():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("no token; keeping existing data"); return
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-cards"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = json.load(r)
        cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    except Exception as e:  # keep the old data rather than failing the build
        print("fetch failed, keeping existing data:", e, file=sys.stderr); return
    days = [{"date": d["date"], "count": d["contributionCount"]}
            for w in cal["weeks"] for d in w["contributionDays"]]
    OUT.write_text(json.dumps({"user": USER, "total": cal["totalContributions"], "days": days}, indent=0) + "\n")
    print(f"saved {len(days)} days, total {cal['totalContributions']}")

if __name__ == "__main__":
    main()
