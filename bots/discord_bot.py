"""
Discord Bot for Job Scraper API.
Provides job search and preference management via Discord commands.
"""

import os
import logging
from typing import Optional
from dotenv import load_dotenv

import discord
from discord import app_commands
from discord.ext import commands

from .api_client import get_api_client

# Load environment variables from .env file
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class JobScoutBot(commands.Bot):
    """Discord bot for job scraping using commands.Cog."""

    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents, command_prefix="/")
        self.api = get_api_client()

    async def setup_hook(self):
        """Setup bot commands after initialization."""
        await self.add_cog(JobCommands(self))
        await self.tree.sync()

    async def on_ready(self):
        """Called when bot is ready."""
        logger.info(f"Logged in as {self.user}")
        logger.info(f"Bot is in {len(self.guilds)} guild(s)")


class JobCommands(commands.Cog):
    """Job search commands for the bot."""

    def __init__(self, bot: JobScoutBot):
        self.bot = bot

    @app_commands.command(name="start", description="Register or welcome back")
    async def start(self, interaction: discord.Interaction):
        """Welcome message and registration."""
        discord_id = str(interaction.user.id)
        username = interaction.user.name

        # Check if user exists
        user = self.bot.api.get_user(discord_id)

        if user and not user.get("error"):
            embed = discord.Embed(
                title="👋 Welcome back!",
                description=f"Your preferences are still active, {interaction.user.name}!",
                color=discord.Color.green(),
            )
        else:
            embed = discord.Embed(
                title="🎉 Welcome!",
                description=(
                    f"Hello {interaction.user.name}! You're registered.\n\n"
                    "Use `/set` to configure your job preferences."
                ),
                color=discord.Color.blue(),
            )

        embed.add_field(
            name="Available Commands",
            value=(
                "• `/start` - Register or welcome back\n"
                "• `/set` - Set job preferences\n"
                "• `/prefs` - View your preferences\n"
                "• `/delete` - Remove a preference\n"
                "• `/buscar` - Search jobs now\n"
                "• `/help` - Show all commands"
            ),
            inline=False,
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="help", description="Show all available commands")
    async def help_cmd(self, interaction: discord.Interaction):
        """Show help embed."""
        embed = discord.Embed(
            title="📚 JobScout Commands",
            description="Here are all available commands:",
            color=discord.Color.blue(),
        )

        commands_list = [
            ("/start", "Register or welcome back"),
            ("/set keyword=python location=remote", "Set job preferences"),
            ("/prefs", "View your current preferences"),
            ("/delete <pref_id>", "Remove a preference by ID"),
            ("/buscar", "Search jobs matching your preferences"),
            ("/help", "Show this help message"),
        ]

        for cmd, desc in commands_list:
            embed.add_field(name=cmd, value=desc, inline=False)

        embed.set_footer(text="Use /buscar to find jobs matching your preferences!")

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="set", description="Set job search preferences")
    @app_commands.describe(
        keyword="Job keyword (e.g., python, developer)",
        location="Job location (e.g., remote, Buenos Aires)",
        portal="Portal name (linkedin, indeed, computrabajo)",
        min_salary="Minimum salary (e.g., 50000)",
    )
    async def set_pref(
        self,
        interaction: discord.Interaction,
        keyword: Optional[str] = None,
        location: Optional[str] = None,
        portal: Optional[str] = None,
        min_salary: Optional[str] = None,
    ):
        """Set user preferences."""
        # Acknowledge immediately to avoid Discord timeout (3s limit)
        await interaction.response.defer(ephemeral=True)

        discord_id = str(interaction.user.id)

        # Check if user is registered
        user = self.bot.api.get_user(discord_id)
        if not user or user.get("error"):
            await interaction.followup.send(
                "❌ You're not registered. Use `/start` first!",
                ephemeral=True,
            )
            return

        # Convert portal name to ID
        portal_id = None
        if portal:
            portal_map = {"linkedin": 1, "indeed": 2, "computrabajo": 3}
            portal_id = portal_map.get(portal.lower())

        # Create preference
        result = self.bot.api.create_preference(
            discord_id=discord_id,
            keyword=keyword,
            location=location,
            portal_id=portal_id,
            min_salary=min_salary,
        )

        if result.get("error"):
            await interaction.followup.send(
                f"❌ Error: {result['error']}",
                ephemeral=True,
            )
            return

        embed = discord.Embed(
            title="✅ Preference Saved!",
            description="Your job search preferences have been updated.",
            color=discord.Color.green(),
        )

        fields = []
        if keyword:
            fields.append(("Keyword", keyword))
        if location:
            fields.append(("Location", location))
        if portal:
            fields.append(("Portal", portal))
        if min_salary:
            fields.append(("Min Salary", min_salary))

        for name, value in fields:
            embed.add_field(name=name, value=value, inline=True)

        embed.add_field(
            name="💡 Tip",
            value="Use `/buscar` to search jobs with your new preferences!",
            inline=False,
        )

        await interaction.followup.send(embed=embed, ephemeral=True)

    @app_commands.command(name="prefs", description="View your current preferences")
    async def show_prefs(self, interaction: discord.Interaction):
        """Show user preferences."""
        discord_id = str(interaction.user.id)

        prefs = self.bot.api.get_preferences(discord_id)

        if prefs.get("error"):
            await interaction.response.send_message(
                f"❌ Error: {prefs['error']}",
                ephemeral=True,
            )
            return

        data = prefs.get("data", [])

        if not data:
            embed = discord.Embed(
                title="📋 Your Preferences",
                description="You don't have any preferences set.",
                color=discord.Color.orange(),
            )
            embed.add_field(
                name="💡 Tip",
                value="Use `/set keyword=python location=remote` to set your first preference!",
                inline=False,
            )
        else:
            embed = discord.Embed(
                title="📋 Your Preferences",
                description=f"You have {len(data)} preference(s):",
                color=discord.Color.blue(),
            )

            for pref in data:
                portal_name = ""
                if pref.get("portal"):
                    portal_name = f" ({pref['portal']['name']})"

                value = f"🔍 {pref.get('keyword', 'Any') or 'Any'}"
                if pref.get("location"):
                    value += f" | 📍 {pref['location']}"
                if pref.get("min_salary"):
                    value += f" | 💰 {pref['min_salary']}"
                if portal_name:
                    value += f" | 🌐{portal_name}"

                value += f"\n**ID:** `{pref['id']}`"

                embed.add_field(
                    name=f"Preference {pref['id']}",
                    value=value,
                    inline=False,
                )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="delete", description="Remove a preference")
    @app_commands.describe(pref_id="The preference ID to delete")
    async def delete_pref(
        self,
        interaction: discord.Interaction,
        pref_id: int,
    ):
        """Delete a preference by ID."""
        await interaction.response.defer(ephemeral=True)

        discord_id = str(interaction.user.id)

        result = self.bot.api.delete_preference(discord_id, pref_id)

        if result.get("error"):
            await interaction.followup.send(
                f"❌ Error: {result['error']}",
                ephemeral=True,
            )
            return

        embed = discord.Embed(
            title="🗑️ Preference Removed",
            description=f"Preference `{pref_id}` has been deleted.",
            color=discord.Color.red(),
        )

        await interaction.followup.send(embed=embed, ephemeral=True)

    @app_commands.command(name="buscar", description="Search jobs matching your preferences")
    @app_commands.describe(page="Page number (default: 1)")
    async def buscar(
        self,
        interaction: discord.Interaction,
        page: int = 1,
    ):
        """Search for jobs matching user preferences."""
        discord_id = str(interaction.user.id)

        await interaction.response.send_message(
            "🔍 Searching for jobs...",
            ephemeral=True,
        )

        matches = self.bot.api.get_matches(discord_id, page=page)

        if matches.get("error"):
            await interaction.edit_original_response(
                content=f"❌ Error: {matches['error']}"
            )
            return

        data = matches.get("data", [])
        meta = matches.get("meta", {})
        suggestion = matches.get("suggestion")

        if not data:
            embed = discord.Embed(
                title="😕 No Jobs Found",
                description="No jobs match your preferences right now.",
                color=discord.Color.orange(),
            )
            if suggestion:
                embed.add_field(name="💡", value=suggestion, inline=False)
        else:
            embed = discord.Embed(
                title="💼 Job Matches",
                description=f"Found {meta.get('total', 0)} jobs matching your preferences:",
                color=discord.Color.green(),
            )

            # Show up to 10 jobs per page
            display_jobs = data[:10]
            remaining = len(data) - len(display_jobs)

            for job in display_jobs:
                portal = job.get("portal", {}).get("name", "Unknown")
                title = job.get("title", "Unknown Title")
                company = job.get("company", "Unknown Company")
                location = job.get("location", "Not specified")
                salary = job.get("salary", "Not specified")
                url = job.get("url", "")

                value = f"🏢 **{company}**"
                value += f"\n📍 {location}"
                if salary and salary != "Not specified":
                    value += f"\n💰 {salary}"
                value += f"\n🌐 {portal}"

                if url:
                    value += f"\n[Apply Here]({url})"

                embed.add_field(name=title, value=value, inline=False)

            # Pagination info
            last_page = meta.get("last_page", 1)
            if remaining > 0:
                embed.set_footer(text=f"Showing {len(display_jobs)} of {len(data)} jobs | Use /buscar page:2 for more")
            elif last_page > 1:
                embed.set_footer(text=f"Page {page} of {last_page} | Use /buscar page:{page + 1} for more")

        await interaction.edit_original_response(embed=embed)


def run():
    """Run the Discord bot."""
    token = os.getenv("DISCORD_BOT_TOKEN")

    if not token:
        logger.error("DISCORD_BOT_TOKEN environment variable not set!")
        return

    bot = JobScoutBot()
    bot.run(token)


if __name__ == "__main__":
    run()
