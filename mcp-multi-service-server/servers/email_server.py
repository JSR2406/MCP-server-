"""Local stdio MCP adapter; default-deny capability policy."""
from mcp.server.fastmcp import FastMCP
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from servers import policy

mcp = FastMCP(name="Email MCP Server")

@mcp.tool()
def send_email(to_email: str, subject: str, body: str, cc: str = "", bcc: str = "", html: bool = False) -> str:
    """Unavailable: no outbound messaging is authorized by this server."""
    return policy.MUTATIONS_DISABLED

@mcp.tool()
def test_smtp_connection() -> str:
    """Unavailable: this server never authenticates to SMTP."""
    return policy.DENIED

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    # Never bind an HTTP transport or shared network listener in this prototype.
    mcp.run(transport="stdio")
