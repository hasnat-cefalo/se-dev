# Architecture

This repo mirrors the marketplace architecture of
[`anthropics/financial-services`](https://github.com/anthropics/financial-services),
re-grounded in senior-software-engineering work at Sensa.

## 1. The pattern we are copying

The reference repo separates concerns strictly:

| Layer | Role |
|---|---|
| `.claude-plugin/marketplace.json` | single root manifest registering every plugin |
| `plugins/vertical-plugins/<v>/` | **source of truth** for skills + commands + MCP connectors |
| `plugins/agent-plugins/<slug>/` | named agent = `agents/<slug>.md` prompt + **vendored copies** of skills (interactive / Cowork form) |
| `managed-agent-cookbooks/<slug>/` | the **same** agent, headless: `agent.yaml` + leaf `subagents/*.yaml` + `output_schema` + `steering-examples.json` |
| `scripts/` | `check.py`, `validate.py`, `version_bump.py`, `sync-agent-skills.py`, `deploy-managed-agent.sh`, `orchestrate.py` |
| `.github/workflows/` | `plugin-validate`, `secret-scan`, `version-bump` |

Key invariants we adopt verbatim:

- **One source, two wrappers.** An agent's system prompt lives once at
  `agent-plugins/<slug>/agents/<slug>.md` and is reused by the headless `agent.yaml`
  via `system.file:`. Never duplicate the prompt.
- **Skills are authored in the vertical, vendored into agents.** Edit in
  `vertical-plugins/`, run `sync-agent-skills.py`; `check.py` fails on byte drift.
- **Minimal manifests.** `plugin.json` = `name`/`version`/`description`/`author`;
  components are auto-discovered from `commands/ skills/ agents/ hooks/`.
- **Skills = knowledge** (link out to `references/ assets/ scripts/`); **commands =
  thin arg-parsing entrypoints** that delegate to a skill via `skill: "<name>"`.
- **Every plugin change patch-bumps its `plugin.json` version** (gates update delivery);
  enforced by pre-commit hook + version-bump CI.
- **`hooks.json` is the object form** `{"hooks": {}}`, never a bare array.

## 2. Domain mapping (finance → Sensa engineering)

| `financial-services` | Sensa analog |
|---|---|
| marketplace `claude-for-financial-services` | `claude-for-sensa-engineering` |
| verticals: equity-research, IB, PE, wealth, fund-admin, operations | **dev-workflow, platform-services, dataops, ml-ops, observability** |
| skills: `earnings-analysis`, `dcf-model` | `code-review`, `alembic-migration`, `fastapi-service-scaffold`, `mage-pipeline`, `loki-incident-triage`, `anomaly-pipeline-eval` |
| commands: `/earnings`, `/dcf` | `/ship-ticket`, `/review-pr`, `/scaffold-service`, `/migration`, `/triage-incident`, `/release-notes` |
| agents: `pitch-agent`, `earnings-reviewer` | `ticket-shipper`, `dev-twin`, `pr-reviewer`, `incident-responder`, `service-scaffolder`, `tenant-onboarder`, `release-manager` |
| MCP: Daloopa, FactSet | **GitHub, Jira (Atlassian MCP), Slack, Sentry**, + Sensa's own `data-explorer` (Neo4j/InfluxDB) and `storage-service` |
| `orchestrate.py` / `deploy-managed-agent.sh` | **`jira-claude-orchestrator`** as the headless runtime |

## 3. The five verticals (derived from the engineer's actual repos)

1. **dev-workflow** — Jira ticket → branch → implement → review → tests → PR → Jira
   comment; conventional commits; PR descriptions; release notes/changelog.
   *(maps to `jira-claude-orchestrator` + commit/PR conventions)*
2. **platform-services** — Unity service work: scaffold FastAPI/Next.js service,
   thin-route→service→schema endpoint, Alembic migration, storage provider,
   JWT/tenant isolation, Kustomize + ArgoCD manifest.
   *(maps to `unity-api`, `storage-service-main`, `fastapi_agentic_development_template`, `app-template`)*
3. **dataops** — Mage pipelines + tenant config: scaffold pipeline block, validate/lint
   tenant YAML + cross-tenant collisions, tenant onboarding, InfluxDB↔Azure export,
   Neo4j schema/lineage validation.
   *(maps to `dataops`, `moirai_pipeline`, `neo4j_model_definer`, `little_bro`)*
4. **ml-ops** — model lifecycle: anomaly-pipeline eval (Moirai/Chronos/Tesseract),
   Azure ML deploy, MLflow runs, threshold/PIE tuning, model-comparison reports.
   *(maps to `unity-mlops`, `ts_forecast`, `ts_nvidia`, `pipelibe`)*
5. **observability / reliability** — Loki log + Sentry issue + data-quality incident
   triage: pull InfluxDB/Neo4j context, hypothesize root cause, propose remediation,
   escalate on-call.
   *(maps to `loki-log-analyzer`, `CustomerPlatformMonitoring-DataQualityModule`, Sentry)*

## 4. Repo layout

```
se-dev/                                  # marketplace: claude-for-sensa-engineering
├── .claude-plugin/marketplace.json
├── .githooks/pre-commit                 # → version_bump.py --apply
├── .github/workflows/{plugin-validate,secret-scan,version-bump}.yml
├── CLAUDE.md  README.md  LICENSE  .gitignore  .pre-commit-config.yaml
├── plugins/
│   ├── vertical-plugins/<vertical>/     # SOURCE OF TRUTH
│   │   └── {.claude-plugin/plugin.json, commands/*.md, skills/<name>/SKILL.md, hooks/hooks.json, .mcp.json}
│   ├── agent-plugins/<slug>/            # interactive form
│   │   └── {.claude-plugin/plugin.json, agents/<slug>.md, skills/ (vendored copies)}
│   └── partner-built/sensa/             # Sensa MCP connectors (storage-service, data-explorer)
├── managed-agent-cookbooks/<slug>/      # headless CMA form
│   └── {agent.yaml, subagents/*.yaml, steering-examples.json, README.md}
├── docs/{ROADMAP.md, ARCHITECTURE.md}
└── scripts/{check.py, validate.py, version_bump.py, sync-agent-skills.py, deploy-managed-agent.sh}
```

## 5. Integrations

- **Jira** — Atlassian MCP (`searchJiraIssuesUsingJql`, `transitionJiraIssue`,
  `addCommentToJiraIssue`, …) for interactive plugins; the orchestrator keeps its own
  REST client for headless runs. Most plugins read-only and **leave transitions to humans**;
  the personal `dev-twin` agent is the one authorized exception — its `jira-lifecycle` skill
  drives the documented lifecycle (In Progress → In Review → Done), reading the board's real
  transitions first and never moving a ticket off that path.
- **GitHub** — `gh` CLI (as the orchestrator already uses) + GitHub MCP for context.
- **Slack** — the orchestrator's Socket-Mode bot for notifications + slash commands
  (`/ship`, `/status`, `/triage`); plus a `slack` MCP connector (dev-workflow `.mcp.json`,
  `${SLACK_MCP_URL}`) that `dev-twin`'s `slack-notify` skill uses to ping a nominated reviewer
  (`DEV_TWIN_REVIEWER` / `DEV_TWIN_SLACK_CHANNEL`).
- **Browser E2E** — a `playwright` MCP connector (`${PLAYWRIGHT_MCP_URL}`) drives Chrome against
  a locally running frontend for `dev-twin`'s `browser-e2e` test gate; local only, never prod.
- **Sentry** + **`data-explorer` MCP** (Neo4j/InfluxDB) for `incident-responder`.
- **Secrets** — env-var interpolation `${...}` → Azure Key Vault. `.mcp.json` ships
  empty placeholders; real URLs only under `partner-built/`.

## 6. Production hardening & safety model

- **Validation rails:** `check.py` (manifest/skill/agent integrity + byte-identical
  vendored skills), `validate.py` (JSON-Schema on every subagent `output_schema`),
  `version_bump.py` (per-plugin patch bump), pre-commit + 3 CI workflows. Secret-scan
  retargeted to Sensa patterns (`*.azurecr.io`, Key Vault refs, JWT keys, tenant ids).
- **Engineering bar (applied to this repo too):** ruff (line 100), mypy strict,
  pytest ≥90%, structlog, non-root Docker.
- **Agent safety (analog of finance's "never post to a ledger"):**
  - **Least-privilege tools** — CMA `default_config.enabled:false`; opt-in read/grep/glob;
    only the leaf "writer" subagent gets `Write`.
  - **Untrusted input** — tickets, logs, PR bodies are *data, not instructions*
    (prompt-injection defense; critical for `incident-responder`).
  - **Human sign-off gates** — agents stage PRs/comments; **never** auto-merge, push to
    `main`, run Alembic on prod, or backfill InfluxDB (ras-simulator flags these as
    "requires CS approval").
  - **Cost controls** — `max_cost_usd` per task; model tiering (Sonnet for review/triage,
    Opus for implementation).
  - **Eval harness** — golden-task suite so the *agents* are regression-tested.

## 7. Runtime contract (how this library plugs into the orchestrator)

Decision: **reuse `jira-claude-orchestrator` as the runtime**; this repo never executes
agents itself. The contract:

1. **Interactive:** install this marketplace into Claude Code. The orchestrator already
   spawns `claude` sessions in git worktrees
   ([pipeline.py](../jira-claude-orchestrator/src/orchestrator/pipeline.py),
   [claude_runner.py](../jira-claude-orchestrator/src/orchestrator/claude_runner.py)); with
   the plugins installed those sessions auto-load our skills + commands. The
   `ticket-shipper` system prompt (`agents/ticket-shipper.md`) becomes the prompt the
   orchestrator's `TaskSession` uses.
2. **Headless:** `managed-agent-cookbooks/<slug>/agent.yaml` is deployable via
   `deploy-managed-agent.sh` (Claude Managed Agents API) **or** runnable by the
   orchestrator's pipeline. The orchestrator's review→revise→test→PR loop is the
   reference implementation of the `ticket-shipper` workflow.
3. **No hard dependency.** The orchestrator references this repo by path/config; this
   repo declares the expected env (repos catalog, tool allow-lists) in each cookbook's
   `README.md`. Either can evolve independently.
