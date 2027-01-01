"""Legacy launcher: uses the same policy-enforced server, not old tools."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from servers.multi_service_extended import mcp

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    mcp.run(transport="stdio")
