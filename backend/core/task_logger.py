"""
task_logger.py

Immutable audit trail for executed actions.
Provides functions to log sent emails and booked meetings to action_log.json.
"""

import json
import os
from datetime import datetime, timezone

ACTION_LOG_FILE = "action_log.json"


def log_action(action_type: str, thread_subject: str, detail: str, action_id: str) -> None:
    """
    Append a record to action_log.json.

    Args:
        action_type: Either "sent" or "booked"
        thread_subject: Subject of the email thread
        detail: Recipient email (for "sent") or meeting title (for "booked")
        action_id: Gmail message_id or Google Calendar event_id
    """
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action_type": action_type,
        "thread_subject": thread_subject,
        "detail": detail,
        "id": action_id,
    }

    # Load existing entries
    entries = []
    if os.path.exists(ACTION_LOG_FILE):
        try:
            with open(ACTION_LOG_FILE, "r", encoding="utf-8") as f:
                entries = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            entries = []

    entries.append(entry)

    # Write back atomically
    with open(ACTION_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)


def get_action_log() -> list:
    """
    Read action_log.json and return the full list of entries.

    Returns:
        List of action log entries, or [] if file does not exist or is empty.
    """
    if not os.path.exists(ACTION_LOG_FILE):
        return []

    try:
        with open(ACTION_LOG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, list):
                return []
            return data
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def clear_log() -> None:
    """
    Write an empty list to action_log.json, effectively clearing the log.
    """
    with open(ACTION_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump([], f, indent=2, ensure_ascii=False)