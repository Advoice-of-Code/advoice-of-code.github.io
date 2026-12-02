#!/bin/sh
# Open a pull request that adds one submission to Advoice of Code.
# usage: scripts/submit.sh submissions/<login>-d<N>.json
# Needs the GitHub CLI (gh) logged in. It forks the repo into your account if you have no fork yet.
set -e
REPO=Advoice-of-Code/advoice-of-code.github.io
f="$1"; [ -f "$f" ] || { echo "usage: $0 submissions/<login>-d<N>.json"; exit 1; }
here=$(cd "$(dirname "$0")/.." && pwd); name=$(basename "$f" .json)
login=$(gh api user --jq .login)
python3 "$here/scripts/check_submission.py" --author "$login" "$f"
tmp=$(mktemp -d)
gh repo fork "$REPO" --clone=false >/dev/null 2>&1 || true
gh repo clone "$login/advoice-of-code.github.io" "$tmp/repo" -- --depth 1 -q
cd "$tmp/repo"
git remote add upstream "https://github.com/$REPO.git" 2>/dev/null || true
git fetch -q --depth 1 upstream main && git checkout -q -b "submit-$name" upstream/main
mkdir -p submissions && cp "$here/$f" "submissions/$name.json"
git add -f "submissions/$name.json"
git diff --cached --quiet && { echo "Nothing to submit: submissions/$name.json is already on main with the same content."; exit 1; }
git commit -qm "Submit $name"
git push -q -f origin "submit-$name"
title=$(python3 -c "import json,sys;s=json.load(open(sys.argv[1]));print(f\"Day {s['day']}: {s['title']}\")" "submissions/$name.json")
gh pr create --repo "$REPO" --head "$login:submit-$name" --title "$title" \
  --body "Submission \`$name\`. The privacy scan passed on my machine; the check runs again here."
rm -rf "$tmp"
