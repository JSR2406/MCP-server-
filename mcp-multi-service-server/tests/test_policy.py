"""Offline synthetic tests; provider transports and MCP registration are faked."""
import asyncio
import importlib
import json
import os
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

# Only the registration decorator is stubbed. Real wrapper and policy code run
# below with synthetic inputs; no MCP host or external account is contacted.
fake_mcp = types.ModuleType("mcp.server.fastmcp")

class FakeMCP:
    def __init__(self, name):
        self.name = name
        self.tools = {}
    def tool(self):
        def register(fn):
            self.tools[fn.__name__] = fn
            return fn
        return register

fake_mcp.FastMCP = FakeMCP
sys.modules["mcp.server.fastmcp"] = fake_mcp
from servers import policy, email_server, github_server, multi_service_extended, vscode_server, youtube_server


class SafetyTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_default_deny_all_reads(self):
        with patch.object(policy.httpx, "Client", side_effect=AssertionError("network")) as client, \
             patch.object(policy.httpx, "AsyncClient", side_effect=AssertionError("network")) as async_client:
            self.assertEqual(policy.youtube_search("test"), policy.DENIED)
            self.assertEqual(policy.youtube_details("abcdefghijk"), policy.DENIED)
            self.assertEqual(asyncio.run(policy.github_issues("owner/repo")), policy.DENIED)
            self.assertEqual(policy.workspace_read("README.md"), policy.DENIED)
            self.assertEqual(policy.workspace_list(), policy.DENIED)
            self.assertEqual(policy.list_tasks(), policy.DENIED)
            client.assert_not_called()
            async_client.assert_not_called()

    def test_mutations_and_replay_always_denied(self):
        os.environ.update({"GITHUB_TOKEN": "fake", "EMAIL_PASSWORD": "fake",
                           "MCP_ENABLE_GITHUB_WRITE": "1", "MCP_ENABLE_EMAIL_WRITE": "1"})
        for _ in range(2):
            self.assertEqual(email_server.send_email("x@example.invalid", "x", "x"), policy.MUTATIONS_DISABLED)
            self.assertEqual(email_server.test_smtp_connection(), policy.DENIED)
            self.assertEqual(asyncio.run(github_server.create_github_issue("o/r", "x", "x")), policy.MUTATIONS_DISABLED)
            self.assertEqual(asyncio.run(multi_service_extended.github_create_issue("o/r", "x", "x")), policy.MUTATIONS_DISABLED)
            self.assertEqual(multi_service_extended.send_email("x@example.invalid", "x", "x"), policy.MUTATIONS_DISABLED)
            self.assertEqual(multi_service_extended.initialize_database(), policy.MUTATIONS_DISABLED)
            self.assertEqual(multi_service_extended.db_create_task("x"), policy.MUTATIONS_DISABLED)
            self.assertEqual(multi_service_extended.db_update_task(1, "completed"), policy.MUTATIONS_DISABLED)
            self.assertEqual(multi_service_extended.db_query("SELECT 1"), policy.DENIED)

    def test_github_inputs_and_scope_before_transport(self):
        os.environ.update({"MCP_ENABLE_GITHUB_READ": "1", "MCP_GITHUB_ALLOWED_REPOS": "owner/repo", "GITHUB_TOKEN": "fake"})
        with patch.object(policy.httpx, "AsyncClient") as client:
            for repo, state, limit in [("other/repo", "open", 1), ("owner/../repo", "open", 1),
                                       ("owner/%2F", "open", 1), ("owner/repo", "bad", 1),
                                       ("owner/repo", "open", 0), ("owner/repo", "open", 51),
                                       ("owner/repo", "open", True)]:
                self.assertEqual(asyncio.run(policy.github_issues(repo, state, limit)), policy.DENIED)
            client.assert_not_called()

    def test_github_allowed_get_and_bounded_response(self):
        os.environ.update({"MCP_ENABLE_GITHUB_READ": "1", "MCP_GITHUB_ALLOWED_REPOS": "owner/repo", "GITHUB_TOKEN": "fake"})
        actual = httpx.AsyncClient
        requests = []
        def handler(req):
            requests.append(req)
            return httpx.Response(200, json=[{"number": 1, "title": "fixture", "state": "open", "html_url": "https://example.invalid/1"}])
        with patch.object(policy.httpx, "AsyncClient", side_effect=lambda **kw: actual(transport=httpx.MockTransport(handler), **kw)):
            data = json.loads(asyncio.run(policy.github_issues("owner/repo", limit=1)))
        self.assertEqual(data[0]["title"], "fixture")
        self.assertEqual(requests[0].method, "GET")
        self.assertEqual(requests[0].url.host, "api.github.com")
        self.assertEqual(requests[0].url.params["per_page"], "1")
        self.assertNotIn("fake", json.dumps(data))
        def oversized(req):
            return httpx.Response(200, content=b"x" * (policy.MAX_HTTP_BYTES + 1))
        with patch.object(policy.httpx, "AsyncClient", side_effect=lambda **kw: actual(transport=httpx.MockTransport(oversized), **kw)):
            self.assertEqual(asyncio.run(policy.github_issues("owner/repo")), policy.DENIED)

    def test_youtube_validation_and_mock_get(self):
        os.environ.update({"MCP_ENABLE_YOUTUBE_READ": "1", "YOUTUBE_API_KEY": "synthetic"})
        with patch.object(policy.httpx, "Client") as client:
            for q, n, order in [("", 1, "relevance"), ("x" * 201, 1, "relevance"),
                                ("x", 0, "date"), ("x", 26, "date"), ("x", 1, "invalid")]:
                self.assertEqual(policy.youtube_search(q, n, order), policy.DENIED)
            self.assertEqual(policy.youtube_details("bad,id"), policy.DENIED)
            client.assert_not_called()
        actual = httpx.Client
        calls = []
        def handler(req):
            calls.append(req)
            return httpx.Response(200, json={"items": [{"id":{"videoId":"abcdefghijk"},
                "snippet":{"title":"fixture","channelTitle":"channel"}}]})
        with patch.object(policy.httpx, "Client", side_effect=lambda **kw: actual(transport=httpx.MockTransport(handler), **kw)):
            self.assertEqual(json.loads(policy.youtube_search("example", 1))[0]["title"], "fixture")
        self.assertEqual(calls[0].url.host, "www.googleapis.com")
        self.assertEqual(calls[0].method, "GET")

    def test_database_uses_readonly_bounded_fixed_query(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.db"
            with sqlite3.connect(path) as conn:
                conn.execute("CREATE TABLE tasks(id INTEGER, title TEXT, description TEXT, status TEXT, created_at TEXT)")
                conn.executemany("INSERT INTO tasks VALUES (?, ?, ?, ?, ?)",
                                 [(i, "entry", "placeholder", "pending", "2026-01-01") for i in range(80)])
                conn.execute("CREATE TABLE confidential(info TEXT)")
                conn.execute("INSERT INTO confidential VALUES ('synthetic-secret')")
            before = path.read_bytes()
            os.environ.update({"MCP_ENABLE_DATABASE_READ": "1", "DATABASE_PATH": str(path)})
            result = json.loads(policy.list_tasks("pending"))
            self.assertEqual(len(result), 50)
            self.assertNotIn("synthetic-secret", json.dumps(result))
            self.assertEqual(policy.list_tasks("pending' OR 1=1"), policy.DENIED)
            self.assertEqual(multi_service_extended.db_query("SELECT * FROM confidential"), policy.DENIED)
            self.assertEqual(path.read_bytes(), before)

    def test_missing_database_is_not_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "missing.db"
            os.environ.update({"MCP_ENABLE_DATABASE_READ": "1", "DATABASE_PATH": str(path)})
            self.assertEqual(policy.list_tasks(), policy.DENIED)
            self.assertFalse(path.exists())

    @unittest.skipUnless(os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"), "requires POSIX secure descriptors")
    def test_workspace_only_exact_small_regular_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"; root.mkdir()
            outside = Path(tmp) / "outside.txt"; outside.write_text("synthetic outside")
            (root / "allowed.md").write_text("fixture")
            (root / "other.md").write_text("not authorized")
            (root / ".env").write_text("synthetic hidden")
            (root / "large.txt").write_text("x" * (policy.MAX_OUTPUT_BYTES + 1))
            (root / "link.txt").symlink_to(outside)
            (root / "folder").symlink_to(Path(tmp), target_is_directory=True)
            os.link(outside, root / "hard.txt")
            os.environ.update({"MCP_ENABLE_WORKSPACE_READ": "1", "VSCODE_WORKSPACE_PATH": str(root),
                               "MCP_WORKSPACE_ALLOWED_FILES": "allowed.md,.env,large.txt,link.txt,folder/outside.txt,hard.txt,../outside.txt"})
            self.assertEqual(json.loads(policy.workspace_list()), ["allowed.md"])
            self.assertEqual(policy.workspace_read("allowed.md"), "fixture")
            for bad in ["../outside.txt", str(outside), ".env", "link.txt", "folder/outside.txt", "hard.txt", "large.txt", "other.md"]:
                result = policy.workspace_read(bad)
                self.assertIn(result, (policy.DENIED, policy.FAILED))
            self.assertEqual(policy.workspace_list(max_depth=99), policy.DENIED)

    def test_legacy_launcher_cannot_register_unprotected_tools(self):
        import runpy
        legacy = runpy.run_path(str(Path(__file__).resolve().parents[1] / "servers" / "multi_service_extended.backup.py"))
        self.assertIs(legacy["mcp"], multi_service_extended.mcp)


if __name__ == "__main__":
    unittest.main()
