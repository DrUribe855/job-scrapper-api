"""
Logging configuration for job-scraper-api.
Provides structured logging with JSON format for production.
"""

import os
import sys
import logging
import json
from datetime import datetime
from typing import Optional


class JsonFormatter(logging.Formatter):
    """Format logs as JSON for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Add extra fields if present
        if hasattr(record, "portal"):
            log_data["portal"] = record.portal
        if hasattr(record, "jobs_scraped"):
            log_data["jobs_scraped"] = record.jobs_scraped
        if hasattr(record, "jobs_new"):
            log_data["jobs_new"] = record.jobs_new
        if hasattr(record, "jobs_skipped"):
            log_data["jobs_skipped"] = record.jobs_skipped
        if hasattr(record, "duration_seconds"):
            log_data["duration_seconds"] = record.duration_seconds
        if hasattr(record, "error_type"):
            log_data["error_type"] = record.error_type
        if hasattr(record, "error_details"):
            log_data["error_details"] = record.error_details

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data, ensure_ascii=False)


class HumanFormatter(logging.Formatter):
    """Human-readable format for development."""

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        level = record.levelname[:4].upper()
        logger = record.name.split(".")[-1][:12].ljust(12)
        message = record.getMessage()

        extra = ""
        if hasattr(record, "jobs_scraped"):
            extra = f" | new={record.jobs_new} skipped={record.jobs_skipped}"
        if hasattr(record, "duration_seconds"):
            extra += f" | took={record.duration_seconds:.2f}s"

        return f"{timestamp} | {level} | {logger} | {message}{extra}"


def setup_logging(level: Optional[str] = None) -> None:
    """
    Configure logging for the scraper.
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR).
              Defaults to INFO, or DEBUG if DEBUG env var is set.
    """
    log_level = level or os.getenv("LOG_LEVEL", "INFO")
    log_format = os.getenv("LOG_FORMAT", "json" if not sys.stderr.isatty() else "human")

    # Convert string level to logging constant
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    # Remove existing handlers
    root = logging.getLogger()
    for handler in root.handlers[:]:
        root.removeHandler(handler)

    # Create handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(numeric_level)

    # Set formatter based on format preference
    if log_format == "json":
        formatter = JsonFormatter()
    else:
        formatter = HumanFormatter()

    handler.setFormatter(formatter)

    # Configure root logger
    root.setLevel(numeric_level)
    root.addHandler(handler)

    # Suppress noisy third-party loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("pymysql").setLevel(logging.WARNING)


class ScraperLogger:
    """Helper class for structured scraper logging."""

    def __init__(self, name: str):
        self.logger = logging.getLogger(name)

    def log_scrape_start(self, portal: str, url: str):
        self.logger.info(f"Starting scrape for {portal}")

    def log_scrape_complete(
        self,
        portal: str,
        jobs_scraped: int,
        jobs_new: int,
        jobs_skipped: int,
        duration_seconds: float,
    ):
        self.logger.info(
            f"Scraped {jobs_scraped} jobs from {portal}",
            extra={
                "portal": portal,
                "jobs_scraped": jobs_scraped,
                "jobs_new": jobs_new,
                "jobs_skipped": jobs_skipped,
                "duration_seconds": duration_seconds,
            }
        )

    def log_scrape_error(self, portal: str, error_type: str, error_details: str):
        self.logger.error(
            f"Scraper error for {portal}: {error_type}",
            extra={
                "portal": portal,
                "error_type": error_type,
                "error_details": error_details,
            }
        )

    def log_job_upsert(self, portal: str, external_id: str, is_new: bool, message: str):
        action = "NEW" if is_new else "SKIP"
        self.logger.debug(f"[{action}] {portal}/{external_id}: {message}")
