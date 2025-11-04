import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration settings for MCP server"""
    
    # GitHub Settings
    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
    GITHUB_OWNER = os.getenv("GITHUB_OWNER", "")
    GITHUB_API_URL = "https://api.github.com"
    
    # Notion Settings
    NOTION_TOKEN = os.getenv("NOTION_TOKEN", "")
    NOTION_VERSION = os.getenv("NOTION_VERSION", "2022-06-28")
    NOTION_API_URL = "https://api.notion.com/v1"
    
    # Database Settings
    DATABASE_PATH = os.getenv("DATABASE_PATH", "./data/app_database.db")
    
    # Email Settings
    EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")
    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    
    # YouTube Settings
    YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
    
    # VS Code Settings
    VSCODE_WORKSPACE_PATH = os.getenv("VSCODE_WORKSPACE_PATH", "")
    
    @classmethod
    def validate(cls):
        """Validate that required environment variables are set"""
        errors = []
        
        if not cls.GITHUB_TOKEN:
            errors.append("GITHUB_TOKEN not set")
        if not cls.NOTION_TOKEN:
            errors.append("NOTION_TOKEN not set")
        if not cls.EMAIL_ADDRESS or not cls.EMAIL_PASSWORD:
            errors.append("Email credentials not set")
        if not cls.YOUTUBE_API_KEY:
            errors.append("YOUTUBE_API_KEY not set")
            
        if errors:
            raise ValueError(f"Configuration errors: {', '.join(errors)}")
        
        return True

config = Config()
