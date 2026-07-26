"""
Tests for scraper/base.py - BaseScraper class.
"""

import pytest
import sys
import os
from unittest.mock import MagicMock, patch, PropertyMock, Mock
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scraper.base import BaseScraper


class ConcreteScraper(BaseScraper):
    """Concrete implementation of BaseScraper for testing."""

    @property
    def base_url(self):
        return "https://example.com"

    def get_search_url(self, keyword: str, location: str, page: int = 1) -> str:
        return f"{self.base_url}/jobs?q={keyword}&l={location}&page={page}"

    def parse_job_card(self, element) -> dict:
        return {
            "external_id": "test_123",
            "title": "Test Job",
            "company": "Test Co",
            "location": "Test City",
            "salary": "$50k",
            "description": "A test job",
            "url": "https://example.com/job/123",
            "published_at": None,
        }

    def get_total_pages(self, html: str) -> int:
        return 3

    def parse_page_jobs(self, html: str) -> list[dict]:
        return [self.parse_job_card(None)]


class TestBaseScraper:
    """Test cases for BaseScraper."""

    def setup_method(self):
        """Reset singleton before each test."""
        from scraper.db import Database
        Database._instance = None

    def test_init_sets_portal_name(self):
        """Test __init__ sets portal name."""
        scraper = ConcreteScraper("test_portal")
        assert scraper.portal_name == "test_portal"

    def test_init_creates_db_instance(self):
        """Test __init__ creates database instance."""
        scraper = ConcreteScraper("test_portal")
        assert scraper.db is not None

    def test_get_portal_id_caches_result(self):
        """Test get_portal_id caches the portal ID."""
        scraper = ConcreteScraper("test_portal")
        scraper.portal_id = None

        mock_db = MagicMock()
        mock_db.get_portal_id.return_value = 42
        scraper.db = mock_db

        result1 = scraper.get_portal_id()
        result2 = scraper.get_portal_id()

        assert result1 == 42
        assert result2 == 42
        mock_db.get_portal_id.assert_called_once()  # Called only once (cached)

    def test_get_portal_id_uses_cache(self):
        """Test get_portal_id uses cached portal_id."""
        scraper = ConcreteScraper("test_portal")
        scraper.portal_id = 99

        mock_db = MagicMock()
        scraper.db = mock_db

        result = scraper.get_portal_id()
        assert result == 99
        mock_db.get_portal_id.assert_not_called()  # Should not call DB

    @patch("scraper.base.requests.Session")
    def test_get_session_creates_session(self, mock_session_class):
        """Test get_session creates a new session."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session

        scraper = ConcreteScraper("test_portal")
        scraper._session = None

        session = scraper.get_session()

        mock_session_class.assert_called_once()
        assert session is mock_session

    @patch("scraper.base.requests.Session")
    def test_get_session_reuses_session(self, mock_session_class):
        """Test get_session reuses existing session."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session

        scraper = ConcreteScraper("test_portal")
        scraper._session = mock_session  # Already has session

        session = scraper.get_session()

        mock_session_class.assert_not_called()  # Should not create new
        assert session is mock_session

    @patch("scraper.base.requests.Session")
    @patch("scraper.base.time.sleep")
    def test_fetch_success(self, mock_sleep, mock_session_class):
        """Test fetch returns HTML on success."""
        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "<html>Test</html>"
        mock_response.raise_for_status = MagicMock()
        mock_session.get.return_value = mock_response
        mock_session.headers = {"User-Agent": "test"}
        mock_session_class.return_value = mock_session

        scraper = ConcreteScraper("test_portal")
        scraper._session = None

        result = scraper.fetch("https://example.com/jobs")

        assert result == "<html>Test</html>"
        mock_session.get.assert_called_once_with("https://example.com/jobs", timeout=30)

    @patch("scraper.base.requests.Session")
    @patch("scraper.base.time.sleep")
    def test_fetch_handles_http_error(self, mock_sleep, mock_session_class):
        """Test fetch returns None on HTTP error."""
        import requests

        mock_session = MagicMock()
        mock_response = Mock()
        mock_response.status_code = 404
        mock_session.get.side_effect = requests.exceptions.HTTPError(response=mock_response)
        mock_session.headers = {"User-Agent": "test"}
        mock_session_class.return_value = mock_session

        scraper = ConcreteScraper("test_portal")
        scraper._session = None

        result = scraper.fetch("https://example.com/jobs")

        assert result is None

    @patch("scraper.base.requests.Session")
    @patch("scraper.base.time.sleep")
    def test_fetch_handles_connection_error(self, mock_sleep, mock_session_class):
        """Test fetch returns None on connection error."""
        import requests

        mock_session = MagicMock()
        mock_session.get.side_effect = requests.exceptions.ConnectionError("Failed")
        mock_session.headers = {"User-Agent": "test"}
        mock_session_class.return_value = mock_session

        scraper = ConcreteScraper("test_portal")
        scraper._session = None

        result = scraper.fetch("https://example.com/jobs")

        assert result is None

    @patch("scraper.base.requests.Session")
    @patch("scraper.base.time.sleep")
    def test_fetch_handles_timeout(self, mock_sleep, mock_session_class):
        """Test fetch returns None on timeout."""
        import requests

        mock_session = MagicMock()
        mock_session.get.side_effect = requests.exceptions.Timeout("Timed out")
        mock_session.headers = {"User-Agent": "test"}
        mock_session_class.return_value = mock_session

        scraper = ConcreteScraper("test_portal")
        scraper._session = None

        result = scraper.fetch("https://example.com/jobs")

        assert result is None

    def test_rotate_proxy_no_env(self):
        """Test rotate_proxy returns None when no PROXY_LIST env var."""
        with patch.dict(os.environ, {}, clear=True):
            scraper = ConcreteScraper("test_portal")
            result = scraper.rotate_proxy()
            assert result is None

    def test_rotate_proxy_with_list(self):
        """Test rotate_proxy returns random proxy from list."""
        with patch.dict(os.environ, {"PROXY_LIST": "http://proxy1:8080,http://proxy2:8080"}):
            scraper = ConcreteScraper("test_portal")
            result = scraper.rotate_proxy()
            assert result in ["http://proxy1:8080", "http://proxy2:8080"]

    def test_save_job_success(self):
        """Test save_job successfully saves a job."""
        scraper = ConcreteScraper("test_portal")
        scraper.portal_id = None

        mock_db = MagicMock()
        mock_db.get_portal_id.return_value = 1
        mock_db.upsert_job.return_value = (True, "Inserted job 123 with ID 1")
        scraper.db = mock_db

        job_data = {
            "external_id": "test_123",
            "title": "Test Job",
            "company": "Test Co",
            "location": "Test City",
            "salary": "$50k",
            "description": "A test job",
            "url": "https://example.com/job/123",
        }

        is_new, message = scraper.save_job(job_data)

        assert is_new is True
        mock_db.upsert_job.assert_called_once()

    def test_save_job_portal_not_found(self):
        """Test save_job returns error when portal not found."""
        scraper = ConcreteScraper("test_portal")
        scraper.portal_id = None

        mock_db = MagicMock()
        mock_db.get_portal_id.return_value = None
        scraper.db = mock_db

        job_data = {
            "external_id": "test_123",
            "title": "Test Job",
        }

        is_new, message = scraper.save_job(job_data)

        assert is_new is False
        assert "not found" in message

    @patch.object(BaseScraper, "scrape_search_results")
    def test_run_success(self, mock_scrape):
        """Test run completes successfully."""
        scraper = ConcreteScraper("test_portal")
        scraper.portal_id = 1

        mock_db = MagicMock()
        mock_db.upsert_job.return_value = (True, "Inserted")
        scraper.db = mock_db

        mock_scrape.return_value = [
            {"external_id": "job1", "title": "Job 1"},
            {"external_id": "job2", "title": "Job 2"},
        ]

        result = scraper.run(keyword="python", location="remote", max_pages=2)

        assert result["portal"] == "test_portal"
        assert result["status"] == "success"
        assert result["jobs_scraped"] == 2
        assert result["jobs_new"] == 2
        assert result["jobs_skipped"] == 0
        assert "duration" in result

    def test_run_portal_not_found(self):
        """Test run handles missing portal gracefully."""
        scraper = ConcreteScraper("test_portal")
        scraper.portal_id = None

        mock_db = MagicMock()
        mock_db.get_portal_id.return_value = None
        scraper.db = mock_db

        result = scraper.run()

        assert result["status"] == "error"
        assert result["error"] == "Portal not found"

    def test_close_with_session(self):
        """Test close() closes session."""
        scraper = ConcreteScraper("test_portal")
        mock_session = MagicMock()
        scraper._session = mock_session

        scraper.close()

        mock_session.close.assert_called_once()
        assert scraper._session is None

    def test_close_without_session(self):
        """Test close() handles None session gracefully."""
        scraper = ConcreteScraper("test_portal")
        scraper._session = None

        # Should not raise
        scraper.close()


class TestUserAgentRotation:
    """Test User-Agent rotation in BaseScraper."""

    def setup_method(self):
        """Reset singleton before each test."""
        from scraper.db import Database
        Database._instance = None

    @patch("scraper.base.random.choice")
    @patch("scraper.base.requests.Session")
    @patch("scraper.base.time.sleep")
    def test_fetch_rotates_user_agent(self, mock_sleep, mock_session_class, mock_choice):
        """Test that fetch rotates User-Agent between requests."""
        mock_choice.return_value = "Test-Agent/1.0"
        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "<html>Test</html>"
        mock_response.raise_for_status = MagicMock()
        mock_session.get.return_value = mock_response
        mock_session.headers = {}
        mock_session_class.return_value = mock_session

        scraper = ConcreteScraper("test_portal")
        scraper._session = None

        scraper.fetch("https://example.com/page1")
        scraper.fetch("https://example.com/page2")

        # Called 2 times: once in __init__ for session headers, once per fetch
        assert mock_choice.call_count >= 2
