"""
Tests for scraper/indeed.py - Indeed scraper.
"""

import pytest
import sys
import os
from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scraper.indeed import IndeedScraper


class TestIndeedScraper:
    """Test cases for IndeedScraper."""

    def setup_method(self):
        """Reset singleton before each test."""
        from scraper.db import Database
        Database._instance = None

    def test_init(self):
        """Test IndeedScraper initializes correctly."""
        scraper = IndeedScraper()
        assert scraper.portal_name == "indeed"
        assert scraper.base_url == "https://www.indeed.com"

    def test_get_search_url_keyword_only(self):
        """Test get_search_url with keyword only."""
        scraper = IndeedScraper()
        url = scraper.get_search_url("python", "", 1)
        assert "q=python" in url

    def test_get_search_url_location_only(self):
        """Test get_search_url with location only."""
        scraper = IndeedScraper()
        url = scraper.get_search_url("", "new+york", 1)
        assert "l=" in url
        # URL encoding may vary
        assert "new" in url.lower()

    def test_get_search_url_both(self):
        """Test get_search_url with keyword and location."""
        scraper = IndeedScraper()
        url = scraper.get_search_url("developer", "remote", 1)
        assert "q=developer" in url
        assert "l=remote" in url

    def test_get_search_url_page_2(self):
        """Test get_search_url pagination."""
        scraper = IndeedScraper()
        url = scraper.get_search_url("python", "remote", 2)
        assert "start=10" in url  # Indeed uses 10 jobs per page

    def test_get_search_url_page_5(self):
        """Test get_search_url page 5."""
        scraper = IndeedScraper()
        url = scraper.get_search_url("python", "remote", 5)
        assert "start=40" in url

    def test_get_total_pages_from_pagination(self):
        """Test get_total_pages parses pagination correctly."""
        scraper = IndeedScraper()
        html = '<div id="searchCountPages">Page 1 of 50 jobs</div>'
        pages = scraper.get_total_pages(html)
        # 50 jobs / 10 per page = 5, plus 1 for rounding = 6
        assert pages == 6

    def test_get_total_pages_no_pagination(self):
        """Test get_total_pages returns 1 when no pagination."""
        scraper = IndeedScraper()
        html = "<html><body>No jobs found</body></html>"
        pages = scraper.get_total_pages(html)
        assert pages == 1

    def test_get_total_pages_capped_at_100(self):
        """Test get_total_pages caps at 100 pages."""
        scraper = IndeedScraper()
        html = '<div id="searchCountPages">Page 1 of 5000 jobs</div>'
        pages = scraper.get_total_pages(html)
        assert pages == 100  # Capped

    def test_parse_page_jobs(self, sample_html_indeed):
        """Test parse_page_jobs extracts job cards."""
        scraper = IndeedScraper()
        jobs = scraper.parse_page_jobs(sample_html_indeed)

        assert len(jobs) == 2
        assert jobs[0]["external_id"] == "indeed_abc123"
        assert jobs[0]["title"] == "Senior Python Developer"
        assert jobs[0]["company"] == "Tech Corp"
        assert jobs[0]["location"] == "Remote"
        assert "$80,000" in jobs[0]["salary"]

    def test_parse_indeed_card_complete(self):
        """Test parsing a complete job card."""
        scraper = IndeedScraper()
        html = """
        <div class="job_seen_beacon" data-jk="xyz789">
            <a class="jcs-JobTitle" href="/jobs/view?jk=xyz789">
                Backend Developer
            </a>
            <span class="companyName">BigCorp</span>
            <div class="companyLocation">San Francisco, CA</div>
            <span class="salaryText">$150,000 - $200,000 a year</span>
            <span class="date">7 days ago</span>
            <div class="job-snippet">Great opportunity for backend developer.</div>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("div", class_="job_seen_beacon")

        job = scraper._parse_indeed_card(card)

        assert job["external_id"] == "indeed_xyz789"
        assert job["title"] == "Backend Developer"
        assert job["company"] == "BigCorp"
        assert job["location"] == "San Francisco, CA"
        assert "$150,000" in job["salary"]
        assert "Great opportunity" in job["description"]
        assert job["portal"] == "indeed"

    def test_parse_indeed_card_minimal(self):
        """Test parsing a job card with minimal data."""
        scraper = IndeedScraper()
        html = """
        <div class="job_seen_beacon" data-jk="min123">
            <a class="jcs-JobTitle" href="/jobs/view?jk=min123">
                Junior Dev
            </a>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("div", class_="job_seen_beacon")

        job = scraper._parse_indeed_card(card)

        assert job["external_id"] == "indeed_min123"
        assert job["title"] == "Junior Dev"
        assert job["company"] is None
        assert job["location"] is None

    def test_parse_indeed_card_no_jk(self):
        """Test parsing a card without data-jk returns None."""
        scraper = IndeedScraper()
        html = """
        <div class="job_seen_beacon">
            <a class="jcs-JobTitle">No ID Job</a>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("div", class_="job_seen_beacon")

        job = scraper._parse_indeed_card(card)

        assert job is None

    def test_parse_indeed_date_just_posted(self):
        """Test parsing 'Just posted' date."""
        scraper = IndeedScraper()
        result = scraper._parse_indeed_date("Just posted")
        assert result is not None
        # Should be today or very recent
        assert (datetime.utcnow() - result).days == 0

    def test_parse_indeed_date_today(self):
        """Test parsing 'Today' date."""
        scraper = IndeedScraper()
        result = scraper._parse_indeed_date("Today")
        assert result is not None
        assert (datetime.utcnow() - result).days == 0

    def test_parse_indeed_date_yesterday(self):
        """Test parsing 'Yesterday' date."""
        scraper = IndeedScraper()
        result = scraper._parse_indeed_date("Yesterday")
        assert result is not None
        assert (datetime.utcnow() - result).days == 1

    def test_parse_indeed_date_days_ago(self):
        """Test parsing 'X days ago' date."""
        scraper = IndeedScraper()
        result = scraper._parse_indeed_date("3 days ago")
        assert result is not None
        assert (datetime.utcnow() - result).days == 3

    def test_parse_indeed_date_30_plus_days(self):
        """Test parsing '30+ days ago' date."""
        scraper = IndeedScraper()
        result = scraper._parse_indeed_date("30+ days ago")
        assert result is not None
        assert (datetime.utcnow() - result).days >= 30

    def test_parse_indeed_date_invalid(self):
        """Test parsing invalid date returns None."""
        scraper = IndeedScraper()
        result = scraper._parse_indeed_date("invalid date text")
        assert result is None


class TestIndeedScraperIntegration:
    """Integration tests for IndeedScraper (require DB)."""

    def setup_method(self):
        """Reset singleton before each test."""
        from scraper.db import Database
        Database._instance = None

    @patch("scraper.base.BaseScraper.fetch")
    @patch.object(IndeedScraper, "save_job")
    def test_run_scrapes_and_saves_jobs(self, mock_save, mock_fetch):
        """Test that run() fetches and saves jobs."""
        mock_fetch.return_value = """
        <div class="job_seen_beacon" data-jk="test123">
            <a class="jcs-JobTitle">Python Developer</a>
            <span class="companyName">TestCo</span>
            <div class="companyLocation">Remote</div>
        </div>
        <div id="searchCountPages">Page 1 of 1 jobs</div>
        """
        mock_save.return_value = (True, "Inserted")

        scraper = IndeedScraper()
        result = scraper.run(keyword="python", location="remote", max_pages=1)

        assert result["status"] == "success"
        assert result["jobs_scraped"] >= 1
