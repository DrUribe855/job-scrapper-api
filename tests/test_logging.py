"""
Tests for scraper/logging_config.py - Logging configuration.
"""

import pytest
import sys
import os
import json
import logging
from io import StringIO
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scraper.logging_config import JsonFormatter, HumanFormatter, ScraperLogger, setup_logging


class TestJsonFormatter:
    """Test cases for JsonFormatter."""

    def test_format_basic_log(self):
        """Test basic log formatting."""
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=1,
            msg="Test message",
            args=(),
            exc_info=None,
        )

        result = formatter.format(record)
        parsed = json.loads(result)

        assert parsed["level"] == "INFO"
        assert parsed["message"] == "Test message"
        assert "timestamp" in parsed
        assert parsed["logger"] == "test"

    def test_format_with_extra_fields(self):
        """Test formatting with extra fields."""
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="scraper.linkedin",
            level=logging.INFO,
            pathname="",
            lineno=1,
            msg="Scraped jobs",
            args=(),
            exc_info=None,
        )
        record.portal = "linkedin"
        record.jobs_scraped = 10
        record.jobs_new = 5
        record.jobs_skipped = 5

        result = formatter.format(record)
        parsed = json.loads(result)

        assert parsed["portal"] == "linkedin"
        assert parsed["jobs_scraped"] == 10
        assert parsed["jobs_new"] == 5
        assert parsed["jobs_skipped"] == 5

    def test_format_with_duration(self):
        """Test formatting with duration field."""
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=1,
            msg="Complete",
            args=(),
            exc_info=None,
        )
        record.duration_seconds = 12.5

        result = formatter.format(record)
        parsed = json.loads(result)

        assert parsed["duration_seconds"] == 12.5

    def test_format_with_error(self):
        """Test formatting with error fields."""
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.ERROR,
            pathname="",
            lineno=1,
            msg="Error",
            args=(),
            exc_info=None,
        )
        record.error_type = "HTTPError"
        record.error_details = "404 Not Found"

        result = formatter.format(record)
        parsed = json.loads(result)

        assert parsed["level"] == "ERROR"
        assert parsed["error_type"] == "HTTPError"
        assert parsed["error_details"] == "404 Not Found"


class TestHumanFormatter:
    """Test cases for HumanFormatter."""

    def test_format_basic_log(self):
        """Test basic log formatting."""
        formatter = HumanFormatter()
        record = logging.LogRecord(
            name="scraper.linkedin",
            level=logging.INFO,
            pathname="",
            lineno=1,
            msg="Test message",
            args=(),
            exc_info=None,
        )

        result = formatter.format(record)

        assert "INFO" in result
        assert "Test message" in result
        assert "linkedin" in result  # Logger name appears in output

    def test_format_with_jobs_extra(self):
        """Test formatting with jobs extra fields."""
        formatter = HumanFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=1,
            msg="Complete",
            args=(),
            exc_info=None,
        )
        record.jobs_new = 5
        record.jobs_skipped = 10

        result = formatter.format(record)

        # Extra fields appear at the end of message
        assert "Complete" in result

    def test_format_with_duration(self):
        """Test formatting with duration."""
        formatter = HumanFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=1,
            msg="Complete",
            args=(),
            exc_info=None,
        )
        record.duration_seconds = 5.25

        result = formatter.format(record)

        assert "took=5.25s" in result


class TestScraperLogger:
    """Test cases for ScraperLogger helper class."""

    def test_init(self):
        """Test ScraperLogger initialization."""
        logger = ScraperLogger("linkedin")
        assert logger.logger.name == "linkedin"

    def test_log_scrape_start(self):
        """Test log_scrape_start creates correct log."""
        logger = ScraperLogger("indeed")

        with patch.object(logger.logger, "info") as mock_info:
            logger.log_scrape_start("indeed", "https://indeed.com/jobs?q=python")

            mock_info.assert_called_once()
            call_args = mock_info.call_args
            assert "Starting scrape for indeed" in call_args[0][0]

    def test_log_scrape_complete(self):
        """Test log_scrape_complete creates structured log."""
        logger = ScraperLogger("computrabajo")

        with patch.object(logger.logger, "info") as mock_info:
            logger.log_scrape_complete(
                portal="computrabajo",
                jobs_scraped=20,
                jobs_new=10,
                jobs_skipped=10,
                duration_seconds=15.5,
            )

            mock_info.assert_called_once()
            call_args = mock_info.call_args
            assert "Scraped 20 jobs from computrabajo" in call_args[0][0]

    def test_log_scrape_error(self):
        """Test log_scrape_error creates error log."""
        logger = ScraperLogger("linkedin")

        with patch.object(logger.logger, "error") as mock_error:
            logger.log_scrape_error(
                portal="linkedin",
                error_type="HTTPError",
                error_details="403 Forbidden",
            )

            mock_error.assert_called_once()
            call_args = mock_error.call_args
            assert "Scraper error for linkedin" in call_args[0][0]
            assert "HTTPError" in call_args[0][0]

    def test_log_job_upsert_new(self):
        """Test log_job_upsert for new job."""
        logger = ScraperLogger("indeed")

        with patch.object(logger.logger, "debug") as mock_debug:
            logger.log_job_upsert(
                portal="indeed",
                external_id="abc123",
                is_new=True,
                message="Inserted job abc123 with ID 1",
            )

            mock_debug.assert_called_once()
            call_args = mock_debug.call_args
            assert "[NEW]" in call_args[0][0]
            assert "abc123" in call_args[0][0]

    def test_log_job_upsert_skipped(self):
        """Test log_job_upsert for skipped job."""
        logger = ScraperLogger("linkedin")

        with patch.object(logger.logger, "debug") as mock_debug:
            logger.log_job_upsert(
                portal="linkedin",
                external_id="xyz789",
                is_new=False,
                message="Job xyz789 already exists, skipping",
            )

            mock_debug.assert_called_once()
            call_args = mock_debug.call_args
            assert "[SKIP]" in call_args[0][0]


class TestSetupLogging:
    """Test cases for setup_logging function."""

    def test_setup_logging_defaults(self):
        """Test setup_logging with default settings."""
        # Should not raise
        setup_logging()

        logger = logging.getLogger()
        assert logger.level == logging.INFO

    def test_setup_logging_debug_level(self):
        """Test setup_logging with DEBUG level."""
        setup_logging("DEBUG")

        logger = logging.getLogger()
        assert logger.level == logging.DEBUG

    def test_setup_logging_invalid_level(self):
        """Test setup_logging with invalid level."""
        setup_logging("INVALID")

        logger = logging.getLogger()
        # Should default to INFO
        assert logger.level == logging.INFO

    def test_setup_logging_adds_handler(self):
        """Test setup_logging adds handler."""
        setup_logging()

        logger = logging.getLogger()
        assert len(logger.handlers) == 1

    def test_setup_logging_suppresses_noisy_loggers(self):
        """Test setup_logging suppresses urllib3 and requests."""
        setup_logging()

        assert logging.getLogger("urllib3").level == logging.WARNING
        assert logging.getLogger("requests").level == logging.WARNING
        assert logging.getLogger("pymysql").level == logging.WARNING
