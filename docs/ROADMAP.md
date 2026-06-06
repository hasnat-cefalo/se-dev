# Roadmap

## Locked decisions (2026-06-06)

| Decision | Choice |
|---|---|
| Form factor | **Both** — interactive plugins *and* headless managed-agent cookbooks |
| First vertical (M1) | **dev-workflow** — `ticket-shipper` + `pr-reviewer` |
| Runtime | **Reuse `jira-claude-orchestrator`** as the execution engine; this repo is the library |
| Distribution | **Personal-first** — local marketplace; defer sensa-lab org rollout + team governance |

## M0 — Rails (week 1)

Goal: an empty-but-valid marketplace that turns CI green, so every later plugin is
validated automatically.

- `.claude-plugin/marketplace.json` (registers plugins as they land)
- `scripts/check.py`, `validate.py`, `version_bump.py`, `sync-agent-skills.py`
- `.github/workflows/{plugin-validate,secret-scan,version-bump}.yml` (secret-scan
  retargeted to Sensa patterns)
- `.githooks/pre-commit`, `.pre-commit-config.yaml`, `CLAUDE.md`, `LICENSE`, `.gitignore`
- One trivial `dev-workflow` skill + command to prove the pipeline validates end-to-end.

**Exit:** `python scripts/check.py` passes; `claude plugin validate` passes in CI.

## M1 — dev-workflow (weeks 2–3)

The highest-leverage loop, built on `jira-claude-orchestrator`.

**Vertical `plugins/vertical-plugins/dev-workflow/`**
- skills: `jira-ticket-triage`, `branch-and-pr`, `code-review`, `pr-description`,
  `release-notes`, `conventional-commits`
- commands: `/ship-ticket`, `/review-pr`, `/release-notes`
- `.mcp.json`: Atlassian (Jira) + GitHub placeholders

**Agents `plugins/agent-plugins/`**
- `ticket-shipper/` — ticket → implement → review → tests → PR → Jira comment
  (vendors: jira-ticket-triage, branch-and-pr, code-review, pr-description)
- `pr-reviewer/` — review a diff against Sensa conventions (ruff/mypy/layering/≥90%
  coverage/CLAUDE.md drift); stage inline comments (vendors: code-review)

**Cookbook `managed-agent-cookbooks/nightly-pr-triager/`**
- `agent.yaml` + `subagents/` (diff-reader → reviewer → note-writer) +
  `output_schema` + `steering-examples.json`

**Safety:** stage PRs/comments only; never auto-merge or push to `main`; cost budget per
ticket; Sonnet for review, Opus for implementation.

## M2 — platform-services + dataops (weeks 4–6)

- `service-scaffolder`, `migration-author` (platform-services)
- `pipeline-builder`, `tenant-onboarder` (dataops)
- Wire `storage-service` + `data-explorer` MCP connectors under `partner-built/sensa/`

## M3 — observability + ml-ops (weeks 7–9)

- `incident-responder` + headless `loki-incident-watcher` (Loki/Sentry + data-explorer)
- `anomaly-pipeline-eval`, `model-deploy` (ml-ops)

## M4 — hardening (week 10+)

- Agent eval / golden-task harness
- Cost + usage dashboard (reuse `ai-engineering-coach`)
- Docs + (optional, later) promote local marketplace to `sensa-lab`
