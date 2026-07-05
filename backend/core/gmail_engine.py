"""
engine.py

Gmail API integration for the email ghostwriter application.
Handles OAuth authentication and provides Gmail service access.
"""

import base64
import html
import os.path
import re
import socket
from datetime import datetime
from email.mime.text import MIMEText
from email.utils import parsedate_to_datetime

# Monkey-patch for environments with IPv6 DNS issues.
if not hasattr(socket, "_ipv4_patched"):
    _original_getaddrinfo = socket.getaddrinfo

    def _ipv4_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
        return _original_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)

    socket.getaddrinfo = _ipv4_getaddrinfo
    socket._ipv4_patched = True

# Scopes
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/calendar",
]

CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "google_token.json"


def build_gmail_service():  # noqa: D401
    """
    Authenticate with Google APIs and return a Gmail v1 service object.
    Uses cached token.json if available; otherwise runs OAuth flow.
    """
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if os.path.exists(TOKEN_FILE):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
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
                CREDENTIALS_FILE, SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w", encoding="utf-8") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def _decode_message_body(payload: dict) -> str:
    """Extract and decode the most readable body text from a Gmail payload."""
    mime_type = payload.get("mimeType", "")
    body_data = payload.get("body", {}).get("data")

    if body_data and mime_type in ("text/plain", "text/html"):
        decoded = base64.urlsafe_b64decode(body_data.encode("utf-8")).decode(
            "utf-8",
            errors="replace",
        )
        if mime_type == "text/html":
            decoded = re.sub(r"<br\s*/?>", "\n", decoded, flags=re.IGNORECASE)
            decoded = re.sub(r"</p\s*>", "\n\n", decoded, flags=re.IGNORECASE)
            decoded = re.sub(r"<[^>]+>", "", decoded)
            decoded = html.unescape(decoded)
        return decoded.strip()

    parts = payload.get("parts", [])
    plain_parts = []
    html_parts = []
    for part in parts:
        text = _decode_message_body(part)
        if not text:
            continue
        if part.get("mimeType") == "text/html":
            html_parts.append(text)
        else:
            plain_parts.append(text)

    return "\n\n".join(plain_parts or html_parts).strip()


def _header_value(headers: list[dict], name: str, default: str = "") -> str:
    """Return a Gmail message header value by case-insensitive name."""
    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", default)
    return default


def _format_message_date(raw_date: str, fallback_ms: str | None = None) -> str:
    """Format a Gmail message date as YYYY-MM-DD when possible."""
    try:
        return parsedate_to_datetime(raw_date).date().isoformat()
    except Exception:
        pass

    if fallback_ms:
        try:
            return (
                datetime.fromtimestamp(int(fallback_ms) / 1000)
                .date()
                .isoformat()
            )
        except Exception:
            pass

    return raw_date or "no date"


def fetch_threads(
    max_results: int = 10, query: str = "in:inbox"
) -> list[dict]:
    """
    Fetch recent Gmail threads and convert them into the app's thread shape.

    Returns a list of:
        {"subject": str, "messages": [{"from": str, "date": str, "body": str}], ...}
    """
    service = build_gmail_service()
    response = (
        service.users()
        .threads()
        .list(userId="me", maxResults=max_results, q=query)
        .execute()
    )
    thread_refs = response.get("threads", [])

    threads = []
    for index, thread_ref in enumerate(thread_refs, 1):
        raw_thread = (
            service.users()
            .threads()
            .get(userId="me", id=thread_ref["id"], format="full")
            .execute()
        )

        messages = []
        subject = "(no subject)"
        thread_labels = set()
        for raw_message in raw_thread.get("messages", []):
            if "labelIds" in raw_message:
                thread_labels.update(raw_message["labelIds"])
            
            payload = raw_message.get("payload", {})
            headers = payload.get("headers", [])
            if subject == "(no subject)":
                subject = _header_value(headers, "Subject", "(no subject)")

            body = _decode_message_body(payload) or raw_message.get(
                "snippet", ""
            )
            messages.append(
                {
                    "from": _header_value(headers, "From", "Unknown"),
                    "date": _format_message_date(
                        _header_value(headers, "Date", ""),
                        raw_message.get("internalDate"),
                    ),
                    "body": body,
                }
            )

        if messages:
            threads.append(
                {
                    "_name": (
                        subject
                        if subject != "(no subject)"
                        else f"Gmail Thread {index}"
                    ),
                    "_gmail_thread_id": raw_thread.get("id", thread_ref["id"]),
                    "subject": subject,
                    "messages": messages,
                    "labelIds": list(thread_labels),
                }
            )

    return threads


def send_reply(
    thread_id: str, draft_text: str, to_addr: str, subject: str
) -> dict:
    """
    Send a raw email reply via Gmail API.

    Args:
        thread_id: Gmail thread ID to attach the reply to.
        draft_text: The email body text.
        to_addr: Recipient email address.
        subject: Email subject line.

    Returns:
        {"id": str, "threadId": str} on success.
        {"error": str} on failure.
    """
    try:
        service = build_gmail_service()
        message = MIMEText(draft_text, "plain", "utf-8")
        message["To"] = to_addr
        message["Subject"] = subject
        message["In-Reply-To"] = thread_id
        message["References"] = thread_id

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
        body = {"raw": raw, "threadId": thread_id}
        sent = (
            service.users().messages().send(userId="me", body=body).execute()
        )
        return {"id": sent.get("id"), "threadId": sent.get("threadId")}
    except Exception as exc:
        return {"error": str(exc)}


# Demo
if __name__ == "__main__":
    print("Building Gmail service...")
    service = build_gmail_service()
    profile = service.users().getProfile(userId="me").execute()
    print(f"Authenticated as: {profile.get('emailAddress')}")

# Trigger hot reload
