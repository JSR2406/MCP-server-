# MCP transport verification checkpoint

Stacked on PR #2 (default-deny local MCP). Source confirmed `servers/policy.py` authorizes operator-scoped bounded read adapters and denies mutation operations; `servers/multi_service_extended.py` exposes a single local stdio server. Existing test_policy.py mocks only registration, so it cannot establish protocol interoperability.

New `tests/test_stdio_contract.py` starts the genuine installed FastMCP server as a local subprocess via official MCP SDK client; initializes, discovers tool names, reads one synthetic pending task from a disposable SQLite file, refuses arbitrary SQL, database task creation, SMTP action and disabled YouTube requests, checks original file bytes. No external provider credentials, network tool activation, real workspace or account requests. Explicit synthetic .invalid destination is handled only by the local denial adapter, never sent.

Validation: source syntax checked; actual pinned FastMCP dependency installation and stdio execution requested via GitHub Actions. Exact CI result must be checked, not assumed. Existing dependency versions preserved; install resolver and full dependency audit, authenticated network transport, Windows descriptor policy, independently authorized external read scopes and production deployment remain pending. No merge/deploy.
