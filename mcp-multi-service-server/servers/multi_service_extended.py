"""Local stdio MCP adapter; default-deny capability policy."""
from mcp.server.fastmcp import FastMCP
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from servers import policy

mcp = FastMCP(name="Extended Multi-Service MCP Server")

@mcp.tool()
def initialize_database() -> str:
    """Unavailable: server does not create or modify databases."""
    return policy.MUTATIONS_DISABLED

@mcp.tool()
def db_create_task(title: str, description: str = "") -> str:
    """Unavailable: task creation requires a trusted approval workflow."""
    return policy.MUTATIONS_DISABLED

@mcp.tool()
def db_list_tasks(status: str = "all") -> str:
    """Read at most 50 tasks from the operator-approved database."""
    return policy.list_tasks(status)

@mcp.tool()
def db_update_task(task_id: int, status: str) -> str:
    """Unavailable: task updates require a trusted approval workflow."""
    return policy.MUTATIONS_DISABLED

@mcp.tool()
def db_query(sql_query: str) -> str:
    """Unavailable: arbitrary SQL is not exposed; use db_list_tasks."""
    return policy.DENIED

@mcp.tool()
async def github_create_issue(repo: str, title: str, body: str) -> str:
    """Unavailable: repository writes require a trusted approval workflow."""
    return policy.MUTATIONS_DISABLED

@mcp.tool()
def send_email(to_email: str, subject: str, body: str) -> str:
    """Unavailable: sending messages requires a trusted approval workflow."""
    return policy.MUTATIONS_DISABLED

@mcp.tool()
def youtube_search(query: str, max_results: int = 5) -> str:
    """Search publicly indexed video metadata if enabled by the operator."""
    return policy.youtube_search(query, max_results)

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    # Never bind an HTTP transport or shared network listener in this prototype.
    mcp.run(transport="stdio")
