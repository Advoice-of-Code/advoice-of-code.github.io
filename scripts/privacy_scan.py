#!/usr/bin/env python3
"""Privacy scan for transcripts: find private things and blank them out.

Catches: API keys and tokens, session cookies, private keys, emails, phone
numbers, home-folder paths (they show your username), IP addresses, and any
word you list in .privacy-words (one per line: your name, street, company...).
.privacy-words is gitignored, so the list itself is never posted.

usage: privacy_scan.py FILE      prints a report, exit 1 if anything was found
"""
import os, re, sys

RULES = [  # (kind, pattern, replacement)
 ("private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----", "[private key]"),
 ("API key",     r"\b(?:sk-(?:ant-)?[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|hf_[A-Za-z0-9]{30,})\b", "[secret]"),
 ("session cookie", r"(?i)\b(session|token|secret|password|passwd|api_key|apikey)(\s*[=:]\s*)['\"]?[A-Za-z0-9_\-./+]{12,}", r"\1\2[secret]"),
 ("long hex secret", r"\b[a-f0-9]{64,}\b", "[secret]"),
 ("email",       r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[email]"),
 ("phone",       r"(?<![\w/.])\+?1?[\s.-]?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b", "[phone]"),
 ("home path",   r"/(?:Users|home)/[A-Za-z0-9._-]+", "~"),
 ("home path",   r"-(?:Users|home)-[A-Za-z0-9._]+", "-~"),  # Claude Code's dashed folder names
 ("IP address",  r"\b(?!127\.0\.0\.1\b)(?:\d{1,3}\.){3}\d{1,3}\b", "[ip]"),
]

def load_words():
    for base in (os.getcwd(), os.path.join(os.path.dirname(__file__), "..")):
        p = os.path.join(base, ".privacy-words")
        if os.path.exists(p):
            return [w.strip() for w in open(p) if w.strip() and not w.startswith("#")]
    return []

def scrub(text, words=None):
    """Return (clean_text, findings) where findings is a list of (kind, original)."""
    found = []
    for kind, pat, rep in RULES:
        for m in re.finditer(pat, text):
            found.append((kind, m.group(0)))
        text = re.sub(pat, rep, text)
    for w in (load_words() if words is None else words):
        pat = r"(?i)\b" + re.escape(w) + r"\b"
        for m in re.finditer(pat, text):
            found.append(("your word list", m.group(0)))
        text = re.sub(pat, "[redacted]", text)
    return text, found

def report(found, where="", out=sys.stderr):
    if not found:
        print(f"🛡️  privacy scan{where}: clean", file=out); return
    print(f"🛡️  privacy scan{where}: removed {len(found)}", file=out)
    for kind, orig in found:
        shown = orig if kind in ("home path",) else orig[:3] + "…"
        print(f"   - {kind}: {shown}", file=out)

if __name__ == "__main__":
    text = open(sys.argv[1]).read()
    _, found = scrub(text)
    report(found, f" of {sys.argv[1]}")
    sys.exit(1 if found else 0)
