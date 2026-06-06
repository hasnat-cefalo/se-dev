# Sensa MCP connectors

Internally-built MCP servers that give Claude read access to Sensa platform data. Both are
self-hosted (localhost in dev, AKS behind IAM in prod), so URLs come from env vars — never
commit real endpoints or tokens.

| Connector | Server | Backs onto | Typical use |
|-----------|--------|------------|-------------|
| `data-explorer` | the `data-explorer` FastAPI MCP server (`app/mcp/server.py`) | Neo4j knowledge graph (Category→Context→Asset→Signal) + InfluxDB 3.x time-series | discover assets/signals, query telemetry, trace signal lineage |
| `storage-service` | the unity `storage-service` data-access proxy | Neo4j / PostgreSQL / InfluxDB / Azure Blob (JWT tenant-scoped, audited) | typed, tenant-isolated reads across backends |

## Configuration (env vars)

| Var | Purpose |
|-----|---------|
| `DATA_EXPLORER_MCP_URL` | data-explorer MCP endpoint (e.g. `http://localhost:8000/mcp` in dev) |
| `STORAGE_SERVICE_MCP_URL` | storage-service MCP endpoint |

Both servers enforce JWT tenant isolation; supply credentials via the environment, not in
`.mcp.json`. Prefer **read-only** usage from agents — writes to platform data are gated behind
explicit human/CS approval (see the repo `CLAUDE.md` safety model).
