# Claude for Sensa Engineering

A plugin marketplace of Claude agents, skills, and commands tailored to a senior
software engineer's workflow at Sensa — the multi-tenant aquaculture IoT platform
(Unity) on Azure: Python 3.12 / FastAPI + Next.js, InfluxDB / Neo4j / PostgreSQL,
Mage data pipelines, anomaly-detection MLOps, AKS / ArgoCD — driven through
**Slack, Jira, and GitHub**.

It is the engineering-domain analog of Anthropic's
[`anthropics/financial-services`](https://github.com/anthropics/financial-services)
reference repo: the same marketplace architecture (verticals → agents → cookbooks →
validation rails), rebuilt around real platform-engineering work instead of finance.

> **Status: complete (v0.1).** 5 verticals · 10 agents · 1 connector · 3 headless cookbooks ·
> 25 skills · 12 commands, behind the eval suite and 5 CI workflows. See
> [docs/ROADMAP.md](docs/ROADMAP.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and
> [docs/EVALS.md](docs/EVALS.md).

## Plugins

**Verticals** (skills + commands + MCP connectors):

| Vertical | Covers |
|----------|--------|
| `dev-workflow` | Jira→PR, code review, release notes, conventional commits |
| `platform-services` | scaffold FastAPI services/endpoints, Alembic migrations, storage providers |
| `dataops` | Mage pipelines, tenant-config validation, tenant onboarding |
| `observability` | Loki / Sentry / data-quality incident triage |
| `ml-ops` | anomaly + forecast model eval, threshold tuning, MLflow, Azure ML deploy |

**Agents** (interactive; the most automatable have a headless twin): `ticket-shipper`,
`dev-twin`, `pr-reviewer`, `service-scaffolder`, `migration-author`, `pipeline-builder`,
`tenant-onboarder`, `incident-responder`, `model-evaluator`, `model-deployer`.
`dev-twin` is the personal end-to-end loop (queue → TDD → review gate → PR + Slack + Jira lifecycle).

**Connector:** `sensa-connectors` — data-explorer (Neo4j + InfluxDB) + storage-service MCP.
**Headless cookbooks:** `nightly-pr-triager`, `loki-incident-watcher`, `dev-twin-pilot`.

## Layout

```
plugins/
  vertical-plugins/      # source of truth: skills + commands + MCP connectors
  agent-plugins/         # named agents (prompt + vendored skills) — interactive
  partner-built/sensa/   # Sensa MCP connectors (data-explorer, storage-service)
managed-agent-cookbooks/ # headless agents (agent.yaml + leaf subagents)
scripts/                 # check / validate / version-bump / sync / deploy / cost rails
tests/                   # pytest eval/regression suite (runs in CI)
evals/                   # behavioral golden tasks
docs/                    # ROADMAP, ARCHITECTURE, EVALS
```

## Runtime

This repo is the **library** (the *what*). It does not run agents itself. The
**execution engine** is the existing [`jira-claude-orchestrator`](../jira-claude-orchestrator)
(Jira ticket → git worktree → Claude session → review → tests → PR), plus the Claude
Managed Agents API for the headless cookbooks. See
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the runtime contract.

## Install

```bash
claude plugin marketplace add ./se-dev      # local marketplace
# verticals (slash commands + auto-triggered skills):
claude plugin install dev-workflow@claude-for-sensa-engineering
claude plugin install platform-services@claude-for-sensa-engineering
# named agents:
claude plugin install ticket-shipper@claude-for-sensa-engineering
claude plugin install dev-twin@claude-for-sensa-engineering
claude plugin install pr-reviewer@claude-for-sensa-engineering
# Sensa data connectors (used by incident-responder, etc.):
claude plugin install sensa-connectors@claude-for-sensa-engineering
```

## Develop

```bash
python3 scripts/check.py             # manifest + cross-ref + byte-identical vendoring lint
python3 scripts/sync-agent-skills.py # propagate a vertical skill edit into agent bundles
pytest tests/                        # eval/regression suite (227 checks)
bash scripts/test-cookbooks.sh       # dry-run validate the headless cookbooks
```

See [CLAUDE.md](CLAUDE.md) for contributor conventions and [docs/EVALS.md](docs/EVALS.md)
for the validation rails. **Note:** local `claude plugin validate` needs CLI ≥ 2.1.143 if you
add `displayName` to marketplace entries (omitted for now for older-CLI compatibility).
