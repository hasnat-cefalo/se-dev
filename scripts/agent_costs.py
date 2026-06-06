#!/usr/bin/env python3
"""
Summarize agent run costs from the orchestrator's job log.

The jira-claude-orchestrator (the runtime) persists one JSON object per run. Point
this at that log (JSONL) to get a per-agent / per-ISO-week cost + turn summary —
the lightweight companion to the ai-engineering-coach dashboard.

Expected record shape (extra keys ignored):
  {"ts": "2026-06-07T10:00:00Z", "agent": "ticket-shipper", "repo": "unity-api",
   "cost_usd": 0.42, "num_turns": 7, "status": "pr_opened"}

Usage: scripts/agent_costs.py <jobs.jsonl>   (or '-' for stdin)
"""
from __future__ import annotations

import contextlib
import json
import sys
from collections import defaultdict
from pathlib import Path


def iso_week(ts: str) -> str:
    # ts like 2026-06-07T...; derive ISO year-week without external deps.
    from datetime import date

    y, m, d = (int(x) for x in ts[:10].split("-"))
    iy, iw, _ = date(y, m, d).isocalendar()
    return f"{iy}-W{iw:02d}"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    text = sys.stdin.read() if sys.argv[1] == "-" else Path(sys.argv[1]).read_text()
    by_agent: dict[str, list[float]] = defaultdict(list)
    by_week: dict[str, float] = defaultdict(float)
    turns: dict[str, list[int]] = defaultdict(list)
    n = 0
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        agent = r.get("agent", "?")
        try:
            cost = float(r.get("cost_usd", 0) or 0)
        except (TypeError, ValueError):
            cost = 0.0
        try:
            n_turns = int(r.get("num_turns", 0) or 0)
        except (TypeError, ValueError):
            n_turns = 0
        by_agent[agent].append(cost)
        turns[agent].append(n_turns)
        if r.get("ts"):
            with contextlib.suppress(TypeError, ValueError, IndexError):
                by_week[iso_week(r["ts"])] += cost  # skip malformed timestamps
        n += 1

    if not n:
        print("no records found.", file=sys.stderr)
        return 1

    print(f"{n} run(s)\n")
    print(f"{'agent':24s} {'runs':>5s} {'total$':>9s} {'avg$':>7s} {'avg turns':>9s}")
    print("-" * 58)
    for agent in sorted(by_agent, key=lambda a: -sum(by_agent[a])):
        costs = by_agent[agent]
        avg_t = sum(turns[agent]) / len(turns[agent]) if turns[agent] else 0
        avg_c = sum(costs) / len(costs) if costs else 0
        print(f"{agent:24s} {len(costs):5d} {sum(costs):9.2f} "
              f"{avg_c:7.3f} {avg_t:9.1f}")
    print(f"\n{'week':10s} {'total$':>9s}")
    print("-" * 20)
    for week in sorted(by_week):
        print(f"{week:10s} {by_week[week]:9.2f}")
    print(f"\ngrand total: ${sum(sum(v) for v in by_agent.values()):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
