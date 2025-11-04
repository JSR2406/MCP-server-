# Multi-Service MCP Server

Custom MCP server that connects AI models to GitHub, Notion, databases, Email, YouTube, and VS Code.

## Setup

1. Create virtual environment: `python -m venv venv`
2. Activate: `.\venv\Scripts\Activate.ps1`
3. Install dependencies: `pip install -r requirements.txt`
4. Configure `.env` with your API keys
5. Run server: `python servers\multi_service_extended.py`

## Usage

Connect to Claude Desktop by editing config file:
`%APPDATA%\Claude\claude_desktop_config.json`

## Features

- GitHub: Create issues, list repositories
- Email: Send emails via SMTP
- YouTube: Search videos, get details
- VS Code: List and read workspace files
- Database: CRUD operations
- Notion: Create pages, search workspace
