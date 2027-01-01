"""Operator-controlled, default-deny policy for local stdio MCP adapters.

Untrusted callers may supply tool arguments but cannot enable capabilities or
expand the server process's configured scope. No mutation tool is enabled.
"""
import json
import os
import re
import sqlite3
import stat
import time
from contextlib import closing
from pathlib import Path

import httpx

DENIED = "Denied: operation is not authorized by the server policy."
FAILED = "Unavailable: operation failed or exceeded safety limits."
MUTATIONS_DISABLED = "Denied: write operations are disabled; no action taken."
MAX_HTTP_BYTES = 256 * 1024
MAX_OUTPUT_BYTES = 64 * 1024
TIMEOUT = 8.0
MAX_FILES = 50

class PolicyDenied(Exception):
    pass


def _enabled(flag: str) -> None:
    if os.environ.get(flag) != "1":
        raise PolicyDenied()


def _secret(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value or len(value) > 4096 or any(ord(c) < 32 for c in value):
        raise PolicyDenied()
    return value


def _integer(value, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise PolicyDenied()
    return value


def _text(value, maximum):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise PolicyDenied()
    if any(ord(c) < 32 for c in value):
        raise PolicyDenied()
    return value.strip()


def _bounded_json(response):
    response.raise_for_status()
    chunks = bytearray()
    deadline = time.monotonic() + TIMEOUT
    for chunk in response.iter_bytes():
        if time.monotonic() >= deadline or len(chunks) + len(chunk) > MAX_HTTP_BYTES:
            raise PolicyDenied()
        chunks.extend(chunk)
    return json.loads(chunks)


async def _bounded_async_json(response):
    response.raise_for_status()
    chunks = bytearray()
    deadline = time.monotonic() + TIMEOUT
    async for chunk in response.aiter_bytes():
        if time.monotonic() >= deadline or len(chunks) + len(chunk) > MAX_HTTP_BYTES:
            raise PolicyDenied()
        chunks.extend(chunk)
    return json.loads(chunks)


def _output(result):
    encoded = json.dumps(result, ensure_ascii=False)
    if len(encoded.encode("utf-8")) > MAX_OUTPUT_BYTES:
        raise PolicyDenied()
    return encoded


async def github_issues(repo, state="open", limit=10):
    """Read only an exact, operator-allowed GitHub repository."""
    try:
        _enabled("MCP_ENABLE_GITHUB_READ")
        repo = _text(repo, 200)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,99}/[A-Za-z0-9_.-]{1,100}", repo):
            raise PolicyDenied()
        if repo.split("/")[1] in (".", ".."):
            raise PolicyDenied()
        allowed = {x.strip().lower() for x in os.environ.get("MCP_GITHUB_ALLOWED_REPOS", "").split(",") if x.strip()}
        if repo.lower() not in allowed or state not in ("open", "closed", "all"):
            raise PolicyDenied()
        limit = _integer(limit, 1, 50)
        token = _secret("GITHUB_TOKEN")
        async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=False, trust_env=False) as client:
            async with client.stream("GET", f"https://api.github.com/repos/{repo}/issues",
                                     headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
                                     params={"state": state, "per_page": limit}) as response:
                items = await _bounded_async_json(response)
        if not isinstance(items, list):
            return FAILED
        return _output([{"number": x.get("number"), "title": str(x.get("title", ""))[:300],
                         "state": x.get("state"), "url": str(x.get("html_url", ""))[:500]}
                        for x in items[:limit] if isinstance(x, dict) and "pull_request" not in x])
    except PolicyDenied:
        return DENIED
    except Exception:
        return FAILED


def youtube_search(query, max_results=10, order="relevance"):
    try:
        _enabled("MCP_ENABLE_YOUTUBE_READ")
        query = _text(query, 200)
        limit = _integer(max_results, 1, 25)
        if order not in ("relevance", "date", "rating", "viewCount"):
            raise PolicyDenied()
        key = _secret("YOUTUBE_API_KEY")
        with httpx.Client(timeout=TIMEOUT, follow_redirects=False, trust_env=False) as client:
            with client.stream("GET", "https://www.googleapis.com/youtube/v3/search",
                               params={"q": query, "part": "snippet", "type": "video",
                                       "maxResults": limit, "order": order, "key": key}) as response:
                result = _bounded_json(response)
        return _output([{"id": x["id"]["videoId"], "title": str(x["snippet"]["title"])[:300],
                         "channel": str(x["snippet"]["channelTitle"])[:300]}
                        for x in result.get("items", [])[:limit]])
    except PolicyDenied:
        return DENIED
    except Exception:
        return FAILED


def youtube_details(video_id):
    try:
        _enabled("MCP_ENABLE_YOUTUBE_READ")
        if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            raise PolicyDenied()
        key = _secret("YOUTUBE_API_KEY")
        with httpx.Client(timeout=TIMEOUT, follow_redirects=False, trust_env=False) as client:
            with client.stream("GET", "https://www.googleapis.com/youtube/v3/videos",
                               params={"id": video_id, "part": "snippet,statistics", "key": key}) as response:
                data = _bounded_json(response)
        items = data.get("items", [])
        if not items:
            return _output([])
        item = items[0]
        return _output({"id": video_id, "title": str(item["snippet"]["title"])[:300],
                        "channel": str(item["snippet"]["channelTitle"])[:300],
                        "views": item.get("statistics", {}).get("viewCount"),
                        "likes": item.get("statistics", {}).get("likeCount")})
    except PolicyDenied:
        return DENIED
    except Exception:
        return FAILED


def _workspace_config():
    _enabled("MCP_ENABLE_WORKSPACE_READ")
    raw_root = os.environ.get("VSCODE_WORKSPACE_PATH", "").strip()
    if not raw_root:
        raise PolicyDenied()
    raw_path = Path(raw_root)
    if not raw_path.is_absolute() or raw_path.is_symlink():
        raise PolicyDenied()
    root = raw_path.resolve(strict=True)
    if not root.is_dir() or root == Path(root.anchor) or root == Path.home().resolve():
        raise PolicyDenied()
    # No recursive listing of the operator's broader filesystem. Only paths
    # explicitly named in operator-owned config are candidates.
    allowed = {item.strip() for item in os.environ.get("MCP_WORKSPACE_ALLOWED_FILES", "").split(",") if item.strip()}
    if not allowed or len(allowed) > MAX_FILES:
        raise PolicyDenied()
    if os.open not in os.supports_dir_fd or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        raise PolicyDenied()
    return root, allowed


def _path_parts(path):
    if not isinstance(path, str) or len(path) > 500 or "\\" in path or ":" in path or chr(0) in path:
        raise PolicyDenied()
    parts = path.split("/")
    if not parts or any(not p or p in (".", "..") or p.startswith(".") for p in parts):
        raise PolicyDenied()
    if any(re.search(r"(secret|credential|token|password|private[_-]?key|id_rsa|id_ed25519)", p, re.I) for p in parts):
        raise PolicyDenied()
    if Path(parts[-1]).suffix.lower() not in {".py", ".js", ".ts", ".tsx", ".md", ".txt", ".css", ".html", ".json", ".yaml", ".yml", ".toml", ".csv"}:
        raise PolicyDenied()
    return parts


def _file_descriptor(root, parts):
    """Open each relative component without following symlinks (POSIX only)."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
    directory = os.open(root, flags | os.O_DIRECTORY)
    try:
        for part in parts[:-1]:
            child = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(parts[-1], flags | os.O_NONBLOCK, dir_fd=directory)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > MAX_OUTPUT_BYTES:
                raise PolicyDenied()
            return fd
        except BaseException:
            os.close(fd)
            raise
    finally:
        os.close(directory)


def workspace_list(extension="", max_depth=3):
    try:
        root, allowed = _workspace_config()
        depth = _integer(max_depth, 0, 5)
        if extension and not re.fullmatch(r"\.[a-zA-Z0-9]{1,10}", extension):
            raise PolicyDenied()
        files = []
        for path in sorted(allowed):
            try:
                parts = _path_parts(path)
                if len(parts) - 1 > depth or (extension and Path(path).suffix != extension):
                    continue
                fd = _file_descriptor(root, parts)
                os.close(fd)
                files.append(path)
            except (OSError, PolicyDenied):
                continue
        return _output(files)
    except PolicyDenied:
        return DENIED
    except Exception:
        return FAILED


def workspace_read(path):
    try:
        root, allowed = _workspace_config()
        parts = _path_parts(path)
        if path not in allowed:
            raise PolicyDenied()
        fd = _file_descriptor(root, parts)
        with os.fdopen(fd, "rb") as file:
            raw = file.read(MAX_OUTPUT_BYTES + 1)
        if len(raw) > MAX_OUTPUT_BYTES:
            raise PolicyDenied()
        return raw.decode("utf-8")
    except PolicyDenied:
        return DENIED
    except Exception:
        return FAILED


def list_tasks(status="all"):
    try:
        _enabled("MCP_ENABLE_DATABASE_READ")
        if status not in ("all", "pending", "completed", "in_progress"):
            raise PolicyDenied()
        raw = os.environ.get("DATABASE_PATH", "").strip()
        path = Path(raw)
        if not raw or not path.is_absolute() or path.is_symlink() or not path.is_file():
            raise PolicyDenied()
        path = path.resolve(strict=True)
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.1)) as conn:
            conn.execute("PRAGMA query_only=ON")
            conn.execute("PRAGMA trusted_schema=OFF")
            if hasattr(conn, "setlimit"):
                conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_OUTPUT_BYTES)
            deadline = time.monotonic() + 1
            conn.set_progress_handler(lambda: int(time.monotonic() >= deadline), 1000)
            conn.set_authorizer(lambda action, a, b, db, _: sqlite3.SQLITE_OK if (
                action == sqlite3.SQLITE_SELECT or
                (action == sqlite3.SQLITE_READ and db == "main" and a == "tasks" and b in {"id", "title", "description", "status", "created_at"}) or
                (action == sqlite3.SQLITE_FUNCTION and b == "substr")
            ) else sqlite3.SQLITE_DENY)
            sql = "SELECT id, substr(title,1,200), substr(description,1,500), status, created_at FROM tasks"
            params = ()
            if status != "all":
                sql += " WHERE status = ?"
                params = (status,)
            rows = conn.execute(sql + " ORDER BY created_at DESC LIMIT 50", params).fetchall()
            return _output([dict(zip(("id","title","description","status","created_at"), row)) for row in rows])
    except PolicyDenied:
        return DENIED
    except Exception:
        return FAILED
