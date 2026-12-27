"""Fetch the last year of contributions into data/contributions.json, and
profile, repo and language numbers (public repos only) into data/stats.json.

Uses GH_TOKEN (or GITHUB_TOKEN). On any failure it keeps the existing files,
so the daily workflow never breaks the cards.
"""
import json, os, sys, urllib.request
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "mfarhan-abid")
OUT = Path(__file__).resolve().parent.parent / "data" / "contributions.json"
QUERY = """query($login:String!){user(login:$login){
  contributionsCollection{contributionCalendar{totalContributions
    weeks{contributionDays{date contributionCount}}}}}}"""

STATS_OUT = OUT.with_name("stats.json")
STATS_QUERY = """query($login:String!){user(login:$login){
  followers{totalCount} pullRequests{totalCount} issues{totalCount}
  contributionsCollection{totalCommitContributions}
  repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,orderBy:{field:NAME,direction:ASC}){
    totalCount nodes{name description stargazerCount forkCount primaryLanguage{name}
      languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""


def fetch_stats(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": STATS_QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-cards"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            u = json.load(r)["data"]["user"]
        nodes = u["repositories"]["nodes"]
        langs = {}
        for n in nodes:
            for e in n["languages"]["edges"]:
                langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
        stats = {
            "followers": u["followers"]["totalCount"],
            "stars": sum(n["stargazerCount"] for n in nodes),
            "commits": u["contributionsCollection"]["totalCommitContributions"],
            "prs": u["pullRequests"]["totalCount"],
            "issues": u["issues"]["totalCount"],
            "repos": u["repositories"]["totalCount"],
            "languages": dict(sorted(langs.items(), key=lambda t: (-t[1], t[0]))),
            "projects": {n["name"]: {
                "description": n["description"] or "",
                "language": (n["primaryLanguage"] or {}).get("name", ""),
                "stars": n["stargazerCount"], "forks": n["forkCount"]} for n in nodes},
        }
    except Exception as e:  # keep the old data rather than failing the build
        print("stats fetch failed, keeping existing data:", e, file=sys.stderr); return
    STATS_OUT.write_text(json.dumps(stats, indent=1, ensure_ascii=False) + "\n")
    print("saved stats")


def main():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("no token; keeping existing data"); return
    fetch_stats(token)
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
