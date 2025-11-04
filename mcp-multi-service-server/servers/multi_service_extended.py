from fastmcp import FastMCP
import httpx
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import sqlite3
import logging
import sys
import os
from pathlib import Path

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP(name='Extended Multi-Service MCP Server')

# ==================== SQLITE DATABASE TOOLS ====================

def get_db_connection():
    """Create SQLite database connection"""
    db_path = Path(config.DATABASE_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(str(db_path))

@mcp.tool()
def initialize_database() -> str:
    """Initialize SQLite database with tasks and notes tables."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT,
                category TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        
        logger.info('Database initialized successfully')
        return 'Database initialized with tasks and notes tables'
        
    except Exception as e:
        logger.error(f'Database initialization error: {e}')
        return f'Error initializing database: {str(e)}'

@mcp.tool()
def db_create_task(title: str, description: str = '') -> str:
    """Create a new task in the SQLite database."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute(
            'INSERT INTO tasks (title, description) VALUES (?, ?)',
            (title, description)
        )
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f'Created task #{task_id}: {title}')
        return f'Created task #{task_id}: {title}'
        
    except Exception as e:
        logger.error(f'Task creation error: {e}')
        return f'Error creating task: {str(e)}'

@mcp.tool()
def db_list_tasks(status: str = 'all') -> str:
    """List tasks from the database."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if status == 'all':
            cursor.execute('SELECT * FROM tasks ORDER BY created_at DESC')
        else:
            cursor.execute(
                'SELECT * FROM tasks WHERE status = ? ORDER BY created_at DESC',
                (status,)
            )
        
        tasks = cursor.fetchall()
        conn.close()
        
        if not tasks:
            return f'No {status} tasks found in database'
        
        result = [f'Database Tasks ({status}):\n\n']
        for task in tasks:
            desc = task[2] if task[2] else 'N/A'
            result.append(
                f'  #{task[0]}: {task[1]}\n'
                f'    Description: {desc}\n'
                f'    Status: {task[3]}\n'
                f'    Created: {task[4]}\n\n'
            )
        
        return ''.join(result)
        
    except Exception as e:
        logger.error(f'Task listing error: {e}')
        return f'Error listing tasks: {str(e)}'

@mcp.tool()
def db_update_task(task_id: int, status: str) -> str:
    """Update the status of a task."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            'UPDATE tasks SET status = ? WHERE id = ?',
            (status, task_id)
        )
        
        if cursor.rowcount == 0:
            conn.close()
            return f'Task #{task_id} not found'
        
        conn.commit()
        conn.close()
        
        logger.info(f'Updated task #{task_id} to {status}')
        return f'Updated task #{task_id} status to {status}'
        
    except Exception as e:
        logger.error(f'Task update error: {e}')
        return f'Error updating task: {str(e)}'

@mcp.tool()
def db_query(sql_query: str) -> str:
    """Execute a SELECT query on the database."""
    try:
        if not sql_query.strip().upper().startswith('SELECT'):
            return 'Only SELECT queries are allowed for security'
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(sql_query)
        
        results = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        conn.close()
        
        if not results:
            return 'Query executed successfully but returned no results'
        
        output = [' | '.join(columns) + '\n']
        output.append('-' * 60 + '\n')
        for row in results:
            output.append(' | '.join(str(val) if val is not None else 'NULL' for val in row) + '\n')
        
        return ''.join(output)
        
    except Exception as e:
        logger.error(f'Query execution error: {e}')
        return f'Error executing query: {str(e)}'

# ==================== GITHUB TOOLS ====================

@mcp.tool()
async def github_create_issue(repo: str, title: str, body: str) -> str:
    """Create a GitHub issue."""
    try:
        headers = {
            'Authorization': f'token {config.GITHUB_TOKEN}',
            'Accept': 'application/vnd.github.v3+json'
        }
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f'{config.GITHUB_API_URL}/repos/{repo}/issues',
                headers=headers,
                json={'title': title, 'body': body},
                timeout=30.0
            )
            response.raise_for_status()
            issue = response.json()
            return f'Created issue: {issue["html_url"]}'
    except Exception as e:
        return f'Error: {str(e)}'

# ==================== EMAIL TOOLS ====================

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
        
        return f'Email sent to {to_email}'
    except Exception as e:
        return f'Error: {str(e)}'

# ==================== YOUTUBE TOOLS ====================

@mcp.tool()
def youtube_search(query: str, max_results: int = 5) -> str:
    """Search YouTube videos."""
    try:
        youtube = build('youtube', 'v3', developerKey=config.YOUTUBE_API_KEY)
        request = youtube.search().list(
            q=query, part='snippet', type='video', maxResults=max_results
        )
        response = request.execute()
        
        result = [f'YouTube Search: {query}\n\n']
        for item in response['items']:
            video_id = item['id']['videoId']
            title = item['snippet']['title']
            channel = item['snippet']['channelTitle']
            result.append(f'{title}\n   Channel: {channel}\n   https://youtube.com/watch?v={video_id}\n\n')
        
        return ''.join(result)
    except Exception as e:
        return f'Error: {str(e)}'

if __name__ == '__main__':
    try:
        config.validate()
    except ValueError as e:
        logger.warning(f'Config warning: {e}')
        logger.info('Server will run but some features may not work')
    
    mcp.run()