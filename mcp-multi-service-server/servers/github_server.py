from fastmcp import FastMCP
import httpx
import logging
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP(name="GitHub MCP Server")

@mcp.tool()
async def create_github_issue(
    repo: str,
    title: str,
    body: str,
    labels: str = ""
) -> str:
    """Create a new GitHub issue in a repository.
    
    Args:
        repo: Repository name (e.g., 'username/repo-name')
        title: Issue title
        body: Issue description
        labels: Comma-separated labels (optional)
    
    Returns:
        URL of the created issue
    """
    try:
        headers = {
            "Authorization": f"token {config.GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json"
        }
        
        payload = {
            "title": title,
            "body": body
        }
        
        if labels:
            payload["labels"] = [l.strip() for l in labels.split(",")]
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{config.GITHUB_API_URL}/repos/{repo}/issues",
                headers=headers,
                json=payload,
                timeout=30.0
            )
            response.raise_for_status()
            
            issue_data = response.json()
            logger.info(f"Created issue #{issue_data['number']} in {repo}")
            return f"✅ Created issue #{issue_data['number']}: {issue_data['html_url']}"
            
    except httpx.HTTPError as e:
        logger.error(f"GitHub API error: {e}")
        return f"❌ Error creating issue: {str(e)}"

@mcp.tool()
async def list_github_issues(
    repo: str,
    state: str = "open",
    limit: int = 10
) -> str:
    """List issues from a GitHub repository.
    
    Args:
        repo: Repository name (e.g., 'username/repo-name')
        state: Issue state - 'open', 'closed', or 'all' (default: 'open')
        limit: Maximum number of issues to return (default: 10)
    
    Returns:
        Formatted list of issues
    """
    try:
        headers = {
            "Authorization": f"token {config.GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json"
        }
        
        params = {
            "state": state,
            "per_page": limit
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{config.GITHUB_API_URL}/repos/{repo}/issues",
                headers=headers,
                params=params,
                timeout=30.0
            )
            response.raise_for_status()
            
            issues = response.json()
            
            if not issues:
                return f"No {state} issues found in {repo}"
            
            result = [f"📋 Issues in {repo} ({state}):\n"]
            for issue in issues:
                result.append(
                    f"  #{issue['number']}: {issue['title']}\n"
                    f"    URL: {issue['html_url']}\n"
                    f"    State: {issue['state']}\n"
                )
            
            return "".join(result)
            
    except httpx.HTTPError as e:
        logger.error(f"GitHub API error: {e}")
        return f"❌ Error fetching issues: {str(e)}"

if __name__ == "__main__":
    config.validate()
    mcp.run()
