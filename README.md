# Sagebot

A Discord bot that answers questions by searching your server's chat history and synthesizing a response using an LLM. No vector databases, no persistent indexing — Sagebot queries Discord's native search API on demand and builds context dynamically per question.

---

## How it works

When a user invokes `/ask`, Sagebot:

1. Sends the query to Discord's `GET /guilds/{guild.id}/messages/search` endpoint
2. Retrieves the most relevant messages from across the server's history
3. Assembles the results into a context window
4. Passes the context and question to an LLM
5. Returns a synthesized answer with links back to the source messages

---

## Features

- **No indexing infrastructure** — search is handled by Discord's own search index, not a vector DB
- **Per-query context building** — nothing is stored between questions
- **Cross-channel search** — results are drawn from the entire guild, not just one channel
- **Source attribution** — answers link back to the original messages
- **Slash command interface** — invoked via `/ask [your question]`

---

## Requirements

- Python 3.11+
- A Discord bot token with the following permissions:
  - `Read Messages / View Channels`
  - `Read Message History`
  - `Send Messages`
  - `Use Slash Commands`
- The following privileged gateway intents enabled in the Discord Developer Portal:
  - `Message Content Intent`
  - `Server Members Intent`
- An Anthropic API key (or substitute your preferred LLM provider)

---

## Quickstart

### 1. Clone the repo

```bash
git clone https://github.com/yourusername/sagebot.git
cd sagebot
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy the example env file and fill in your credentials:

```bash
cp .env.example .env
```

### 4. Invite the bot to your server

Generate an invite URL in the [Discord Developer Portal](https://discord.com/developers/applications) using the OAuth2 URL generator. Required scopes: `bot` and `applications.commands`. Apply the permissions listed above, then share the URL with anyone who has **Manage Server** permissions on the target server.

### 5. Run the bot

```bash
python bot.py
```

---

## Deployment

The bot runs as a single long-lived Python process — no web server required. The recommended hosting option for quick deployment is [Railway](https://railway.app/):

1. Push your repo to GitHub
2. Create a new Railway project linked to the repo
3. Set your environment variables in the Railway dashboard
4. Deploy — Railway will restart the process automatically on crash

Other suitable platforms: Fly.io, Render, DigitalOcean App Platform.

---

## Project structure

```markdown
sagebot/
├── bot.py              # Entry point — initializes the bot and registers commands
├── search.py           # Discord search API client
├── synthesize.py       # LLM context assembly and answer generation
├── config.py           # Environment variable loading
├── requirements.txt
├── .env.example
└── README.md
```

---

## Configuration

| Variable | Required | Description |
| --- | --- | --- |
| `DISCORD_TOKEN` | Yes | Your bot's token from the Developer Portal |
| `DISCORD_CLIENT_ID` | Yes | Your application's client ID |
| `ANTHROPIC_API_KEY` | Yes | API key for Claude (or swap for another provider) |
| `MAX_SEARCH_RESULTS` | No | Number of messages to retrieve per query (default: `25`) |
| `MODEL` | No | LLM model to use (default: `claude-sonnet-4-5`) |

---

## Discord API notes

Sagebot uses Discord's `GET /guilds/{guild.id}/messages/search` endpoint, which:

- Requires the `READ_MESSAGE_HISTORY` permission
- Requires the `MESSAGE_CONTENT` privileged intent to return message body text
- Returns up to 25 results per call (max offset: 9,975)
- May return a `202` response with `"Index not yet available"` for newly created servers — the response includes a `retry_after` field indicating how long to wait before retrying

---

## Seeding a test server

To generate realistic fake conversation history in a test server for development, use Discord webhooks. A seeding script is included:

```bash
python scripts/seed.py --webhook-url YOUR_WEBHOOK_URL --topic "your topic here"
```

This uses the Anthropic API to generate realistic multi-persona conversations and posts them to the specified channel via webhook. No real user accounts are required and this approach is fully compliant with Discord's Terms of Service.

---

## Limitations

- Search results are limited to content the bot has permission to read
- Discord's search index may lag slightly behind very recent messages
- The `MESSAGE_CONTENT` privileged intent requires verification for bots in 100+ servers
- Context window size limits how many messages can be included per query — long messages are trimmed automatically

---

## Useful Links

- **Discord Developer Portal** — [discord.com/developers/applications](https://discord.com/developers/applications)
- **Discord.py Documentation** — [discordpy.readthedocs.io](https://discordpy.readthedocs.io/)
- **Discord API Reference** — [discord.com/developers/docs/intro](https://discord.com/developers/docs/intro)
  - [Search Guild Messages](https://docs.discord.com/developers/resources/message#search-guild-messages)
- **Anthropic API Documentation** — [docs.anthropic.com](https://docs.anthropic.com/)

---

## License

MIT
