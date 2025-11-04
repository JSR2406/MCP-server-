from fastmcp import FastMCP
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import logging
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP(name="YouTube MCP Server")

def get_youtube_client():
    return build('youtube', 'v3', developerKey=config.YOUTUBE_API_KEY)

@mcp.tool()
def search_youtube_videos(
    query: str,
    max_results: int = 10,
    order: str = "relevance"
) -> str:
    """Search for YouTube videos.
    
    Args:
        query: Search query
        max_results: Maximum results to return (1-50, default: 10)
        order: Sort order - 'relevance', 'date', 'rating', 'viewCount'
    
    Returns:
        Formatted list of videos
    """
    try:
        youtube = get_youtube_client()
        
        request = youtube.search().list(
            q=query,
            part='snippet',
            type='video',
            maxResults=min(max_results, 50),
            order=order
        )
        response = request.execute()
        
        if not response.get('items'):
            return f"No videos found for '{query}'"
        
        result = [f"🎥 Search results for '{query}':\n\n"]
        
        for item in response['items']:
            video_id = item['id']['videoId']
            title = item['snippet']['title']
            channel = item['snippet']['channelTitle']
            
            result.append(
                f"📹 {title}\n"
                f"   Channel: {channel}\n"
                f"   URL: https://youtube.com/watch?v={video_id}\n\n"
            )
        
        return "".join(result)
        
    except HttpError as e:
        logger.error(f"YouTube API error: {e}")
        return f"❌ Error searching videos: {str(e)}"

@mcp.tool()
def get_video_details(video_id: str) -> str:
    """Get detailed information about a YouTube video."""
    try:
        youtube = get_youtube_client()
        
        request = youtube.videos().list(
            part='snippet,statistics',
            id=video_id
        )
        response = request.execute()
        
        if not response.get('items'):
            return f"❌ Video not found: {video_id}"
        
        video = response['items'][0]
        snippet = video['snippet']
        stats = video['statistics']
        
        result = [
            f"🎥 Video Details:\n\n",
            f"Title: {snippet['title']}\n",
            f"Channel: {snippet['channelTitle']}\n",
            f"Views: {stats.get('viewCount', 'N/A')}\n",
            f"Likes: {stats.get('likeCount', 'N/A')}\n",
            f"URL: https://youtube.com/watch?v={video_id}\n"
        ]
        
        return "".join(result)
        
    except HttpError as e:
        logger.error(f"YouTube API error: {e}")
        return f"❌ Error getting video details: {str(e)}"

if __name__ == "__main__":
    config.validate()
    mcp.run()
