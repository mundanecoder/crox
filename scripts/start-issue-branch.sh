#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Usage: ./scripts/start-issue-branch.sh <issue-number> <short-slug>" >&2
  echo "Example: ./scripts/start-issue-branch.sh 12 moderation-filters" >&2
  exit 1
fi

issue_number="$1"
slug="$2"

git switch -c "issue-${issue_number}-${slug}"

