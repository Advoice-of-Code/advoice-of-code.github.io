#!/usr/bin/env python3
"""Turn a Claude Code session log into a submission: submissions/<id>.json + days/NN/<user>.md.
Every turn goes through the privacy scan; only the scanned text is written.

usage: add_session.py SESSION.jsonl --github LOGIN --day N --stars N --title "..." [--avatar 🎄] [--tool "..."] [--badges blindfold,onebreath] [--keys N]
"""
import argparse, json, os, sys
from collections import Counter
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from transcript import turns, to_md

a = argparse.ArgumentParser()
a.add_argument("session"); a.add_argument("--github", help="your GitHub login (needed to submit by pull request)"); a.add_argument("--user", help="name to show; default: your GitHub login"); a.add_argument("--day", type=int, required=True)
a.add_argument("--stars", type=int, default=0); a.add_argument("--title", required=True)
a.add_argument("--avatar", default="🎄"); a.add_argument("--tool", default="Claude Code")
a.add_argument("--badges", default=""); a.add_argument("--keys", type=int)
o = a.parse_args()
o.user = o.user or o.github
if not o.user: a.error("give --github (or --user)")

t = turns(o.session)
sid = f"{o.github or o.user}-d{o.day}"
sub = {"id": sid, "user": o.user, **({"github": o.github} if o.github else {}), "avatar": o.avatar, "day": o.day, "stars": o.stars, "keys": o.keys,
       "tool": o.tool, "title": o.title, "badges": [b for b in o.badges.split(",") if b], "real": True,
       "started": t[0][2][:19] + "Z", "submitted": t[-1][2][:19] + "Z",
       "privacy": dict(Counter(k for k, _ in turns.found)), "turns": [list(x) for x in t]}
root = os.path.join(here, "..")
os.makedirs(os.path.join(root, "submissions"), exist_ok=True)
json.dump(sub, open(os.path.join(root, "submissions", sid + ".json"), "w"), ensure_ascii=False, indent=1)
d = os.path.join(root, "days", f"{o.day:02d}"); os.makedirs(d, exist_ok=True)
open(os.path.join(d, o.user + ".md"), "w").write(f"# Day {o.day}: {o.title}\n\n@{o.user} · {sub['submitted']} · {'★'*o.stars}\n\n" + to_md(t))
print(f"wrote submissions/{sid}.json and days/{o.day:02d}/{o.user}.md ({len(t)} turns)", file=sys.stderr)
