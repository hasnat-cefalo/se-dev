# nightly-pr-triager (managed-agent cookbook)

Headless form of the `pr-reviewer` agent. On a schedule (or on PR events), it gathers each
open PR's diff, reviews it against Sensa conventions, and **stages** a review file at
`./out/<pr-number>-review.md` for a human to act on.

## Security tier: **read + stage only**

- Tool surface starts fully disabled (`default_config.enabled: false`); only `read`,
  `grep`, `glob` are enabled on the orchestrator and `diff-reader`.
- Only the `note-writer` leaf gets `write`; its `output_schema` pins `path` to
  `^./out/<n>-review.md$`, and the runtime Write tool confines it to `./out/`.
- It **never** posts to GitHub/Jira, approves, or merges. `posted` is always `false`.
- Diffs and PR descriptions are treated as untrusted data (prompt-injection defense).

## Subagents (depth-1 leaf workers)

| Subagent | Role | Tools | Output |
|----------|------|-------|--------|
| `diff-reader` | fetch + summarize a PR diff, flag risk areas | read, grep, github MCP | schema JSON |
| `note-writer` | write the staged review markdown | read, **write** (`./out/`) | schema JSON |

## Configuration (env vars)

| Var | Purpose |
|-----|---------|
| `ANTHROPIC_API_KEY` | deploy/run the managed agent |
| `GITHUB_MCP_URL` | GitHub MCP endpoint used by the orchestrator + `diff-reader` |

Repo scope and schedule are supplied by the runner (e.g. `jira-claude-orchestrator` or a
cron deploy). See `../../docs/ARCHITECTURE.md` for the runtime contract.

## Deploy

```bash
export ANTHROPIC_API_KEY=sk-ant-...
export GITHUB_MCP_URL=...
scripts/deploy-managed-agent.sh nightly-pr-triager   # (deploy script lands with M4)
```

## Handoff notes

Output is staged, not shipped. A human (or the interactive `pr-reviewer`) reviews
`./out/*-review.md` and decides what to post. This mirrors the FSI rule: agents draft, a
qualified human signs off.
