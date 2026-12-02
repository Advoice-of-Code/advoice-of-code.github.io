#!/usr/bin/env python3
"""Talk to adventofcode.com without a browser.

  aoc.py input DAY               save your puzzle input to input/dayNN.txt (once; it is cached)
  aoc.py submit DAY PART ANSWER  send an answer; prints right, wrong, or how long to wait
  aoc.py stars [LOGIN]           stars per day from the Advibe of Code private leaderboard

Needs your Advent of Code login cookie, once: in your browser on adventofcode.com, open the
developer tools, copy the value of the cookie named "session", and put it in .env as
    AOC_SESSION=...
.env and input/ are gitignored: your cookie and your input never leave this computer.
Advent of Code has no official API; these are the plain web requests its own pages make.
Be gentle: inputs are cached, and the leaderboard is fetched at most once every 15 minutes.
"""
import json, os, re, sys, time, urllib.parse, urllib.request

YEAR = 2026
BOARD = "860539"                       # Advibe of Code private leaderboard (join code 860539-e55651eb)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
UA = "github.com/Advibe-of-Code/advibe-of-code.github.io (scripts/aoc.py)"

def session():
    s = os.environ.get("AOC_SESSION")
    env = os.path.join(ROOT, ".env")
    if not s and os.path.exists(env):
        for line in open(env):
            if line.startswith("AOC_SESSION="):
                s = line.split("=", 1)[1].strip()
    if not s:
        sys.exit("No Advent of Code login. Put AOC_SESSION=<your session cookie> in .env (see aoc.py --help).")
    return s

def request(path, data=None):
    req = urllib.request.Request(f"https://adventofcode.com{path}",
        data=urllib.parse.urlencode(data).encode() if data else None,
        headers={"Cookie": "session=" + session(), "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode()
    except urllib.error.HTTPError as e:
        if e.code in (400, 500): sys.exit("Advent of Code refused the login cookie. It may have expired: copy a fresh one into .env.")
        if e.code == 404: sys.exit("Not found. Is that day unlocked yet?")
        raise

def get_input(day):
    path = os.path.join(ROOT, "input", f"day{day:02d}.txt")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").write(request(f"/{YEAR}/day/{day}/input"))
    print(path)

def submit(day, part, answer):
    page = request(f"/{YEAR}/day/{day}/answer", {"level": part, "answer": answer})
    text = re.sub(r"<[^>]+>", "", re.search(r"<article>(.*?)</article>", page, re.S).group(1)).strip()
    if "That's the right answer" in text: print("RIGHT ⭐ " + text.split("!")[0] + "!")
    elif "You gave an answer too recently" in text: print("WAIT: " + text.split(".")[1].strip() + ".")
    elif "Did you already complete it" in text: print("ALREADY DONE: this part is solved.")
    else: print("WRONG: " + text.split("  ")[0])

def stars(login=None):
    cache = os.path.join(ROOT, "input", "leaderboard.json")
    if not os.path.exists(cache) or time.time() - os.path.getmtime(cache) > 900:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        open(cache, "w").write(request(f"/{YEAR}/leaderboard/private/view/{BOARD}.json"))
    members = json.load(open(cache))["members"].values()
    out = {m.get("name") or f"anonymous #{m['id']}": {int(d): len(p) for d, p in m["completion_day_level"].items()} for m in members}
    if login:
        out = {k: v for k, v in out.items() if k.lower() == login.lower()}
    print(json.dumps(out, indent=1, sort_keys=True))

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): print(__doc__); sys.exit(0)
    if a[0] == "input": get_input(int(a[1]))
    elif a[0] == "submit": submit(int(a[1]), int(a[2]), a[3])
    elif a[0] == "stars": stars(a[1] if len(a) > 1 else None)
    else: print(__doc__); sys.exit(1)
