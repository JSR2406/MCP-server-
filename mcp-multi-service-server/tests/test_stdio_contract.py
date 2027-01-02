"""Actual stdio protocol discover/call against local synthetic read-only data."""
import asyncio
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from servers import policy

ROOT=Path(__file__).resolve().parents[1]

def tool_text(result):
    if getattr(result,"isError",False):
        raise AssertionError("MCP tool returned a protocol error")
    return "".join(item.text for item in result.content if getattr(item,"type",None)=="text")

class StdioContracts(unittest.IsolatedAsyncioTestCase):
    async def test_bounded_read_and_mutation_denials_over_real_stdio(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"fixture.sqlite3"
            with sqlite3.connect(path) as c:
                c.execute("CREATE TABLE tasks(id INTEGER,title TEXT,description TEXT,status TEXT,created_at TEXT)")
                c.execute("INSERT INTO tasks VALUES(1,'synthetic task','fixture','pending','2026-01-01')")
                c.execute("CREATE TABLE unrelated(content TEXT)")
                c.execute("INSERT INTO unrelated VALUES('synthetic private fixture')")
            original=path.read_bytes()
            env={k:v for k,v in os.environ.items() if k in ("PATH","SYSTEMROOT","WINDIR","TMP","TEMP","HOME","USERPROFILE")}
            env.update({"MCP_ENABLE_DATABASE_READ":"1","DATABASE_PATH":str(path),
                        "MCP_ENABLE_GITHUB_READ":"0","MCP_ENABLE_YOUTUBE_READ":"0",
                        "MCP_ENABLE_WORKSPACE_READ":"0"})
            params=StdioServerParameters(command=sys.executable,args=[str(ROOT/"servers"/"multi_service_extended.py")],env=env)
            async with asyncio.timeout(30):
                async with stdio_client(params) as (read,write):
                    async with ClientSession(read,write) as client:
                        await client.initialize()
                        discovered={item.name for item in (await client.list_tools()).tools}
                        self.assertTrue({"db_list_tasks","db_query","db_create_task","send_email","youtube_search"}.issubset(discovered))
                        data=json.loads(tool_text(await client.call_tool("db_list_tasks",arguments={"status":"pending"})))
                        self.assertEqual(len(data),1)
                        self.assertEqual(data[0]["title"],"synthetic task")
                        self.assertNotIn("synthetic private fixture",json.dumps(data))
                        self.assertEqual(tool_text(await client.call_tool("db_query",arguments={"sql_query":"SELECT * FROM unrelated"})),policy.DENIED)
                        self.assertEqual(tool_text(await client.call_tool("db_create_task",arguments={"title":"fixture mutation"})),policy.MUTATIONS_DISABLED)
                        self.assertEqual(tool_text(await client.call_tool("send_email",arguments={"to_email":"fixture@example.invalid","subject":"fixture","body":"fixture"})),policy.MUTATIONS_DISABLED)
                        self.assertEqual(tool_text(await client.call_tool("youtube_search",arguments={"query":"fixture"})),policy.DENIED)
            self.assertEqual(path.read_bytes(),original)

if __name__=="__main__":
    unittest.main()
