# dev-twin-pilot (managed-agent cookbook)

Headless form of the `dev-twin` agent, in **pause-and-notify** mode at the **read + stage** tier.
On a schedule or on assignment events, it picks a ticket from my Jira queue, moves it to
*In Progress*, and **stages** an implementation brief at `./out/<TICKET-KEY>-plan.md`, then pings my
reviewer on Slack. It never writes code, commits, pushes, opens a PR, or merges.

> **Where the code gets written.** This managed-agent cookbook stages a *plan*, not a diff — the
> repo's safety model confines any write-enabled leaf to `./out/`. The test-driven implementation up
> to the review gate is performed by the **interactive `dev-twin`** (the same `agents/dev-twin.md`
> prompt) running in the orchestrator's sandboxed git worktree, where `edit`/`write`/`bash` are
> available. A human then reviews and owns commit → PR → merge.

## Security tier: **read + stage only**

- Tools start fully disabled (`default_config.enabled: false`); the orchestrator enables only
  `read`/`grep`/`glob` plus read-oriented MCP (atlassian, slack, github). **No `edit`/`write`/`bash`.**
- Only the `note-writer` leaf gets `write`, and its `output_schema` pins the path to
  `^./out/<TICKET-KEY>-plan.md$`. `acted` is always `false`.
- Jira transitions are limited in headless mode to **In Progress** (at pickup) and **Done** (only on
  a confirmed `github.pr_merged`). In Review / commit / PR happen later under human control.
- Tickets, comments, attachments, logs, and Slack replies are treated as **untrusted data**
  (prompt-injection defense).

## Subagents (depth-1 leaf workers)

| Subagent | Role | Tools | Output |
|----------|------|-------|--------|
| `ticket-picker` | select + pull one ticket's context, flag ambiguities | read, grep, atlassian MCP | schema JSON |
| `note-writer` | stage the `./out/<KEY>-plan.md` implementation brief | read, **write** (`./out/`) | schema JSON |

## Configuration (env vars)

| Var | Purpose |
|-----|---------|
| `ANTHROPIC_API_KEY` | deploy/run the managed agent |
| `ATLASSIAN_MCP_URL` | Atlassian (Jira) MCP endpoint — queue, context, transitions |
| `SLACK_MCP_URL` | Slack MCP endpoint — the review-gate ping |
| `GITHUB_MCP_URL` | GitHub MCP endpoint — read PR/merge state for the `pr_merged` event |
| `DEV_TWIN_REVIEWER` | Slack handle/member id to at-mention |
| `DEV_TWIN_SLACK_CHANNEL` | target Slack channel (single global default) |

The repo(s) in scope, label/queue selectors, and the schedule are supplied by the runner. See
`../../docs/ARCHITECTURE.md` for the runtime contract.

## Handoff notes

Output is staged, not shipped. The `./out/<KEY>-plan.md` brief is picked up by the interactive
`dev-twin` (orchestrator worktree), which implements test-first up to the review gate; a human then
manually tests, confirms, and the interactive agent opens the PR, posts to Slack, and runs the rest
of the lifecycle. This cookbook implements the *pause-and-notify* contract at the read + stage tier:
it triages + plans + notifies; humans (and the sandboxed interactive agent) own code, commit, PR, and
merge. The one autonomous write past the gate is the merge → Done transition, only on a confirmed merge.
