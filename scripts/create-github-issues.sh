#!/usr/bin/env bash
set -euo pipefail

if ! command -v gh >/dev/null 2>&1; then
  echo "GitHub CLI is not installed. Install it with: brew install gh" >&2
  exit 1
fi

if ! gh auth status >/dev/null 2>&1; then
  echo "GitHub CLI is not authenticated. Run: gh auth login" >&2
  exit 1
fi

for file in docs/issues/[0-9][0-9]-*.md; do
  title="$(sed -n '1s/^# //p' "$file")"
  if [[ -z "$title" ]]; then
    echo "Skipping $file: missing first-line markdown title" >&2
    continue
  fi

  if gh issue list --state all --search "$title in:title" --json title --jq '.[].title' | grep -Fxq "$title"; then
    echo "Skipping existing issue: $title"
    continue
  fi

  echo "Creating issue: $title"
  gh issue create --title "$title" --body-file "$file"
done
