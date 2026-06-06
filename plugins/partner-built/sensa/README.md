# sensa-connectors

Sensa-built MCP data connectors for the marketplace: `data-explorer` (Neo4j knowledge graph +
InfluxDB time-series) and `storage-service` (the unity data-access proxy). See
[CONNECTORS.md](CONNECTORS.md) for endpoints, env vars, and auth.

Install alongside any vertical/agent that needs live platform data (e.g. the M3
`incident-responder`). Agents should use these **read-only**; platform writes require explicit
human approval.
