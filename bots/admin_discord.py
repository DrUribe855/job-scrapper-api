"""
Admin Discord bot for job-scraper-api.
Sends alerts to admin when scraping errors occur.
"""

import os
import logging
from datetime import datetime
from typing import Optional
from dotenv import load_dotenv

import discord
from discord import Intents

# Load environment variables from .env file
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

logger = logging.getLogger(__name__)


class AdminDiscordBot:
    """Discord bot for sending admin notifications."""

    def __init__(
        self,
        token: Optional[str] = None,
        admin_channel_id: Optional[int] = None,
    ):
        self.token = token or os.getenv("DISCORD_ADMIN_BOT_TOKEN")
        self.admin_channel_id = admin_channel_id or int(
            os.getenv("DISCORD_ADMIN_CHANNEL_ID", "0")
        )
        self.client: Optional[discord.Client] = None
        self.channel: Optional[discord.TextChannel] = None

    def is_configured(self) -> bool:
        """Check if bot is properly configured."""
        return bool(self.token and self.admin_channel_id)

    async def _ensure_ready(self):
        """Ensure bot is connected and channel is available."""
        if self.client is None:
            intents = Intents.default()
            self.client = discord.Client(intents=intents)

            await self.client.login(self.token)

            # Find the channel
            for guild in self.client.guilds:
                channel = guild.get_channel(self.admin_channel_id)
                if channel:
                    self.channel = channel
                    break

    async def send_message(self, content: str) -> bool:
        """Send a message to the admin channel."""
        if not self.is_configured():
            logger.warning("AdminDiscordBot not configured - skipping notification")
            return False

        try:
            await self._ensure_ready()

            if self.channel:
                await self.channel.send(content)
                return True
            return False

        except Exception as e:
            logger.error(f"Failed to send admin notification: {e}")
            return False

    async def send_scrape_error(
        self,
        portal: str,
        error_type: str,
        error_details: str,
        jobs_before_error: int = 0,
    ) -> bool:
        """Send scraping error notification."""
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

        embed = discord.Embed(
            title="🚨 Scraper Error Alert",
            color=discord.Color.red(),
            timestamp=datetime.utcnow(),
        )

        embed.add_field(name="⏰ Time", value=timestamp, inline=True)
        embed.add_field(name="📍 Portal", value=portal, inline=True)
        embed.add_field(name="❌ Error", value=error_type, inline=False)
        embed.add_field(name="📝 Details", value=f"```\n{error_details}\n```", inline=False)
        embed.add_field(
            name="📊 Jobs scraped before error",
            value=str(jobs_before_error),
            inline=True,
        )

        embed.set_footer(text="The scraper will continue with remaining portals.")

        return await self.send_message(embed=embed)

    async def send_scrape_complete(
        self,
        portal: str,
        jobs_new: int,
        jobs_skipped: int,
        duration_seconds: float,
    ) -> bool:
        """Send scraping completion summary."""
        if jobs_new == 0 and jobs_skipped == 0:
            return True  # Skip empty reports

        # Only send if there were issues or significant new jobs
        if jobs_new < 5 and jobs_skipped < 100:
            return True  # Not worth notifying

        embed = discord.Embed(
            title="✅ Scraping Complete",
            color=discord.Color.green(),
            timestamp=datetime.utcnow(),
        )

        embed.add_field(name="📍 Portal", value=portal, inline=True)
        embed.add_field(name="🆕 New jobs", value=str(jobs_new), inline=True)
        embed.add_field(name="⏭️ Skipped", value=str(jobs_skipped), inline=True)
        embed.add_field(name="⏱️ Duration", value=f"{duration_seconds:.1f}s", inline=True)

        return await self.send_message(embed=embed)

    async def send_daily_summary(self, results: list[dict]) -> bool:
        """Send daily summary of all scrapes."""
        timestamp = datetime.utcnow().strftime("%Y-%m-%d")

        embed = discord.Embed(
            title=f"📊 Daily Scrape Summary - {timestamp}",
            color=discord.Color.blue(),
            timestamp=datetime.utcnow(),
        )

        total_new = 0
        total_skipped = 0

        for r in results:
            portal = r.get("portal", "unknown")
            status = r.get("status", "unknown")
            jobs_new = r.get("jobs_new", 0)
            jobs_skipped = r.get("jobs_skipped", 0)

            total_new += jobs_new
            total_skipped += jobs_skipped

            if status == "error":
                embed.add_field(
                    name=f"❌ {portal}",
                    value=f"ERROR - {r.get('error', 'Unknown')}",
                    inline=False,
                )
            else:
                embed.add_field(
                    name=f"✅ {portal}",
                    value=f"+{jobs_new} new, {jobs_skipped} skipped",
                    inline=False,
                )

        embed.add_field(
            name="📈 Totals",
            value=f"{total_new} new, {total_skipped} skipped",
            inline=False,
        )

        return await self.send_message(embed=embed)


# Convenience function
async def get_admin_bot() -> AdminDiscordBot:
    """Get configured admin bot instance."""
    return AdminDiscordBot()
