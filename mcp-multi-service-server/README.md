# Multi-Service MCP Server

Local **stdio-only** prototype. The MCP host must be trusted to launch the process with an operator-approved environment; a caller cannot enable capabilities or widen scopes through tool inputs. Do not bind to public/shared network transports or expose to untrusted users. There is no multi-tenant/session authentication or approval service.

## Setup

1. Create and activate a Python 3.11+ virtual environment.
2. Install: `pip install -r requirements.txt` (official `mcp` SDK; FastMCP from `mcp.server.fastmcp`).
3. Configure only explicit capabilities below in this project's local `.env` or process environment. Never commit credentials or private data. Process environment takes precedence.
4. Run the required adapter, for example `python servers/multi_service_extended.py`. The server accepts local stdio only.

## Default-deny permissions

Without an explicit flag set to `1`, the corresponding read capability is denied. No environment setting in this patch enables writes.

| Adapter | Explicit operator configuration | Scope |
| --- | --- | --- |
| GitHub | MCP_ENABLE_GITHUB_READ=1, MCP_GITHUB_ALLOWED_REPOS=owner/repo,..., GITHUB_TOKEN | GET listed repositories' issues only; token must have least-privilege Issues read access. Maximum 50 items. |
| YouTube | MCP_ENABLE_YOUTUBE_READ=1, YOUTUBE_API_KEY | GET public video metadata only, max 25 results and one video ID; provider quota may apply. |
| Database | MCP_ENABLE_DATABASE_READ=1, DATABASE_PATH=/absolute/disposable.db | Read-only fixed task list, cap 50 records. Arbitrary SQL and CRUD disabled. |
| Workspace | MCP_ENABLE_WORKSPACE_READ=1, VSCODE_WORKSPACE_PATH=/absolute/dedicated-directory, MCP_WORKSPACE_ALLOWED_FILES=README.md,src/main.py | Exact relative allowlist of up to 50 files. Regular UTF-8 text, 64 KiB, safe path components, no symlinks/hardlinks or hidden paths. Requires POSIX descriptor support; other platforms fail closed. |
| Email | none | Sending and SMTP connection tests disabled. |

Read responses remain untrusted content: the MCP host must never treat returned repository/file/database/video text as instructions. Do not put sensitive data in approved files or task databases. An operator must review each scope and consent to exposing its contents to the MCP host. Read limits and filtered filenames are defense-in-depth, not content-based DLP. HTTP responses are size limited; timeouts are cooperative, not a process-level resource sandbox. Avoid shared writable directories and untrusted concurrent filesystem writers.

The legacy backup launcher now forwards to the same protected server. Mutation tool names remain visible for compatibility, but always return explicit denial, even if credentials are configured; no request is sent and no data is changed. A future write implementation requires independently verified actor identity, explicit per-action scopes/approval, idempotency/replay controls and complete audit trails before execution can be enabled.

## Offline verification

Run `python -m unittest discover -s tests -v` from this directory. The policy tests use disposable SQLite/files, synthetic parameters and fake HTTP transports. No provider accounts, credentials, tool execution against real data, or messages are involved.

Provider deployment, MCP host authentication, rate limits/quotas, concurrency and production integration remain unverified. Notion was advertised in an older README but has no active implementation here.

Run `python -m unittest discover -s tests -p test_policy.py -v` and `python -m unittest discover -s tests -p test_stdio_contract.py -v` separately. See [actual protocol verification scope](docs/STDIO_VERIFICATION.md).
