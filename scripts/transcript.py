#!/usr/bin/env python3
"""Export a Claude Code session log as a back-and-forth transcript.

usage: transcript.py [session.jsonl] [--html]
With no file, it uses the newest session for the current folder.
Keeps: what you said, what Claude said, and one line per tool call.
Drops: system text, thinking, tool output.
"""
import glob, html, json, os, re, sys
from privacy_scan import scrub, report

def newest_session():
    d = os.path.expanduser("~/.claude/projects/" + os.getcwd().replace("/", "-").replace(".", "-"))
    files = sorted(glob.glob(d + "/*.jsonl"), key=os.path.getmtime)
    if not files:
        sys.exit(f"no Claude Code session in {d}")
    return files[-1]

def turns(path, scan=True):
    """Turns of the session. With scan=True every turn goes through the privacy scan."""
    out = []
    for line in open(path):
        d = json.loads(line)
        if d.get("isMeta") or d.get("isSidechain"):
            continue
        m = d.get("message") or {}
        ts = d.get("timestamp", "")
        c = m.get("content")
        if d.get("type") == "user" and isinstance(c, str) and not c.lstrip().startswith("<"):
            out.append(("you", re.sub(r"</?pasted_content[^>]*>", "", c).strip(), ts))
        elif d.get("type") == "assistant" and isinstance(c, list):
            for b in c:
                if b.get("type") == "text" and b["text"].strip():
                    out.append(("claude", b["text"].strip(), ts))
                elif b.get("type") == "tool_use":
                    i = b.get("input") or {}
                    what = i.get("description") or i.get("query") or i.get("file_path") or ""
                    out.append(("tool", f"{b['name']}: {what}".strip(": "), ts))
    if scan:
        clean, found = [], []
        for who, text, ts in out:
            text, f = scrub(text)
            clean.append((who, text, ts)); found += f
        out = clean
        report(found, f" of {os.path.basename(path)}")
        turns.found = found
    return out

def to_md(t):
    lines = []
    for who, text, ts in t:
        if who == "tool":
            lines.append(f"> ⚙️ `{text}`\n")
        else:
            lines.append(f"### {'🗣️ You' if who == 'you' else '🤖 Claude'} · {ts[11:16]} UTC\n\n{text}\n")
    return "\n".join(lines)

def to_html(t):
    rows = []
    for who, text, ts in t:
        rows.append(f'<div class="msg {who}"><div class="who">{ {"you":"🗣️ You (spoken)","claude":"🤖 Claude","tool":"⚙️"}[who] }</div>'
                    f'<div class="body">{html.escape(text)}</div></div>')
    return "\n".join(rows)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    t = turns(args[0] if args else newest_session())
    print(to_html(t) if "--html" in sys.argv else to_md(t))
