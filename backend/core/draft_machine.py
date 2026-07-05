"""
draft_machine.py

Generates email replies using Google Gemini.
Uses context_builder.py to assemble the full prompt context with persona,
tone, and past reply examples, then calls Gemini to produce a draft.
"""

import os
import time
import re
from dotenv import load_dotenv

from context_builder import assemble_context

# Load environment variables from .env and override any stale values
load_dotenv(override=True)

# ──────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
FALLBACK_MODEL_NAME = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-2.0-flash")
MAX_THREAD_MESSAGES = int(os.getenv("GEMINI_MAX_THREAD_MESSAGES", "3"))
MAX_MESSAGE_CHARS = int(os.getenv("GEMINI_MAX_MESSAGE_CHARS", "1200"))
REQUEST_TIMEOUT_SECONDS = int(
    os.getenv("GEMINI_REQUEST_TIMEOUT_SECONDS", "20")
)

GENERATION_CONFIG = {
    "temperature": 0.25,
    "top_p": 0.8,
    "top_k": 20,
}

DRAFTING_RULES = """
Additional drafting rules — follow these strictly:

1. ONE-ASK RULE: Every email must contain exactly ONE clear question or ONE clear response.
   Do not combine multiple asks or topics. If the original email has multiple asks,
   address the most important one and briefly acknowledge the rest.

2. LENGTH CONTROL: Match the energy of the thread. Keep replies under 5 sentences when
   possible. Use numbered points if you have more than 2 items to list. Be concise —
   respect the reader's time.

3. NO AI FILLER: NEVER use phrases like:
   - "I hope this email finds you well"
   - "Thank you for reaching out"
   - "I wanted to touch base"
   - "Please don't hesitate to reach out"
   - "I hope you're doing well"
   - "As per my previous email"
   Start directly with substance.

4. STRUCTURE: Follow this pattern:
   - Brief acknowledgment of what the other person said (1 sentence max)
   - Your response or answer (the core of the email)
   - ONE clear next step or question

Output ONLY the email reply text. No subject line, no explanation, no meta-commentary.
Write as if you're typing the email directly into a compose window.
"""


def _get_model(model_name: str = MODEL_NAME):
    """Configure and return the Gemini model."""
    import google.generativeai as genai
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY not found. Please add it to your .env file:\n"
            "  GEMINI_API_KEY=your-api-key-here\n\n"
            "Get your key from: https://aistudio.google.com/apikey"
        )
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(model_name)


def _trim_text(text: str, max_chars: int = MAX_MESSAGE_CHARS) -> str:
    """Keep prompts small by trimming long email bodies around their useful edges."""
    text = (text or "").strip()
    if len(text) <= max_chars:
        return text

    edge_chars = max_chars // 2
    return (
        text[:edge_chars].rstrip()
        + "\n\n...[trimmed for latency]...\n\n"
        + text[-edge_chars:].lstrip()
    )


def _compact_thread(thread: dict) -> dict:
    """Use only the latest few messages and trim huge bodies before drafting."""
    messages = thread.get("messages", [])[-MAX_THREAD_MESSAGES:]
    compact_messages = []
    for message in messages:
        compact_message = dict(message)
        compact_message["body"] = _trim_text(compact_message.get("body", ""))
        compact_messages.append(compact_message)

    compact_thread = dict(thread)
    compact_thread["messages"] = compact_messages
    return compact_thread


def _generate_draft(thread: dict, status_callback=None, **kwargs) -> tuple[str, str]:
    """Generate a draft and return both the text and model that succeeded."""
    compact_thread = _compact_thread(thread)

    context = assemble_context(compact_thread)

    full_prompt = (
        f"{context['system']}\n\n" f"{DRAFTING_RULES}\n\n" f"{context['user']}"
    )

    from llm_manager import generate_content_with_retry
    
    try:
        draft, model_name, _ = generate_content_with_retry(
            prompt=full_prompt,
            model_names=(MODEL_NAME, FALLBACK_MODEL_NAME),
            generation_config=GENERATION_CONFIG,
            api_key_override=kwargs.get("api_key_override"),
            status_callback=status_callback
        )
        return draft, model_name
    except Exception as e:
        error_msg = str(e)
        if "QUOTA_EXHAUSTED" in error_msg:
            if status_callback:
                status_callback("QUOTA_EXHAUSTED: Daily quota reached on all API keys.")
            return "ERROR: QUOTA_EXHAUSTED", "none"
        raise RuntimeError(f"No Gemini model was available. Error: {error_msg}")


def draft_reply(thread: dict, status_callback=None, **kwargs) -> str:
    """
    Generate an email reply draft for the given thread.

    Args:
        thread: A dict with "subject" and "messages" keys.
                messages is a list of {from, date, body} dicts.
        status_callback: Optional callable for warning status updates.

    Returns:
        The drafted reply text (no subject line, no explanation).
    """
    draft, _model_name = _generate_draft(thread, status_callback=status_callback, **kwargs)
    return draft


def draft_reply_with_metadata(thread: dict, status_callback=None, **kwargs) -> dict:
    """
    Generate an email reply draft with metadata.

    Args:
        thread: A dict with "subject" and "messages" keys.
        status_callback: Optional callable for warning status updates.

    Returns:
        A dict containing:
            - "draft": the reply text
            - "model": the model name used
            - "subject": the thread subject
            - "reply_to": who the last message was from
    """
    # Extract metadata from the thread
    subject = thread.get("subject", "(no subject)")
    messages = thread.get("messages", [])
    last_sender = (
        messages[-1].get("from", "Unknown") if messages else "Unknown"
    )

    # Generate the draft
    draft, model_name = _generate_draft(thread, status_callback=status_callback, **kwargs)

    return {
        "draft": draft,
        "model": model_name,
        "subject": subject,
        "reply_to": last_sender,
    }


def refine_draft(draft: str, action: str, status_callback=None, **kwargs) -> str:
    """
    Refine an existing draft based on a specific action.
    actions: 'shorter', 'longer', 'professional', 'tone', 'clarity', 'grammar', 'rewrite'
    """
    if action == 'shorter':
        instruction = "Make the following email draft shorter and more concise while retaining the core message."
    elif action == 'longer':
        instruction = "Make the following email draft longer and more detailed."
    elif action == 'professional':
        instruction = "Make the following email draft more professional and formal."
    elif action == 'tone':
        tone = kwargs.get("tone_description", "appropriate for the situation")
        instruction = f"Change the tone of the following email draft to be more {tone}."
    elif action == 'clarity':
        instruction = "Improve the clarity and readability of the following email draft."
    elif action == 'grammar':
        instruction = "Fix any grammar or spelling mistakes in the following email draft."
    elif action == 'rewrite':
        instruction = "Completely rewrite the following email draft."
    else:
        instruction = "Improve the following email draft."
        
    full_prompt = f"{instruction}\n\nDraft:\n{draft}\n\nOutput ONLY the refined email text. No meta-commentary."
    
    from llm_manager import generate_content_with_retry
    
    try:
        refined_draft, _, _ = generate_content_with_retry(
            prompt=full_prompt,
            model_names=(MODEL_NAME, FALLBACK_MODEL_NAME),
            generation_config=GENERATION_CONFIG,
            api_key_override=kwargs.get("api_key_override"),
            status_callback=status_callback
        )
        return refined_draft
    except Exception as e:
        error_msg = str(e)
        if "QUOTA_EXHAUSTED" in error_msg:
            if status_callback:
                status_callback("QUOTA_EXHAUSTED: Daily quota reached.")
            return "ERROR: QUOTA_EXHAUSTED"
        raise RuntimeError(f"No Gemini model was available. Error: {error_msg}")


# ──────────────────────────────────────────────
# Demo
# ──────────────────────────────────────────────
if __name__ == "__main__":
    # Check for API key first
    load_dotenv(override=True)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("=" * 60)
        print("ERROR: GEMINI_API_KEY not found!")
        print("=" * 60)
        print()
        print("Please create a .env file in the project directory with:")
        print("  GEMINI_API_KEY=your-api-key-here")
        print()
        print("Get your free key from: https://aistudio.google.com/apikey")
        print()
        print("Then run this script again: python draft_machine.py")
        exit(1)

    # Sample thread: Q3 Budget Review
    sample_thread = {
        "subject": "Re: Q3 Budget Review",
        "messages": [
            {
                "from": "Priya",
                "date": "2025-06-14",
                "body": (
                    "Hi Rahul,\n\n"
                    "The Q3 budget numbers are in. Marketing wants a 15% bump "
                    "for the new campaign, but finance is pushing back hard. "
                    "They're saying we need to cut 5% from somewhere else to make room.\n\n"
                    "Can you take a look and let me know what you think? "
                    "We need to finalize by Friday.\n\n"
                    "Thanks,\nPriya"
                ),
            }
        ],
    }

    print("=" * 60)
    print("DRAFT MACHINE — Generating reply with Gemini")
    print("=" * 60)
    print()

    try:
        result = draft_reply_with_metadata(sample_thread)

        print(f"Thread Subject : {result['subject']}")
        print(f"Replying to    : {result['reply_to']}")
        print(f"Model Used     : {result['model']}")
        print()
        print("-" * 60)
        print("DRAFT:")
        print("-" * 60)
        print(result["draft"])
        print("-" * 60)
    except EnvironmentError as e:
        print(f"Configuration Error: {e}")
    except Exception as e:
        print(f"Error generating draft: {e}")
