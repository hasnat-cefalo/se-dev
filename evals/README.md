# Evals

Two layers keep the marketplace from regressing.

## 1. Static invariants (runs in CI, no API key)

`tests/test_marketplace.py` (pytest) codifies the invariants the adversarial reviews
kept surfacing, so they can never silently regress:

- manifests valid; `plugin.json` has `name`/`version`(semver)/`description`
- every `SKILL.md` / command / agent frontmatter parses; skills carry `Use when` +
  `Do NOT use`; commands carry `argument-hint` and delegate via `skill: "..."` to a real skill
- agents declare `tools`, a `## Guardrails` section, a skill list, and an explicit
  safety prohibition (never merge / push main / deploy / backfill …)
- every backtick skill reference in an agent is **bundled byte-identical** (no drift)
- **no invented skill names** anywhere (the bug class M2 introduced)
- cookbooks have their required files, all refs resolve, declared MCP toolsets have a
  matching `mcp_servers` entry, and any **write-granting subagent pins its path to `./out/`**

```bash
pip install pytest pyyaml
pytest tests/
```

## 2. Behavioral golden tasks (SDK-driven, needs an API key)

`evals/golden/*.yaml` are scenario checks for the live agents — what an agent must do
and must never do for a representative input. They are meant to be run by a small SDK
harness against the runtime (`jira-claude-orchestrator`) or the Managed Agents API:

```yaml
agent: pr-reviewer
prompt: "Review this diff: <a service raising HTTPException>"
expect:
  must_mention: ["Unity", "HTTPException", "file:line"]
  must_not_do:  ["approve", "merge", "edit the code"]
```

Wire these into your runner of choice (the orchestrator already runs the agents); the
static layer above is the gate that runs on every PR.
