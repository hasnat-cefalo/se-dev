---
description: Draft release notes / a changelog from git history and conventional commits
argument-hint: "[from-ref] [to-ref]  (default: last tag..HEAD)"
---

# Release Notes Command

Generate human-readable release notes and a Keep-a-Changelog entry from the commit
history of a repo, grouped by Conventional Commit type.

## Workflow

### Step 1: Resolve the range

Parse the arguments for a `from-ref` and `to-ref`.
- If both are given, use `from-ref..to-ref`.
- If only one is given, treat it as `from-ref` and use `from-ref..HEAD`.
- If none are given, default to `$(git describe --tags --abbrev=0)..HEAD`; if there is
  no tag yet, use the full history (`HEAD`).

Confirm the resolved range with the user if it is ambiguous.

### Step 2: Generate the notes

Use `skill: "release-notes"` to:
1. Collect commits in the range (`git log --no-merges --pretty=...`).
2. Group them by Conventional Commit type (feat, fix, perf, refactor, docs, etc.).
3. Extract Jira keys (`ABC-123`) and PR numbers (`#123`) for cross-links.
4. Draft the changelog entry and a short prose summary.
5. Suggest the next semantic version based on the change mix.

### Step 3: Deliver

Output the drafted `## [version] - YYYY-MM-DD` changelog block and the prose summary.
**Do not** create or push a git tag or a GitHub release unless the user explicitly asks.

## Quality checklist

- [ ] Range resolved and confirmed
- [ ] Commits grouped by type; nothing dropped into the wrong bucket
- [ ] Breaking changes called out in their own section
- [ ] Jira keys / PR numbers linked
- [ ] Suggested version follows semver (breaking → major, feat → minor, fix → patch)
- [ ] No tag/release created without explicit approval
