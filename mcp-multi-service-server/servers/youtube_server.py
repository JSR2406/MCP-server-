"""Local stdio MCP adapter; default-deny capability policy."""
from mcp.server.fastmcp import FastMCP
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from servers import policy

mcp = FastMCP(name="YouTube MCP Server")

@mcp.tool()
def search_youtube_videos(query: str, max_results: int = 10, order: str = "relevance") -> str:
    """Search public video metadata, max 25 results, if operator enabled."""
    return policy.youtube_search(query, max_results, order)

@mcp.tool()
def get_video_details(video_id: str) -> str:
    """Return bounded public metadata for one video ID, if enabled."""
    return policy.youtube_details(video_id)

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    # Never bind an HTTP transport or shared network listener in this prototype.
    mcp.run(transport="stdio")
