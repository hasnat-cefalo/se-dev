#!/usr/bin/env bash
# Dry-run every managed-agent cookbook and assert the resolved POST /v1/agents
# bodies are well-formed: valid JSON, depth-1 (subagents have no callable_agents),
# non-empty system prompts, and no output_schema leaked into a posted body.
# Surfaces both deploy errors and validation errors. Requires: jq, python3+pyyaml.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ERRF="$(mktemp)"; trap 'rm -f "$ERRF"' EXIT
fail=0

validate() {
  python3 -c "
import json, sys
bodies = json.load(sys.stdin)
errs = []
for i, x in enumerate(bodies):
    if not x.get('system'):
        errs.append(f\"{x.get('name')}: empty system\")
    if i < len(bodies) - 1 and x.get('callable_agents'):
        errs.append(f\"{x.get('name')}: depth>1 (subagent has callable_agents)\")
if 'output_schema' in json.dumps(bodies):
    errs.append('output_schema leaked into a posted body')
if errs:
    for e in errs: print(f'      {e}', file=sys.stderr)
    sys.exit(1)
print(f'  ok {sys.argv[1]:24s} {len(bodies)} bodies')
" "$1"
}

for d in "$ROOT"/managed-agent-cookbooks/*/; do
  [[ -d "$d" ]] || continue
  slug=$(basename "$d")
  if ! out=$(bash "$ROOT/scripts/deploy-managed-agent.sh" "$slug" --dry-run 2>"$ERRF"); then
    echo "  FAIL $slug (deploy --dry-run errored):" >&2; sed 's/^/      /' "$ERRF" >&2; fail=1; continue
  fi
  if ! printf '%s\n' "$out" | tail -n +2 | validate "$slug"; then
    echo "  FAIL $slug (validation)" >&2; fail=1
  fi
done
[[ $fail -eq 0 ]] && echo "all cookbooks dry-run clean."
exit $fail
