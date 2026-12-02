#!/usr/bin/env python3
"""Check submission files before they can reach the site. Used by GitHub Actions and the pre-commit hook.
A submission is data only. This checker only reads it; it never runs anything from it.

Rules: only known fields, each in a strict format with a size limit; you can only submit as yourself
(--author); the privacy scan must find nothing; no puzzle input.
usage: check_submission.py [--author LOGIN] submissions/*.json"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from privacy_scan import scrub

MAX_FILE = 2_000_000          # bytes
MAX_TURNS = 2000
MAX_TEXT = 40_000             # characters per turn
LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")          # GitHub login shape
ID = re.compile(r"^[A-Za-z0-9_-]{1,60}-d\d{1,2}$")
TIME = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?Z$")
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u202a-\u202e\u2066-\u2069]")  # incl. text-direction tricks
FIELDS = {"id", "user", "github", "avatar", "day", "stars", "keys", "tool", "title", "badges", "real",
          "started", "submitted", "privacy", "turns", "transcript", "words"}
BADGES = {"onebreath", "blindfold", "shame"}

def short_text(v, n):
    return isinstance(v, str) and 0 < len(v) <= n and not CONTROL.search(v) and "<" not in v and ">" not in v

def check(f, author):
    e = []
    if os.path.getsize(f) > MAX_FILE: return [f"{f}: bigger than {MAX_FILE} bytes"]
    try: s = json.load(open(f, encoding="utf-8"))
    except Exception as x: return [f"{f}: not valid JSON ({x})"]
    if not isinstance(s, dict): return [f"{f}: must be a JSON object"]
    extra = set(s) - FIELDS
    if extra: e.append(f"{f}: unknown fields {sorted(extra)}")
    if not (isinstance(s.get("id"), str) and ID.match(s["id"])): e.append(f"{f}: id must look like <login>-d<day>")
    elif os.path.basename(f) != s["id"] + ".json": e.append(f"{f}: file name must be {s['id']}.json")
    if not short_text(s.get("user"), 40): e.append(f"{f}: user must be 1-40 plain characters")
    if "github" in s and not (isinstance(s["github"], str) and LOGIN.match(s["github"])): e.append(f"{f}: github must be a GitHub login")
    if not short_text(s.get("title"), 140): e.append(f"{f}: title must be 1-140 plain characters")
    if "tool" in s and not short_text(s["tool"], 60): e.append(f"{f}: tool must be 1-60 plain characters")
    if "avatar" in s and not (isinstance(s["avatar"], str) and len(s["avatar"]) <= 4 and not CONTROL.search(s["avatar"]) and not re.search(r"[<>\"'&]", s["avatar"])): e.append(f"{f}: avatar must be one emoji")
    for k, lo, hi in (("day", 0, 25), ("stars", 0, 2)):
        if not (type(s.get(k)) is int and lo <= s[k] <= hi): e.append(f"{f}: {k} must be a whole number {lo}-{hi}")
    if s.get("keys") is not None and not (type(s["keys"]) is int and 0 <= s["keys"] < 10**6): e.append(f"{f}: keys must be a whole number")
    if "real" in s and type(s["real"]) is not bool: e.append(f"{f}: real must be true or false")
    if "badges" in s and not (isinstance(s["badges"], list) and set(s["badges"]) <= BADGES): e.append(f"{f}: badges must be from {sorted(BADGES)}")
    if "privacy" in s and not (isinstance(s["privacy"], dict) and all(short_text(k, 30) and type(v) is int for k, v in s["privacy"].items())): e.append(f"{f}: privacy must map names to counts")
    for k in ("started", "submitted"):
        if not (isinstance(s.get(k), str) and TIME.match(s[k])): e.append(f"{f}: {k} must be a UTC time like 2026-12-01T05:00:00Z")
    if author:  # a pull request: you can only submit as yourself
        if str(s.get("github", "")).lower() != author: e.append(f"{f}: 'github' must be your login ({author})")
        if not str(s.get("id", "")).lower().startswith(author + "-d"): e.append(f"{f}: id must be {author}-d<day>")
    t = s.get("turns")
    if "transcript" in s and type(s["transcript"]) is not bool: e.append(f"{f}: transcript must be true or false")
    if s.get("transcript") is False:  # score only: no conversation, just the word count
        if t not in (None, []): e.append(f"{f}: a score-only submission must have no turns")
        if not (type(s.get("words")) is int and 0 <= s["words"] < 10**6): e.append(f"{f}: words must be a whole number")
    elif "words" in s: e.append(f"{f}: words is counted from the turns; leave it out")
    elif not (isinstance(t, list) and 0 < len(t) <= MAX_TURNS): e.append(f"{f}: turns must be a list of 1-{MAX_TURNS}")
    else:
        for i, x in enumerate(t):
            if not (isinstance(x, list) and len(x) == 3 and x[0] in ("you", "claude", "tool")
                    and isinstance(x[1], str) and len(x[1]) <= MAX_TEXT and isinstance(x[2], str) and TIME.match(x[2])):
                e.append(f"{f}: turn {i} must be [you|claude|tool, text up to {MAX_TEXT} characters, UTC time]"); break
            if CONTROL.search(x[1]): e.append(f"{f}: turn {i} has hidden control characters"); break
            _, found = scrub(x[1], words=[])
            if found: e.append(f"{f}: turn {i} has private items: {sorted({k for k, _ in found})}"); break
    if re.search(r"(\d+[ ,\n]+){200,}", json.dumps(s)): e.append(f"{f}: looks like it holds a puzzle input")
    return e

if __name__ == "__main__":
    args = sys.argv[1:]; author = None
    if args[:1] == ["--author"]: author, args = args[1].lower(), args[2:]
    errors = [x for f in args for x in check(f, author)]
    for x in errors: print("::error::" + x)
    print(f"{len(args)} file(s), {len(errors)} problem(s)")
    sys.exit(1 if errors else 0)
