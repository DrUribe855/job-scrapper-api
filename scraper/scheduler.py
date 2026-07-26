"""
Scheduler for job-scraper-api.
Runs the scraper at configured intervals and sends notifications on completion.
"""

import os
import sys
import asyncio
import logging
from datetime import datetime
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper.logging_config import setup_logging
from scraper.linkedin import LinkedInScraper
from scraper.indeed import IndeedScraper
from scraper.computrabajo import CompuTrabajoScraper

# Load .env from scraper directory
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

logger = logging.getLogger(__name__)

# Portal scrapers
SCRAPERS = {
    "linkedin": LinkedInScraper,
    "indeed": IndeedScraper,
    "computrabajo": CompuTrabajoScraper,
}


async def run_scrape_for_portal(scraper_class, portal_name: str, keyword: str = "", location: str = "", max_pages: int = 5) -> dict:
    """Run scrape for a single portal."""
    import time

    logger.info(f"Starting scrape for {portal_name}")

    start_time = time.time()
    scraper = scraper_class()

    try:
        # Run the scraper
        result = scraper.run(keyword=keyword, location=location, max_pages=max_pages)
        duration = time.time() - start_time

        return {
            "portal": portal_name,
            "status": "success",
            "jobs_scraped": result.get("jobs_scraped", 0),
            "jobs_new": result.get("jobs_new", 0),
            "jobs_skipped": result.get("jobs_skipped", 0),
            "duration": duration,
            "error": None,
        }

    except Exception as e:
        logger.error(f"Error scraping {portal_name}: {e}")
        duration = time.time() - start_time

        return {
            "portal": portal_name,
            "status": "error",
            "jobs_scraped": 0,
            "jobs_new": 0,
            "jobs_skipped": 0,
            "duration": duration,
            "error": str(e),
        }

    finally:
        scraper.close()


async def run_all(portals: list[str] = None, keyword: str = "", location: str = "", max_pages: int = 5) -> list[dict]:
    """
    Run scrape for all configured portals.

    Args:
        portals: List of portal names to scrape. If None, scrapes all.
        keyword: Search keyword
        location: Search location
        max_pages: Maximum pages per portal

    Returns:
        List of result dicts for each portal
    """
    setup_logging()

    logger.info("=" * 50)
    logger.info("Starting scheduled scrape")
    logger.info(f"Time: {datetime.utcnow().isoformat()}Z")
    logger.info("=" * 50)

    # Default to all portals
    if portals is None:
        portals = list(SCRAPERS.keys())

    # Run all scrapers concurrently
    tasks = []
    for portal_name in portals:
        if portal_name not in SCRAPERS:
            logger.warning(f"Unknown portal: {portal_name}, skipping")
            continue

        scraper_class = SCRAPERS[portal_name]
        task = run_scrape_for_portal(scraper_class, portal_name, keyword, location, max_pages)
        tasks.append(task)

    # Wait for all to complete
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Process results
    processed_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            portal_name = portals[i] if i < len(portals) else "unknown"
            processed_results.append({
                "portal": portal_name,
                "status": "error",
                "jobs_scraped": 0,
                "jobs_new": 0,
                "jobs_skipped": 0,
                "duration": 0,
                "error": str(result),
            })
        else:
            processed_results.append(result)

    # Log summary
    total_new = sum(r.get("jobs_new", 0) for r in processed_results)
    total_skipped = sum(r.get("jobs_skipped", 0) for r in processed_results)
    errors = sum(1 for r in processed_results if r.get("status") == "error")

    logger.info("=" * 50)
    logger.info("Scrape completed")
    logger.info(f"Total new: {total_new}, skipped: {total_skipped}, errors: {errors}")
    logger.info("=" * 50)

    # Send admin notification if configured
    await send_admin_notification(processed_results)

    return processed_results


async def send_admin_notification(results: list[dict]):
    """Send completion notification to admin."""
    try:
        from bots.admin_discord import AdminDiscordBot

        admin_bot = AdminDiscordBot()
        if admin_bot.is_configured():
            await admin_bot.send_daily_summary(results)
            logger.info("Admin notification sent")
    except Exception as e:
        logger.warning(f"Failed to send admin notification: {e}")


def main():
    """CLI entry point for scheduler."""
    import argparse

    parser = argparse.ArgumentParser(description="Job Scraper Scheduler")
    parser.add_argument(
        "--portals",
        type=str,
        default="all",
        help="Portals to scrape (comma-separated or 'all')",
    )
    parser.add_argument("--keyword", type=str, default="", help="Search keyword")
    parser.add_argument("--location", type=str, default="", help="Search location")
    parser.add_argument("--max-pages", type=int, default=5, help="Max pages per portal")

    args = parser.parse_args()

    # Parse portals
    if args.portals == "all":
        portals = None
    else:
        portals = [p.strip() for p in args.portals.split(",")]

    # Run
    results = asyncio.run(run_all(portals=portals, keyword=args.keyword, location=args.location, max_pages=args.max_pages))

    # Exit with error if any failed
    has_errors = any(r.get("status") == "error" for r in results)
    sys.exit(1 if has_errors else 0)


if __name__ == "__main__":
    main()
