#!/usr/bin/env python3
"""
Discord Bot CLI for job-scraper-api.

Usage:
    python run.py --bot=discord           # Run Discord bot
    python run.py --bot=discord --admin   # Run Discord admin bot
    python run.py --test-api             # Test API connection

Environment Variables:
    DISCORD_BOT_TOKEN - Bot token from Discord Developer Portal
    DISCORD_ADMIN_BOT_TOKEN - Admin bot token (for alerts)
    DISCORD_ADMIN_CHANNEL_ID - Channel ID for admin alerts
    API_BASE_URL - Base URL for the Job Scraper API
"""

import argparse
import asyncio
import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bots.api_client import get_api_client


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Discord Bot CLI for Job Scraper API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--bot",
        type=str,
        default="discord",
        choices=["discord", "admin"],
        help="Bot to run: discord (user bot) or admin (alerts)",
    )

    parser.add_argument(
        "--test-api",
        action="store_true",
        help="Test API connection and exit",
    )

    return parser.parse_args()


def test_api() -> bool:
    """Test API connection."""
    print("Testing API connection...")
    try:
        api = get_api_client()
        health = api.get_health()

        if health.get("status") == "ok":
            print(f"✅ API connected successfully: {health}")
            return True
        else:
            print(f"⚠️ API returned: {health}")
            return True  # Not an error, just warning

    except Exception as e:
        print(f"❌ API connection failed: {e}")
        return False


def run_discord_bot():
    """Run the Discord user bot."""
    from bots.discord_bot import run as discord_run

    print("Starting Discord bot...")
    discord_run()


async def run_admin_bot():
    """Run the Discord admin bot."""
    from bots.admin_discord import AdminDiscordBot

    print("Starting Discord admin bot...")
    bot = AdminDiscordBot()

    if not bot.is_configured():
        print("❌ Admin bot not configured. Set DISCORD_ADMIN_BOT_TOKEN and DISCORD_ADMIN_CHANNEL_ID")
        return

    await bot.send_message("✅ **Admin Bot Connected**\n\nThis bot will receive scraper error alerts.")
    print("Admin bot is running. Press Ctrl+C to stop.")

    # Keep running
    try:
        while True:
            await asyncio.sleep(3600)  # Sleep for 1 hour
    except KeyboardInterrupt:
        print("\nShutting down...")


def main():
    """Main entry point."""
    args = parse_args()

    if args.test_api:
        success = test_api()
        sys.exit(0 if success else 1)

    if args.bot == "discord":
        run_discord_bot()
    elif args.bot == "admin":
        asyncio.run(run_admin_bot())


if __name__ == "__main__":
    main()
