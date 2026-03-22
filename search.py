import asyncio
from dataclasses import dataclass
from typing import Optional

import aiohttp

import config


@dataclass
class SearchResult:
    message_id: str
    channel_id: str
    channel_name: str
    author: str
    content: str
    timestamp: str
    jump_url: str


async def search_guild(
    session: aiohttp.ClientSession,
    guild_id: int,
    query: str,
    limit: Optional[int] = None,
    max_retries: int = 5,
) -> list[SearchResult]:
    """
    Search a guild's message history using Discord's search API.
    Handles 202 "index not ready" responses automatically by retrying.
    """
    limit = limit or config.MAX_SEARCH_RESULTS
    url = f"https://discord.com/api/v10/guilds/{guild_id}/messages/search"
    headers = {"Authorization": f"Bot {config.DISCORD_TOKEN}"}
    params = {"content": query, "limit": limit}

    for attempt in range(max_retries):
        async with session.get(url, headers=headers, params=params) as resp:
            if resp.status == 202:
                data = await resp.json()
                retry_after = max(data.get("retry_after", 2), 1)
                await asyncio.sleep(retry_after)
                continue

            if resp.status == 403:
                raise PermissionError(
                    "Missing READ_MESSAGE_HISTORY permission or MESSAGE_CONTENT intent not enabled."
                )

            resp.raise_for_status()
            data = await resp.json()
            return _parse_results(data, guild_id)

    raise TimeoutError(
        f"Discord search index not ready after {max_retries} attempts. Try again shortly."
    )


def _parse_results(data: dict, guild_id: int) -> list[SearchResult]:
    results = []
    for msg in data.get("messages", []):
        # Each item is a list — the first element is the matched message
        if not msg:
            continue
        m = msg[0] if isinstance(msg, list) else msg
        content = m.get("content", "").strip()
        if not content:
            continue

        author = m.get("author", {})
        channel_id = m.get("channel_id", "")
        channel_name = _resolve_channel_name(data, channel_id)

        results.append(
            SearchResult(
                message_id=m["id"],
                channel_id=channel_id,
                channel_name=channel_name,
                author=author.get("global_name") or author.get("username", "unknown"),
                content=content,
                timestamp=m.get("timestamp", ""),
                jump_url=f"https://discord.com/channels/{guild_id}/{channel_id}/{m['id']}",
            )
        )
    return results


def _resolve_channel_name(data: dict, channel_id: str) -> str:
    for channel in data.get("channels", []):
        if channel.get("id") == channel_id:
            return channel.get("name", channel_id)
    return channel_id


def format_context(results: list[SearchResult]) -> str:
    """Format search results into a context block for the LLM."""
    if not results:
        return "No relevant messages found."

    lines = []
    for r in results:
        lines.append(
            f"[#{r.channel_name} | {r.author} | {r.timestamp[:10]}]\n{r.content}"
        )
    return "\n\n---\n\n".join(lines)
