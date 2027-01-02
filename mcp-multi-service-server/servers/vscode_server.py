"""Local stdio MCP adapter; default-deny capability policy."""
from mcp.server.fastmcp import FastMCP
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from servers import policy

mcp = FastMCP(name="VS Code MCP Server")

@mcp.tool()
def list_workspace_files(extension: str = "", max_depth: int = 3) -> str:
    """List operator-allowed regular files only; no recursive filesystem scan."""
    return policy.workspace_list(extension, max_depth)

@mcp.tool()
def read_file_content(file_path: str) -> str:
    """Read one explicitly allowed relative UTF-8 file, at most 64 KiB."""
    return policy.workspace_read(file_path)

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    # Never bind an HTTP transport or shared network listener in this prototype.
    mcp.run(transport="stdio")
