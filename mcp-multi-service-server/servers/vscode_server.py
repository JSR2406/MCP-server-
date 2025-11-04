from fastmcp import FastMCP
import os
import logging
from pathlib import Path
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP(name="VS Code MCP Server")

@mcp.tool()
def list_workspace_files(extension: str = "", max_depth: int = 3) -> str:
    """List files in VS Code workspace."""
    try:
        workspace_path = Path(config.VSCODE_WORKSPACE_PATH)
        
        if not workspace_path.exists():
            return f"❌ Workspace path not found: {config.VSCODE_WORKSPACE_PATH}"
        
        files = []
        
        def scan_directory(path, current_depth=0):
            if current_depth > max_depth:
                return
            
            try:
                for item in path.iterdir():
                    if item.is_file():
                        if not extension or item.suffix == extension:
                            relative_path = item.relative_to(workspace_path)
                            files.append(str(relative_path))
                    elif item.is_dir() and not item.name.startswith('.'):
                        scan_directory(item, current_depth + 1)
            except PermissionError:
                pass
        
        scan_directory(workspace_path)
        
        if not files:
            return f"No files found"
        
        result = [f"📁 Workspace Files ({len(files)} found):\n\n"]
        for file_path in sorted(files)[:50]:
            result.append(f"  📄 {file_path}\n")
        
        if len(files) > 50:
            result.append(f"\n... and {len(files) - 50} more files")
        
        return "".join(result)
        
    except Exception as e:
        logger.error(f"File listing error: {e}")
        return f"❌ Error listing files: {str(e)}"

@mcp.tool()
def read_file_content(file_path: str) -> str:
    """Read content of a file in the workspace."""
    try:
        full_path = Path(config.VSCODE_WORKSPACE_PATH) / file_path
        
        if not full_path.exists():
            return f"❌ File not found: {file_path}"
        
        with open(full_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return f"📄 Content of {file_path}:\n\n{content}"
        
    except Exception as e:
        logger.error(f"File read error: {e}")
        return f"❌ Error reading file: {str(e)}"

if __name__ == "__main__":
    mcp.run()
