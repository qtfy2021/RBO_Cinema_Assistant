"""Chat session persistence for the RBO Cinema assistant.

Saves and loads chat sessions as JSON files in data/chat_history/.
Each session stores messages, a title (derived from the first user message),
and timestamps.
"""
import json
import re
import uuid
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
HISTORY_DIR = BASE / "data" / "chat_history"


def _ensure_dir():
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)


def _session_path(session_id):
    return HISTORY_DIR / f"{session_id}.json"


def create_session():
    """Create a new chat session and return its id."""
    _ensure_dir()
    session_id = uuid.uuid4().hex[:12]
    data = {
        "session_id": session_id,
        "title": "New conversation",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "messages": [],
    }
    _session_path(session_id).write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return session_id


def load_session(session_id):
    """Load a session by id. Returns None if not found."""
    path = _session_path(session_id)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_messages(session_id, messages):
    """Save messages to a session. Updates title from first user message."""
    _ensure_dir()
    path = _session_path(session_id)
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
    else:
        data = {
            "session_id": session_id,
            "title": "New conversation",
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "messages": [],
        }
    data["messages"] = messages
    data["updated_at"] = datetime.now().isoformat(timespec="seconds")
    first_user = next((m for m in messages if m["role"] == "user"), None)
    if first_user:
        title = first_user["content"].strip()
        title = re.sub(r"\s+", " ", title)[:60]
        data["title"] = title if title else "New conversation"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def cleanup_empty_sessions():
    """Delete all session files with zero messages."""
    _ensure_dir()
    for path in HISTORY_DIR.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if len(data.get("messages", [])) == 0:
                path.unlink()
        except (json.JSONDecodeError, KeyError):
            path.unlink(missing_ok=True)


def list_sessions():
    """Return all sessions sorted by updated_at descending."""
    _ensure_dir()
    sessions = []
    for path in HISTORY_DIR.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            sessions.append({
                "session_id": data["session_id"],
                "title": data["title"],
                "created_at": data["created_at"],
                "updated_at": data["updated_at"],
                "message_count": len(data["messages"]),
            })
        except (json.JSONDecodeError, KeyError):
            continue
    sessions.sort(key=lambda s: s["updated_at"], reverse=True)
    return sessions


def delete_session(session_id):
    """Delete a session file. Returns True if deleted, False if not found."""
    path = _session_path(session_id)
    if path.exists():
        path.unlink()
        return True
    return False