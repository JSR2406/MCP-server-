from fastmcp import FastMCP
import httpx
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from googleapiclient.discovery import build
import logging
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP(name="Extended Multi-Service MCP Server")

# GITHUB TOOLS
@mcp.tool()
async def github_create_issue(repo: str, title: str, body: str) -> str:
    """Create a GitHub issue."""
    try:
        headers = {
            "Authorization": f"token {config.GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json"
        }
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{config.GITHUB_API_URL}/repos/{repo}/issues",
                headers=headers,
                json={"title": title, "body": body}
            )
            response.raise_for_status()
            issue = response.json()
            return f"✅ Created issue: {issue['html_url']}"
    except Exception as e:
        return f"❌ Error: {str(e)}"

# EMAIL TOOLS
@mcp.tool()
def send_email(to_email: str, subject: str, body: str) -> str:
    """Send an email via SMTP."""
    try:
        msg = MIMEMultipart()
        msg['From'] = config.EMAIL_ADDRESS
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        
        with smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT) as server:
            server.starttls()
            server.login(config.EMAIL_ADDRESS, config.EMAIL_PASSWORD)
            server.sendmail(config.EMAIL_ADDRESS, to_email, msg.as_string())
        
        return f"✅ Email sent to {to_email}"
    except Exception as e:
        return f"❌ Error: {str(e)}"

# YOUTUBE TOOLS
@mcp.tool()
def youtube_search(query: str, max_results: int = 5) -> str:
    """Search YouTube videos."""
    try:
        youtube = build('youtube', 'v3', developerKey=config.YOUTUBE_API_KEY)
        request = youtube.search().list(
            q=query, part='snippet', type='video', maxResults=max_results
        )
        response = request.execute()
        
        result = [f"🎥 YouTube Search: '{query}'\n\n"]
        for item in response['items']:
            video_id = item['id']['videoId']
            title = item['snippet']['title']
            result.append(f"📹 {title}\n   https://youtube.com/watch?v={video_id}\n\n")
        
        return "".join(result)
    except Exception as e:
        return f"❌ Error: {str(e)}"

if __name__ == "__main__":
    try:
        config.validate()
    except ValueError as e:
        logger.warning(f"Config warning: {e}")
    
    mcp.run()
