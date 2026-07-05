"""
calendar_engine.py

Google Calendar API integration for the email ghostwriter application.
Handles OAuth authentication, meeting request parsing, availability checking,
and calendar event creation.
"""

import json
import os
import re
import socket
from datetime import datetime, timezone, timedelta

# ──────────────────────────────────────────────
# IPv4 monkey-patch
# ──────────────────────────────────────────────
# Monkey-patch for environments with IPv6 DNS issues.
if not hasattr(socket, "_ipv4_patched"):
    _original_getaddrinfo = socket.getaddrinfo

    def _ipv4_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
        return _original_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)

    socket.getaddrinfo = _ipv4_getaddrinfo
    socket._ipv4_patched = True

# ──────────────────────────────────────────────
# Constants (aligned with draft_machine free-tier settings)
# ──────────────────────────────────────────────
CALENDAR_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/calendar",
]

CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "google_token.json"

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-2.0-flash")
GEMINI_REQUEST_TIMEOUT = int(os.getenv("GEMINI_REQUEST_TIMEOUT_SECONDS", "20"))
MAX_THREAD_MESSAGES = int(os.getenv("GEMINI_MAX_THREAD_MESSAGES", "3"))
MAX_MESSAGE_CHARS = int(os.getenv("GEMINI_MAX_MESSAGE_CHARS", "1200"))


# ──────────────────────────────────────────────
# Service builder
# ──────────────────────────────────────────────
def build_calendar_service():
    """
    Authenticate with Google APIs and return a Calendar v3 service object.
    Uses cached token.json if available; otherwise runs OAuth flow.
    """
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if os.path.exists(TOKEN_FILE):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, CALENDAR_SCOPES)
        except ValueError:
            os.remove(TOKEN_FILE)
            creds = None

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                raise FileNotFoundError(
                    f"Missing {CREDENTIALS_FILE}. Download it from Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, CALENDAR_SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w", encoding="utf-8") as token:
            token.write(creds.to_json())

    return build("calendar", "v3", credentials=creds, cache_discovery=False)


# ──────────────────────────────────────────────
# Meeting request parsing
# ──────────────────────────────────────────────
def parse_meeting_request(thread: dict, **kwargs) -> dict:
    """
    Use Gemini to extract structured meeting details from an email thread.

    Args:
        thread: Dict with 'subject' and 'messages' (list of {from, date, body}).

    Returns:
        On success: {"proposed_times": [...], "attendees": [...], "topic": "...", "duration_minutes": N}
        On failure: {"parsing_error": "...", "raw": "..."}
    """

    def _trim_text(text: str, max_chars: int = MAX_MESSAGE_CHARS) -> str:
        text = (text or "").strip()
        if len(text) <= max_chars:
            return text
        edge_chars = max_chars // 2
        return (
            text[:edge_chars].rstrip()
            + "\n\n...[trimmed for latency]...\n\n"
            + text[-edge_chars:].lstrip()
        )

    try:

        # Use latest messages only, matching draft_machine behavior
        messages = thread.get("messages", [])[-MAX_THREAD_MESSAGES:]
        compact_messages = []
        for message in messages:
            compact_message = dict(message)
            compact_message["body"] = _trim_text(
                compact_message.get("body", "")
            )
            compact_messages.append(compact_message)

        full_text = "\n\n".join(
            f"[{m.get('date', '')}] {m.get('from', 'Unknown')}:\n{m.get('body', '')}"
            for m in compact_messages
        )

        today_str = datetime.now().strftime("%Y-%m-%d")
        tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

        system_instruction = (
            f"Today's date is {today_str}.\n"
            "You are a meeting extraction assistant. "
            "Given an email thread, extract meeting details and return ONLY valid JSON (no markdown, no code fences, no extra text).\n\n"
            "Return this exact schema:\n"
            "{\n"
            '  "proposed_times": ["YYYY-MM-DDTHH:MM:SSZ", ...],\n'
            '  "attendees": ["email1@example.com", ...],\n'
            '  "topic": "one-line meeting summary",\n'
            '  "duration_minutes": 30\n'
            "}\n\n"
            "Rules:\n"
            "- proposed_times: list of ISO-8601 datetimes in UTC (end with 'Z'). Include all mentioned times.\n"
            "- attendees: only actual email addresses (strings with '@').\n"
            "- topic: short one-line summary of the meeting.\n"
            "- duration_minutes: integer. Default to 30 if not specified.\n"
            f'- Resolve relative day names using today\'s date (e.g., "tomorrow" = {tomorrow_str}).'
        )

        from llm_manager import generate_content_with_retry
        try:
            raw_text, _, _ = generate_content_with_retry(
                prompt=f"{system_instruction}\n\nEmail Thread:\n{full_text}",
                model_names=(GEMINI_MODEL, GEMINI_FALLBACK_MODEL),
                generation_config={
                    "temperature": 0.25,
                    "top_p": 0.8,
                    "top_k": 20,
                    "response_mime_type": "application/json",
                },
                api_key_override=kwargs.get("api_key_override")
            )
        except Exception as e:
            error_msg = str(e)
            if "QUOTA_EXHAUSTED" in error_msg:
                return {"parsing_error": "QUOTA_EXHAUSTED", "raw": ""}
            return {"parsing_error": error_msg, "raw": ""}

        if not raw_text:
            return {"parsing_error": "Empty response from Gemini", "raw": ""}

        # Strip markdown code fences if present
        cleaned = re.sub(r"```(?:json)?\s*", "", raw_text)
        cleaned = cleaned.strip("` \n\r")
        
        if not cleaned:
            return {"parsing_error": "No meeting details found (empty response)", "raw": raw_text}

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            return {"parsing_error": f"Invalid JSON format: {str(e)}", "raw": raw_text}

        # Validate required fields
        proposed_times = data.get("proposed_times", [])
        attendees = data.get("attendees", [])
        topic = data.get("topic", "")
        duration_minutes = data.get("duration_minutes", 30)

        return {
            "proposed_times": proposed_times,
            "attendees": attendees,
            "topic": topic,
            "duration_minutes": duration_minutes,
        }

    except Exception as exc:
        return {
            "parsing_error": str(exc),
            "raw": raw_text if "raw_text" in dir() else "",
        }


# ──────────────────────────────────────────────
# Availability checking
# ──────────────────────────────────────────────
def _ensure_timezone(dt_str: str) -> str:
    """Append 'Z' to a datetime string if it lacks timezone info."""
    if not dt_str:
        return dt_str
    # If already ends with Z or + or -, assume timezone present
    if dt_str.endswith("Z") or dt_str.endswith(("+", "-")):
        return dt_str
    # Check if there's a timezone offset pattern like +05:30
    if re.search(r"[+-]\d{2}:\d{2}$", dt_str):
        return dt_str
    # Otherwise append Z
    return dt_str + "Z"


def check_availability(time_min: str, time_max: str) -> bool:
    """
    Check if the user's primary calendar is free between two ISO-8601 datetimes.

    Args:
        time_min: Start of the window (ISO-8601).
        time_max: End of the window (ISO-8601).

    Returns:
        True if free, False if busy or on error.
    """
    try:
        service = build_calendar_service()
        body = {
            "timeMin": _ensure_timezone(time_min),
            "timeMax": _ensure_timezone(time_max),
            "items": [{"id": "primary"}],
        }
        result = service.freebusy().query(body=body).execute()
        busy_periods = (
            result.get("calendars", {}).get("primary", {}).get("busy", [])
        )
        return len(busy_periods) == 0
    except Exception:
        return False


def find_free_slot(
    proposed_times: list, duration_minutes: int = 30
) -> str | None:
    """
    Find the first available time slot from a list of proposed start times.

    Args:
        proposed_times: List of ISO-8601 datetime strings.
        duration_minutes: Meeting duration in minutes.

    Returns:
        First available ISO-8601 start time, or None if none available.
    """
    for start_str in proposed_times:
        try:
            if not start_str:
                continue

            start_str = _ensure_timezone(start_str)
            # Parse the datetime
            start_dt = datetime.fromisoformat(start_str.rstrip("Z"))
            if start_str.endswith("Z"):
                start_dt = start_dt.replace(tzinfo=timezone.utc)

            end_dt = start_dt + timedelta(minutes=duration_minutes)
            end_str = end_dt.isoformat().replace("+00:00", "Z")

            if check_availability(start_str, end_str):
                return start_str
        except Exception:
            continue

    return None


# ──────────────────────────────────────────────
# Event creation
# ──────────────────────────────────────────────
def create_event(
    summary: str,
    start_time: str,
    duration_minutes: int = 30,
    attendees: list | None = None,
    description: str = "",
) -> dict:
    """
    Create a Google Calendar event.

    Args:
        summary: Event title.
        start_time: ISO-8601 start datetime.
        duration_minutes: Duration of the event.
        attendees: List of attendee email addresses.
        description: Optional event description.

    Returns:
        The created event dict from the API.
    """
    try:
        if attendees is None:
            attendees = []

        start_str = _ensure_timezone(start_time)
        start_dt = datetime.fromisoformat(start_str.rstrip("Z"))
        if start_str.endswith("Z"):
            start_dt = start_dt.replace(tzinfo=timezone.utc)

        end_dt = start_dt + timedelta(minutes=duration_minutes)
        end_str = end_dt.isoformat().replace("+00:00", "Z")

        event_body = {
            "summary": summary,
            "description": description,
            "start": {"dateTime": start_str, "timeZone": "UTC"},
            "end": {"dateTime": end_str, "timeZone": "UTC"},
            "sendUpdates": "all",
        }

        # Only include attendees if they contain valid emails (have "@")
        valid_attendees = [email for email in attendees if "@" in email]
        if valid_attendees:
            event_body["attendees"] = [
                {"email": email} for email in valid_attendees
            ]

        service = build_calendar_service()
        event = (
            service.events()
            .insert(calendarId="primary", body=event_body)
            .execute()
        )

        return event

    except Exception as e:
        return {"error": str(e)}


# ──────────────────────────────────────────────
# Demo
# ──────────────────────────────────────────────
if __name__ == "__main__":
    print("Building Calendar service...")
    service = build_calendar_service()
    print("Calendar service built successfully.")
