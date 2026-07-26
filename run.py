#!/usr/bin/env python3
"""
Job Scraper CLI for job-scraper-api.

Usage:
    python run.py --portal=all              # Scrape all portals
    python run.py --portal=linkedin          # Scrape only LinkedIn
    python run.py --portal=linkedin,indeed   # Scrape specific portals
    python run.py --keyword=python --location=remote  # Custom search
    python run.py --test                     # Test database connection

Environment Variables:
    DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS
    TELEGRAM_BOT_TOKEN, ADMIN_TELEGRAM_ID
    LOG_LEVEL (DEBUG, INFO, WARNING, ERROR)
    LOG_FORMAT (json, human)
    PROXY_LIST (comma-separated proxy URLs)
"""

import argparse
import sys
import os
from datetime import datetime

# Add scraper directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scraper.logging_config import setup_logging
from scraper.db import get_db
from scraper.bot import get_admin_bot


# Import scrapers
from scraper.linkedin import LinkedInScraper
from scraper.indeed import IndeedScraper
from scraper.computrabajo import CompuTrabajoScraper


SCRAPERS = {
    "linkedin": LinkedInScraper,
    "indeed": IndeedScraper,
    "computrabajo": CompuTrabajoScraper,
}


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Job Scraper CLI - Scrape jobs from multiple portals",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--portal",
        type=str,
        default="all",
        help="Portal to scrape: all, linkedin, indeed, computrabajo, or comma-separated list",
    )

    parser.add_argument(
        "--keyword",
        type=str,
        default="",
        help="Job search keyword",
    )

    parser.add_argument(
        "--location",
        type=str,
        default="",
        help="Job location",
    )

    parser.add_argument(
        "--max-pages",
        type=int,
        default=5,
        help="Maximum pages to scrape per portal (default: 5)",
    )

    parser.add_argument(
        "--test",
        action="store_true",
        help="Test database connection and exit",
    )

    parser.add_argument(
        "--test-bot",
        action="store_true",
        help="Test admin bot connection and exit",
    )

    return parser.parse_args()


def test_database() -> bool:
    """Test database connection."""
    print("Testing database connection...")
    try:
        db = get_db()
        conn = db.connect()

        # Test query
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1 as test")
            result = cursor.fetchone()
            assert result["test"] == 1

        # Get portals
        portals = db.get_portals()
        print(f"✅ Database connected successfully")
        print(f"   Found {len(portals)} active portals:")
        for p in portals:
            print(f"   - {p['name']} ({p['base_url']})")

        return True

    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False


def test_bot() -> bool:
    """Test admin bot connection."""
    print("Testing admin bot connection...")
    try:
        bot = get_admin_bot()
        if bot.send_test_connection():
            print("✅ Admin bot configured and working")
            return True
        else:
            print("❌ Admin bot not configured or failed to send")
            return False
    except Exception as e:
        print(f"❌ Admin bot test failed: {e}")
        return False


def scrape_portal(
    scraper_class,
    keyword: str,
    location: str,
    max_pages: int,
) -> dict:
    """
    Scrape a single portal and handle errors.
    
    Returns:
        dict with status, stats, and error info
    """
    scraper = scraper_class()
    result = {
        "portal": scraper.portal_name,
        "status": "success",
        "jobs_scraped": 0,
        "jobs_new": 0,
        "jobs_skipped": 0,
        "duration": 0,
        "error": None,
    }

    try:
        stats = scraper.run(
            keyword=keyword,
            location=location,
            max_pages=max_pages,
        )
        result.update(stats)

    except Exception as e:
        result["status"] = "error"
        result["error"] = f"{type(e).__name__}: {str(e)}"

    finally:
        scraper.close()

    return result


def run_scrape(portal: str, keyword: str, location: str, max_pages: int) -> list[dict]:
    """
    Run scrape for specified portal(s).
    
    Returns:
        List of result dicts for each portal
    """
    # Determine which portals to scrape
    if portal == "all":
        portals_to_scrape = list(SCRAPERS.keys())
    else:
        portals_to_scrape = [p.strip() for p in portal.split(",")]

    # Validate portals
    invalid = [p for p in portals_to_scrape if p not in SCRAPERS]
    if invalid:
        print(f"❌ Unknown portals: {', '.join(invalid)}")
        print(f"   Valid portals: {', '.join(SCRAPERS.keys())}")
        return []

    results = []

    print(f"\n🚀 Starting scrape for: {', '.join(portals_to_scrape)}")
    print(f"   Keyword: {keyword or '(none)'}")
    print(f"   Location: {location or '(none)'}")
    print(f"   Max pages: {max_pages}")
    print()

    for portal_name in portals_to_scrape:
        scraper_class = SCRAPERS[portal_name]
        print(f"\n{'='*50}")
        print(f"📍 Scraping: {portal_name.upper()}")
        print(f"{'='*50}")

        result = scrape_portal(scraper_class, keyword, location, max_pages)
        results.append(result)

        # Print summary
        if result["status"] == "success":
            print(
                f"✅ {portal_name}: "
                f"+{result['jobs_new']} new, "
                f"{result['jobs_skipped']} skipped, "
                f"{result['duration']:.2f}s"
            )

            # Notify admin of successful scrape (optional)
            bot = get_admin_bot()
            if bot.is_configured():
                bot.send_scrape_complete(
                    portal_name,
                    result["jobs_new"],
                    result["jobs_skipped"],
                    result["duration"],
                )

        else:
            print(f"❌ {portal_name}: {result['error']}")

            # Notify admin of error
            bot = get_admin_bot()
            if bot.is_configured():
                bot.send_scrape_error(
                    portal_name,
                    type(result["error"]).__name__ if isinstance(result["error"], Exception) else "Error",
                    str(result["error"]),
                    result.get("jobs_scraped", 0),
                )

    return results


def print_summary(results: list[dict]):
    """Print final summary of all scrapes."""
    print(f"\n{'='*50}")
    print("📊 SCRAPE SUMMARY")
    print(f"{'='*50}")

    total_new = 0
    total_skipped = 0
    errors = 0

    for r in results:
        portal = r.get("portal", "unknown")
        if r.get("status") == "error":
            print(f"❌ {portal}: ERROR - {r.get('error')}")
            errors += 1
        else:
            new = r.get("jobs_new", 0)
            skipped = r.get("jobs_skipped", 0)
            total_new += new
            total_skipped += skipped
            print(f"✅ {portal}: +{new} new, {skipped} skipped")

    print(f"\n📈 Total: +{total_new} new, {total_skipped} skipped, {errors} errors")

    # Send daily summary to admin
    bot = get_admin_bot()
    if bot.is_configured() and results:
        bot.send_daily_summary(results)


def main():
    """Main entry point."""
    args = parse_args()

    # Setup logging
    setup_logging(args.log_level if hasattr(args, "log_level") else None)

    # Handle test modes
    if args.test:
        success = test_database()
        sys.exit(0 if success else 1)

    if args.test_bot:
        success = test_bot()
        sys.exit(0 if success else 1)

    # Run scrape
    start_time = datetime.now()
    results = run_scrape(args.portal, args.keyword, args.location, args.max_pages)

    if results:
        print_summary(results)

    total_time = (datetime.now() - start_time).total_seconds()
    print(f"\n⏱️ Total time: {total_time:.2f}s")

    # Exit with error code if any scrape failed
    has_errors = any(r.get("status") == "error" for r in results)
    sys.exit(1 if has_errors else 0)


if __name__ == "__main__":
    main()
