#!/usr/bin/env python3
"""Check submission files: format, author, and the privacy scan. Used by GitHub Actions.
usage: check_submission.py [--author LOGIN] submissions/*.json"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from privacy_scan import scrub

args = sys.argv[1:]; author = None
if args[:1] == ["--author"]: author, args = args[1].lower(), args[2:]
errors = []
for f in args:
    try: s = json.load(open(f))
    except Exception as e: errors.append(f"{f}: not valid JSON ({e})"); continue
    need = {"id": str, "user": str, "day": int, "stars": int, "title": str, "started": str, "submitted": str, "turns": list}
    for k, t in need.items():
        if not isinstance(s.get(k), t): errors.append(f"{f}: '{k}' missing or wrong type")
    if errors: continue
    if os.path.basename(f) != s["id"] + ".json": errors.append(f"{f}: file name must be {s['id']}.json")
    if not 0 <= s["stars"] <= 2: errors.append(f"{f}: stars must be 0, 1 or 2")
    if not 0 <= s["day"] <= 25: errors.append(f"{f}: day must be 0 to 25")
    if author:  # a pull request: you can only submit as yourself
        if s.get("github", "").lower() != author: errors.append(f"{f}: 'github' must be your login ({author})")
        if not s["id"].lower().startswith(author + "-d"): errors.append(f"{f}: id must be {author}-d{s['day']}")
    for i, t in enumerate(s["turns"]):
        if not (isinstance(t, list) and len(t) == 3 and t[0] in ("you", "claude", "tool")):
            errors.append(f"{f}: turn {i} must be [you|claude|tool, text, time]"); break
        _, found = scrub(t[1], words=[])
        if found: errors.append(f"{f}: turn {i} has private items: {sorted({k for k, _ in found})}")
    if re.search(r"(\d+[ ,\n]+){200,}", json.dumps(s)): errors.append(f"{f}: looks like it holds a puzzle input")
for e in errors: print("::error::" + e)
print(f"{len(args)} file(s), {len(errors)} problem(s)")
sys.exit(1 if errors else 0)
