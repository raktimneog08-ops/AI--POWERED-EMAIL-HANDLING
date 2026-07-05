"""
context_builder.py

Assembles the full prompt context for an email reply drafting agent.
Loads tone profiles and past replies, formats thread history, and builds
system/user prompts for an LLM-based email drafter.
"""

import json


def load_tone_profile(path: str = "tone_profile.json") -> dict:
    """Read and return the tone profile dict from a JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_past_replies(path: str = "past_replies.json") -> list:
    """Read and return the list of past reply examples from a JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def format_thread_history(thread: dict) -> str:
    """
    Take a thread dict with 'subject' and 'messages' (list of {from, date, body})
    and format it as a readable string showing who said what in order.

    Example output:
        Subject: Re: Q3 planning timeline

        [2025-06-10] Amit:
        Can we finalize the Q3 planning timeline this week?

        [2025-06-11] Rahul:
        Timeline works for me. One ask — can we push the stakeholder review?
    """
    subject = thread.get("subject", "(no subject)")
    messages = thread.get("messages", [])

    lines = [f"Subject: {subject}", ""]

    for msg in messages:
        sender = msg.get("from", "Unknown")
        date = msg.get("date", "no date")
        body = msg.get("body", "").strip()
        lines.append(f"[{date}] {sender}:")
        lines.append(body)
        lines.append("")  # blank line between messages

    return "\n".join(lines).strip()


def build_system_prompt(tone_profile: dict, past_replies: list) -> str:
    """
    Build the system prompt that includes:
    - The persona (name, role, tone, formality)
    - Writing rules from the quirks list
    - 2-3 past reply examples formatted as 'Here's how {name} writes:'
    """
    name = tone_profile.get("name", "the user")
    role = tone_profile.get("role", "Professional")
    tone = tone_profile.get("tone", "professional")
    formality = tone_profile.get("formality", "semi-formal")
    greeting_style = tone_profile.get("greeting_style", "")
    sign_off = tone_profile.get("sign_off", "")
    sentence_length = tone_profile.get("sentence_length", "")
    quirks = tone_profile.get("quirks", [])

    # --- Build the persona section ---
    persona_lines = [
        f"You are drafting email replies on behalf of {name}, a {role}.",
        f"Your tone should be: {tone}.",
        f"Formality level: {formality}.",
    ]
    if sentence_length:
        persona_lines.append(f"Sentence length: {sentence_length}.")
    if greeting_style:
        persona_lines.append(f"Greeting style: {greeting_style}.")
    if sign_off:
        persona_lines.append(f"Sign-off: {sign_off}.")

    # --- Build the writing rules section ---
    rules_lines = ["", "Writing rules — follow these strictly:"]
    for i, quirk in enumerate(quirks, 1):
        rules_lines.append(f"  {i}. {quirk}")

    # --- Build the past reply examples section ---
    examples_lines = [
        "",
        f"Here's how {name} writes — study these examples for style, tone, and structure:",
    ]
    # Include up to 3 examples
    for i, reply in enumerate(past_replies[:3], 1):
        examples_lines.append("")
        examples_lines.append(f"--- Example {i} ---")
        examples_lines.append(
            f"Subject: {reply.get('subject', '(no subject)')}"
        )
        examples_lines.append(reply.get("body", "").strip())
        examples_lines.append(f"--- End Example {i} ---")

    # --- Assemble the full system prompt ---
    system_prompt = "\n".join(persona_lines + rules_lines + examples_lines)
    return system_prompt


def build_user_prompt(thread_formatted: str) -> str:
    """
    Build the user message asking for a reply draft.
    The message includes the formatted thread history and instructions.
    """
    return (
        "Below is an email thread. Draft a reply as described in the system prompt.\n"
        "Write a complete, ready-to-send email reply.\n\n"
        f"{thread_formatted}"
    )


def assemble_context(
    thread: dict,
    tone_path: str = "tone_profile.json",
    replies_path: str = "past_replies.json",
) -> dict:
    """
    Main function that loads everything and returns a dict:
        {"system": system_prompt, "user": user_prompt}
    """
    tone_profile = load_tone_profile(tone_path)
    past_replies = load_past_replies(replies_path)

    system_prompt = build_system_prompt(tone_profile, past_replies)
    thread_formatted = format_thread_history(thread)
    user_prompt = build_user_prompt(thread_formatted)

    return {
        "system": system_prompt,
        "user": user_prompt,
    }


# ──────────────────────────────────────────────
# Demo: print the assembled prompt
# ──────────────────────────────────────────────
if __name__ == "__main__":
    # Sample incoming email thread to reply to
    sample_thread = {
        "subject": "Re: Launch timeline for Feature X",
        "messages": [
            {
                "from": "Priya",
                "date": "2025-06-15",
                "body": (
                    "Hey Rahul,\n\n"
                    "We're looking at July 10 for the Feature X launch. "
                    "Engineering says the API is ready but the frontend still needs "
                    "about a week of polish. Can we move the date to July 17 instead?\n\n"
                    "Also — marketing wants a one-pager by Friday. Not sure if that's feasible "
                    "with the current sprint load.\n\n"
                    "Let me know your thoughts.\n\n"
                    "— Priya"
                ),
            }
        ],
    }

    context = assemble_context(sample_thread)

    print("=" * 60)
    print("SYSTEM PROMPT")
    print("=" * 60)
    print(context["system"])
    print()
    print("=" * 60)
    print("USER PROMPT")
    print("=" * 60)
    print(context["user"])
