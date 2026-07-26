"""
Admin notification bot for job-scraper-api.
Sends alerts to admin via Telegram when scraping errors occur.
"""

import os
import logging
from datetime import datetime
from typing import Optional

import requests


logger = logging.getLogger(__name__)


class AdminBot:
    """
    Telegram bot for sending admin notifications.
    
    Used when scraping fails or requires attention.
    """

    def __init__(self, token: Optional[str] = None, admin_chat_id: Optional[str] = None):
        self.token = token or os.getenv("TELEGRAM_BOT_TOKEN")
        self.admin_chat_id = admin_chat_id or os.getenv("ADMIN_TELEGRAM_ID")
        self.api_url = f"https://api.telegram.org/bot{self.token}" if self.token else None

    def is_configured(self) -> bool:
        """Check if bot is properly configured."""
        return bool(self.token and self.admin_chat_id)

    def send_message(self, text: str, parse_mode: str = "Markdown") -> bool:
        """
        Send a message to the admin.
        
        Args:
            text: Message text (supports Markdown formatting)
            parse_mode: "Markdown" or "HTML"
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self.is_configured():
            logger.warning("AdminBot not configured - skipping notification")
            return False

        try:
            response = requests.post(
                f"{self.api_url}/sendMessage",
                json={
                    "chat_id": self.admin_chat_id,
                    "text": text,
                    "parse_mode": parse_mode,
                },
                timeout=10,
            )
            response.raise_for_status()
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to send admin notification: {e}")
            return False

    def send_scrape_error(
        self,
        portal: str,
        error_type: str,
        error_details: str,
        jobs_before_error: int = 0,
    ) -> bool:
        """
        Send scraping error notification.
        
        Args:
            portal: Portal name that failed
            error_type: Type of error (HTTPError, ConnectionError, etc.)
            error_details: Detailed error message
            jobs_before_error: Number of jobs scraped before the error
            
        Returns:
            True if sent successfully
        """
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

        message = f"""
🚨 *Scraper Error Alert*

⏰ *Time:* {timestamp}
📍 *Portal:* {portal}
❌ *Error:* {error_type}

📝 *Details:*
```
{error_details}
```

📊 *Jobs scraped before error:* {jobs_before_error}

The scraper will continue with remaining portals.
""".strip()

        return self.send_message(message)

    def send_scrape_complete(
        self,
        portal: str,
        jobs_new: int,
        jobs_skipped: int,
        duration_seconds: float,
    ) -> bool:
        """
        Send scraping completion summary (optional - for monitoring).
        
        Args:
            portal: Portal name
            jobs_new: New jobs inserted
            jobs_skipped: Existing jobs skipped
            duration_seconds: Time taken
            
        Returns:
            True if sent successfully
        """
        if jobs_new == 0 and jobs_skipped == 0:
            return True  # Skip empty reports

        # Only send if there were issues or significant new jobs
        if jobs_new < 5 and jobs_skipped < 100:
            return True  # Not worth notifying

        message = f"""
✅ *Scraping Complete*

📍 *Portal:* {portal}
🆕 *New jobs:* {jobs_new}
⏭️ *Skipped:* {jobs_skipped}
⏱️ *Duration:* {duration_seconds:.1f}s
""".strip()

        return self.send_message(message)

    def send_daily_summary(self, results: list[dict]) -> bool:
        """
        Send daily summary of all scrapes.
        
        Args:
            results: List of dicts with portal, status, jobs_new, jobs_skipped, duration
            
        Returns:
            True if sent successfully
        """
        timestamp = datetime.utcnow().strftime("%Y-%m-%d")

        lines = [f"📊 *Daily Scrape Summary - {timestamp}*\n"]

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
                lines.append(f"❌ {portal}: ERROR - {r.get('error', 'Unknown')}")
            else:
                lines.append(f"✅ {portal}: +{jobs_new} new, {jobs_skipped} skipped")

        lines.append(f"\n📈 *Totals:* {total_new} new, {total_skipped} skipped")

        return self.send_message("\n".join(lines))

    def test_connection(self) -> bool:
        """
        Test if bot can send messages.
        
        Returns:
            True if test message sent successfully
        """
        return self.send_message("✅ *AdminBot Connected*\n\nThis bot will receive scraper error alerts.")


# Convenience function
def get_admin_bot() -> AdminBot:
    """Get configured admin bot instance."""
    return AdminBot()
