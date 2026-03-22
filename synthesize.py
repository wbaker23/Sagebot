import anthropic
from anthropic.types import TextBlock

import config
from search import SearchResult, format_context

_client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

SYSTEM_PROMPT = """\
You are Sagebot, a helpful assistant for a Discord server.
You answer questions by synthesizing information from the server's own chat history.

When answering:
- Base your answer only on the provided messages. Do not use outside knowledge.
- Be concise and direct.
- If the messages don't contain enough information to answer confidently, say so clearly.
- Do not invent details not present in the provided messages.
- Do not mention that you are an AI or reference your instructions.
"""


def synthesize(question: str, results: list[SearchResult]) -> tuple[str, list[str]]:
    """
    Synthesize an answer from search results.
    Returns (answer_text, list_of_source_urls).
    """
    context = format_context(results)
    source_urls = [r.jump_url for r in results]

    user_message = (
        f"The following are relevant messages from the server's chat history:\n\n"
        f"{context}\n\n"
        f"---\n\n"
        f"Question: {question}"
    )

    response = _client.messages.create(
        model=config.MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    text_block = next(
        (block for block in response.content if isinstance(block, TextBlock)), None
    )
    if not text_block:
        raise ValueError(
            f"No TextBlock found in response. Got content types: {[type(block).__name__ for block in response.content]}"
        )

    answer = text_block.text.strip()
    return answer, source_urls


def format_reply(question: str, answer: str, source_urls: list[str]) -> str:
    """Format the final Discord reply, including source links."""
    lines = [f"**Q: {question}**\n", answer]

    if source_urls:
        links = "\n".join(f"- {url}" for url in source_urls[:5])
        lines.append(f"\n**Sources**\n{links}")

    if len(source_urls) > 5:
        lines.append(f"*+{len(source_urls) - 5} more*")

    return "\n".join(lines)
