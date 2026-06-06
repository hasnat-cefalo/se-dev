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

> **Status: planning / scaffolding.** See [docs/ROADMAP.md](docs/ROADMAP.md) for the
> phased plan and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full design.

## What's here

```
plugins/
  vertical-plugins/      # source of truth: skills + commands + MCP connectors
  agent-plugins/         # named agents (prompt + vendored skills) — interactive
  partner-built/sensa/   # Sensa-specific MCP connectors (storage-service, data-explorer)
managed-agent-cookbooks/ # the same agents, headless (agent.yaml + leaf subagents)
scripts/                 # check / validate / version-bump / sync / deploy rails
docs/                    # ROADMAP.md, ARCHITECTURE.md
```

## Runtime

This repo is the **library** (the *what*). It does not run agents itself. The
**execution engine** is the existing [`jira-claude-orchestrator`](../jira-claude-orchestrator)
(Jira ticket → git worktree → Claude session → review → tests → PR → Jira comment).
See [docs/ARCHITECTURE.md#runtime-contract](docs/ARCHITECTURE.md) for how the two connect.

## Install (planned)

```bash
claude plugin marketplace add ./se-dev          # local marketplace (personal)
claude plugin install dev-workflow@claude-for-sensa-engineering
claude plugin install ticket-shipper@claude-for-sensa-engineering
```
