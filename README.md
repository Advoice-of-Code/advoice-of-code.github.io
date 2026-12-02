# 🎄 Advoice of Code

Advent of Code, said out loud. You solve each puzzle by talking to an AI agent, and you post the raw
conversation. The site shows every transcript and a leaderboard: stars first, then the fewest words spoken.

- **The prompt:** [PROMPT.md](PROMPT.md). Save it as `CLAUDE.md` in your Advent of Code folder.
  It talks you through the puzzle: it asks the questions, you do the thinking, then it codes your plan. Say "submit it" when you are done.
- **Submit (by pull request):** clone this repo to `~/advoice-of-code`, then say "submit it" to your agent. It runs
  `scripts/add_session.py <session.jsonl> --github <you> --day N --stars N --title "..."`, shows you the privacy report,
  and after your yes runs `scripts/submit.sh submissions/<you>-dN.json`, which opens the pull request.
  A check makes sure the PR only adds your own file and that it passes the privacy scan. Merged = on the leaderboard.
- **Privacy:** every turn goes through `scripts/privacy_scan.py` (keys, tokens, cookies, emails, phone numbers,
  IPs, home paths, plus your own `.privacy-words`). GitHub Actions runs the same scan on every pull request.
- **Never posted:** your puzzle input, the puzzle text, and your code.

> "There's a new kind of coding I call 'vibe coding', where you fully give in to the vibes, embrace exponentials,
> and forget that the code even exists. … I just talk to Composer with SuperWhisper so I barely even touch the keyboard."
> [Andrej Karpathy, Feb 2, 2025](https://x.com/karpathy/status/1886192184808149383)

The site is in `site/`. GitHub Actions builds it with `python3 scripts/build_site.py` and publishes it to https://advoice-of-code.github.io on every merge. Day 0 is the conversation that made it.
