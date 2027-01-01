# Multi-Service MCP Server

A Python Model Context Protocol (MCP) experiment that exposes service adapters to compatible AI clients. The implementation lives in the nested server project.

`Python` · `FastMCP` · `HTTPX` · `Async I/O` · `OAuth integrations`

## Engineering map

| Path | Purpose |
| --- | --- |
| [`mcp-multi-service-server/README.md`](mcp-multi-service-server/README.md) | Original setup, service capabilities and client integration |
| [`mcp-multi-service-server/servers/`](mcp-multi-service-server/servers) | MCP server implementation |
| [`mcp-multi-service-server/config/`](mcp-multi-service-server/config) | Configuration |
| [`mcp-multi-service-server/requirements.txt`](mcp-multi-service-server/requirements.txt) | Pinned Python dependencies |

## Run locally

```bash
cd mcp-multi-service-server
python -m venv venv
# Activate the virtual environment and configure only the credentials you need.
python -m pip install -r requirements.txt
python servers/multi_service_extended.py
```

Follow the [nested README](mcp-multi-service-server/README.md) to configure the desired MCP host. All adapters now fail closed by default; explicitly scoped reads require operator configuration, while mutation tools and SMTP are disabled. The legacy launcher shares this policy. Use disposable data and least-privilege credentials. The prototype is local stdio only, not a multi-tenant authenticated service. See the nested README for scope configuration and offline tests.

## Contributing

Review the implementation before proposing changes. Keep changes scoped to individual service adapters, typed tool inputs and error handling, include a reproducible example or validation step, and submit a pull request against the default branch. Never commit credentials or real user data.
