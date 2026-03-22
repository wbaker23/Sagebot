"""
scripts/seed.py

Seeds a Discord channel with synthetic conversations via webhook.
Uses Claude to generate realistic multi-persona chat logs.

Usage:
    python scripts/seed.py --webhook-url YOUR_WEBHOOK_URL --topic "deployment issues"
"""

import argparse
import json
import os
import sys
import time

import anthropic
import requests
from anthropic.types import TextBlock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config

SEED_PROMPT = """\
Generate a realistic Discord chat log about the following topic: {topic}

Rules:
- 4-6 different usernames, casual Discord style (e.g. alex_dev, rivera, t0mcat)
- 15-25 messages total
- Natural conversation flow — questions, answers, side comments, reactions
- Include some technical specifics relevant to the topic
- Vary message length: some one-liners, some longer explanations
- No timestamps needed

Return ONLY a JSON array. Each element must be an object with:
  "username": string
  "content": string

Example:
[
  {{"username": "alex_dev", "content": "anyone seen the deploy fail in staging?"}},
  {{"username": "rivera", "content": "yeah it's the env var issue again, REDIS_URL isn't set"}}
]

Return only the JSON array, no preamble or explanation.
"""


def generate_conversation(topic: str) -> list[dict]:
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=config.MODEL,
        max_tokens=2048,
        messages=[{"role": "user", "content": SEED_PROMPT.format(topic=topic)}],
    )
    text_block = next(
        (block for block in response.content if isinstance(block, TextBlock)), None
    )
    if not text_block:
        raise ValueError(
            f"No TextBlock found in response. Got content types: {[type(block).__name__ for block in response.content]}"
        )
    raw = text_block.text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


def post_messages(webhook_url: str, messages: list[dict], delay: float = 1.0):
    for i, msg in enumerate(messages):
        payload = {
            "username": msg["username"],
            "content": msg["content"],
        }
        resp = requests.post(webhook_url, json=payload)
        if resp.status_code == 429:
            retry_after = resp.json().get("retry_after", 2)
            print(f"  Rate limited, waiting {retry_after}s...")
            time.sleep(retry_after)
            requests.post(webhook_url, json=payload)
        elif resp.status_code not in (200, 204):
            print(f"  Warning: message {i+1} returned {resp.status_code}")
        else:
            print(f"  [{i+1}/{len(messages)}] {msg['username']}: {msg['content'][:60]}")
        time.sleep(delay)


def main():
    parser = argparse.ArgumentParser(
        description="Seed a Discord channel with fake conversations."
    )
    parser.add_argument(
        "--webhook-url",
        required=True,
        help="Discord webhook URL for the target channel",
    )
    parser.add_argument(
        "--topic", required=True, help="Topic for the generated conversation"
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Seconds between messages (default: 1.0)",
    )
    args = parser.parse_args()

    print(f"Generating conversation about: {args.topic}")
    messages = generate_conversation(args.topic)
    print(f"Generated {len(messages)} messages. Posting to Discord...\n")
    post_messages(args.webhook_url, messages, delay=args.delay)
    print(f"\nDone. {len(messages)} messages posted.")


if __name__ == "__main__":
    main()
