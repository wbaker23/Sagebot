import aiohttp
import discord
from discord import app_commands

import config
from search import search_guild
from synthesize import format_reply, synthesize

intents = discord.Intents.default()
intents.message_content = True
intents.members = True


class SageBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self._session: aiohttp.ClientSession | None = None

    async def setup_hook(self):
        self._session = aiohttp.ClientSession()
        await self.tree.sync()
        print(f"Synced slash commands.")

    async def close(self):
        if self._session:
            await self._session.close()
        await super().close()

    async def on_ready(self):
        if self.user:
            print(f"Sagebot is online as {self.user} (ID: {self.user.id})")
        else:
            print("Sagebot is ready, but user is not yet available.")


bot = SageBot()


@bot.tree.command(name="ask", description="Ask a question about this server's history")
@app_commands.describe(question="What do you want to know?")
async def ask(interaction: discord.Interaction, question: str):
    await interaction.response.defer(thinking=True)

    guild_id = interaction.guild_id
    if not guild_id:
        await interaction.followup.send(
            "This command can only be used inside a server."
        )
        return

    if not bot._session:
        await interaction.followup.send(
            "Bot is not yet initialized. Please try again in a moment."
        )
        return

    try:
        results = await search_guild(bot._session, guild_id, question)
    except PermissionError as e:
        await interaction.followup.send(f"Permission error: {e}")
        return
    except TimeoutError as e:
        await interaction.followup.send(str(e))
        return
    except Exception as e:
        await interaction.followup.send(f"Search failed: {e}")
        return

    if not results:
        await interaction.followup.send(
            f"No relevant messages found for: **{question}**"
        )
        return

    try:
        answer, source_urls = synthesize(question, results)
    except Exception as e:
        await interaction.followup.send(f"Failed to generate answer: {e}")
        return

    reply = format_reply(question, answer, source_urls)

    # Discord messages are capped at 2000 characters
    if len(reply) > 2000:
        reply = reply[:1997] + "..."

    await interaction.followup.send(reply)


bot.run(config.DISCORD_TOKEN)
