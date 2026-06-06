# Evals & hardening (M4)

How the marketplace stays correct as it grows.

## Validation rails (run on every PR)

| Tool | What it guarantees |
|------|--------------------|
| `scripts/check.py` | manifests parse; cross-refs resolve; vendored skills byte-identical; required plugin fields; every skill/command frontmatter parses |
| `tests/test_marketplace.py` (pytest) | the invariants from every adversarial review — frontmatter quality, no invented skill refs, agent guardrails + safety prohibition, cookbook write-confinement to `./out/` |
| `scripts/test-cookbooks.sh` | each managed-agent cookbook dry-runs to a well-formed, depth-1 POST body with a non-empty system prompt and no leaked `output_schema` |
| `scripts/version_bump.py` | a changed plugin's version is bumped (gates update delivery) |
| CI: `evals`, `check`, `plugin-validate`, `secret-scan`, `version-bump` | the above, on PR + push to main |

## Behavioral golden tasks

`evals/golden/*.yaml` describe what each live agent must do and must never do for a
representative (often prompt-injected) input — to be run by an SDK harness against the
runtime. See `evals/README.md`.

## Headless deploy

```bash
# validate locally (no API key):
bash scripts/test-cookbooks.sh
scripts/deploy-managed-agent.sh loki-incident-watcher --dry-run

# deploy (Managed Agents API):
export ANTHROPIC_API_KEY=sk-ant-...
export SENTRY_MCP_URL=... LOKI_MCP_URL=... DATA_EXPLORER_MCP_URL=... STORAGE_SERVICE_MCP_URL=...
scripts/deploy-managed-agent.sh loki-incident-watcher
```

## Cost visibility

`scripts/agent_costs.py <jobs.jsonl>` summarizes per-agent / per-week cost + turns from
the orchestrator's job log — the lightweight companion to the `ai-engineering-coach`
dashboard (point that extension at the orchestrator's Claude session logs for the rich view).
