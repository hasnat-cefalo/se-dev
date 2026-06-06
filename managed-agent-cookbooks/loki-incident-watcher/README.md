# loki-incident-watcher (managed-agent cookbook)

Headless form of the `incident-responder` agent. On a schedule or on alert events, it gathers
read-only context for each incident (Loki logs, Sentry issues, data-quality alerts), classifies
the root cause, and **stages** a triage file at `./out/<incident-id>-triage.md` for the on-call
human. It never remediates.

## Security tier: **read + stage only**

- Tools start fully disabled (`default_config.enabled: false`); only `read`/`grep`/`glob` and
  read-only MCP connectors (Sentry, Loki, data-explorer) are enabled.
- Only the `note-writer` leaf gets `write`, and its `output_schema` pins the path to
  `^./out/<incident-id>-triage.md$`.
- It **never** restarts/scales/rolls back/redeploys, pages, silences alerts, deploys models, or
  writes platform data. `acted` is always `false`.
- Logs, issues, and alerts are treated as untrusted data (prompt-injection defense).

## Subagents (depth-1 leaf workers)

| Subagent | Role | Tools | Output |
|----------|------|-------|--------|
| `log-reader` | gather + summarize logs/issue/alert, propose root-cause candidates | read, grep, sentry + loki MCP | schema JSON |
| `note-writer` | write the staged triage markdown | read, **write** (`./out/`) | schema JSON |

## Configuration (env vars)

| Var | Purpose |
|-----|---------|
| `ANTHROPIC_API_KEY` | deploy/run the managed agent |
| `SENTRY_MCP_URL` | Sentry MCP endpoint |
| `LOKI_MCP_URL` | Loki MCP endpoint (or a logcli/HTTP shim) |
| `DATA_EXPLORER_MCP_URL` | data-explorer MCP (asset graph + telemetry context) |
| `STORAGE_SERVICE_MCP_URL` | storage-service MCP (typed, tenant-scoped reads of stored artifacts) |

Scope (services, label selectors) and schedule are supplied by the runner. See
`../../docs/ARCHITECTURE.md` for the runtime contract.

## Handoff notes

Output is staged, not acted on. The on-call human (or the interactive `incident-responder`)
reads `./out/*-triage.md` and decides what to do. Agents triage; humans remediate.
