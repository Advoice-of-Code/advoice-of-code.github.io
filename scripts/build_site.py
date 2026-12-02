#!/usr/bin/env python3
"""Make site/data.js (+ index.md, llms.txt) from submissions/*.json.
Submissions are already privacy-scanned by add_session.py; they are scanned again here.
usage: build_site.py [--samples]   (--samples adds the made-up demo entries; never for the public site)"""
import glob
import json, os, sys
from collections import Counter
from datetime import datetime, timedelta, timezone
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from transcript import turns
from privacy_scan import scrub

UNLOCK = {1: "2026-12-01T05:00:00Z"}  # midnight US Eastern

def iso(dt): return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
def parse(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))

subs = []
for f in sorted(glob.glob(os.path.join(here, "..", "submissions", "*.json"))):
    sub = json.load(open(f))
    sub.setdefault("turns", []); sub.setdefault("privacy", {})
    for x in sub["turns"]:
        x[1], found = scrub(x[1])
        for k, _ in found: sub["privacy"][k] = sub["privacy"].get(k, 0) + 1
    subs.append(sub)
for s in (json.load(open(os.path.join(here, "samples.json"))) if "--samples" in sys.argv else []):
    start, end = parse(s.pop("started")), parse(s.pop("submitted"))
    n = len(s["turns"]); found = []
    out = []
    for i, (who, text) in enumerate(s["turns"]):
        text, f = scrub(text); found += f
        out.append([who, text, iso(start + (end - start) * i / max(n - 1, 1))])
    s.update(turns=out, started=iso(start), submitted=iso(end),
             privacy=dict(Counter(k for k, _ in found)))
    subs.append(s)

for s in subs:
    s["prompts"] = sum(1 for x in s["turns"] if x[0] == "you")
    if s.get("transcript") is not False:  # score-only entries bring their own word count
        s["words"] = sum(len(x[1].split()) for x in s["turns"] if x[0] == "you")
out = os.path.join(here, "..", "site", "data.js")
prompt = open(os.path.join(here, "..", "PROMPT.md")).read()
open(os.path.join(here, "..", "site", "prompt.md"), "w").write(prompt)
open(out, "w").write("window.PROMPT = " + json.dumps(prompt.split("---", 1)[1].strip(), ensure_ascii=False) + ";\nwindow.UNLOCK = " + json.dumps(UNLOCK) + ";\nwindow.SUBMISSIONS = "
                     + json.dumps(subs, ensure_ascii=False, indent=1) + ";\n")
print(f"{len(subs)} submissions → site/data.js", file=sys.stderr)

# markdown copy of the site (index.md + llms.txt) for readers and agents
md = ["# Advoice of Code", "", "Advent of Code, said out loud. People solve each puzzle by talking to an AI agent and post the raw transcript.", "",
      "## Day 1 leaderboard", "", "| # | Elf | Stars | Submitted (UTC) | Things said |", "|---|---|---|---|---|"]
d1 = sorted([s for s in subs if s["day"] == 1], key=lambda s: (-s["stars"], s["submitted"], s["words"]))
md += [f"| {i+1} | @{s['user']} | {'★'*s['stars']} | {s['submitted']} | {s['prompts']} |" for i, s in enumerate(d1)]
md += ["", "## Transcripts", ""]
for s in subs:
    md += [f"### @{s['user']}: {s['title']}", ""] + (["_Score only: the conversation was kept private._", ""] if not s["turns"] else [])
    for who, text, ts in s["turns"]:
        md.append(f"- ⚙️ `{text}`" if who == "tool" else f"**{'@'+s['user'] if who=='you' else 'Claude'}** ({ts[11:16]} UTC): {text}\n")
    md.append("")
site = os.path.join(here, "..", "site")
open(os.path.join(site, "index.md"), "w").write("\n".join(md))
open(os.path.join(site, "llms.txt"), "w").write("# Advoice of Code\n\n> Advent of Code solved by voice with AI agents; each solve is a raw, privacy-scanned transcript.\n\n- [Full site as markdown](index.md)\n")
