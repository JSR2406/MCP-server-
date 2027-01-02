"""Local stdio MCP adapter; default-deny capability policy."""
from mcp.server.fastmcp import FastMCP
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from servers import policy

mcp = FastMCP(name="GitHub MCP Server")

@mcp.tool()
async def create_github_issue(repo: str, title: str, body: str, labels: str = "") -> str:
    """Unavailable: repository writes require a trusted approval workflow."""
    return policy.MUTATIONS_DISABLED

@mcp.tool()
async def list_github_issues(repo: str, state: str = "open", limit: int = 10) -> str:
    """Read issues from an explicitly approved repository; maximum 50."""
    return await policy.github_issues(repo, state, limit)

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    # Never bind an HTTP transport or shared network listener in this prototype.
    mcp.run(transport="stdio")
