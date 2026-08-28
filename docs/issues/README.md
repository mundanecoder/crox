# Crox Issue Backlog

These files are source issue specs. Create GitHub issues from them, then assign
developers one issue at a time.

## CLI Setup

Install and authenticate GitHub CLI:

```bash
brew install gh
gh auth login
```

Create all issues:

```bash
./scripts/create-github-issues.sh
```

Pick one issue and start a branch:

```bash
gh issue list
gh issue view 12
git switch -c issue-12-short-slug
```

Developer instruction:

```text
Implement GitHub issue #12 only. Keep scope strict. Add tests. Run checks.
```

