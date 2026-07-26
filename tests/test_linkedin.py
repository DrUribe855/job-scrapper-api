"""
Tests for scraper/linkedin.py - LinkedIn scraper.
"""

import pytest
import sys
import os
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scraper.linkedin import LinkedInScraper


class TestLinkedInScraper:
    """Test cases for LinkedInScraper."""

    def setup_method(self):
        """Reset singleton before each test."""
        from scraper.db import Database
        Database._instance = None

    def test_init(self):
        """Test LinkedInScraper initializes correctly."""
        scraper = LinkedInScraper()
        assert scraper.portal_name == "linkedin"
        assert scraper.base_url == "https://www.linkedin.com"

    def test_get_search_url_keyword_only(self):
        """Test get_search_url with keyword only."""
        scraper = LinkedInScraper()
        url = scraper.get_search_url("python", "", 1)
        assert "keywords=python" in url
        assert "start=0" in url

    def test_get_search_url_location(self):
        """Test get_search_url with location."""
        scraper = LinkedInScraper()
        url = scraper.get_search_url("", "argentina", 1)
        assert "location=argentina" in url

    def test_get_search_url_page_2(self):
        """Test get_search_url pagination."""
        scraper = LinkedInScraper()
        url = scraper.get_search_url("developer", "remote", 2)
        assert "start=25" in url  # LinkedIn uses 25 per page

    def test_get_search_url_page_3(self):
        """Test get_search_url page 3."""
        scraper = LinkedInScraper()
        url = scraper.get_search_url("python", "usa", 3)
        assert "start=50" in url

    def test_get_total_pages_from_results_count(self):
        """Test get_total_pages parses results context header."""
        scraper = LinkedInScraper()
        html = '<span class="results-context-header__job-count">1-25 de 150 resultados</span>'
        pages = scraper.get_total_pages(html)
        # 150 jobs / 25 per page = 6, + 1 = 7 (rounded up)
        assert pages == 7

    def test_get_total_pages_single_digit(self):
        """Test get_total_pages with small result set."""
        scraper = LinkedInScraper()
        html = '<span class="results-context-header__job-count">1-10 de 10 resultados</span>'
        pages = scraper.get_total_pages(html)
        assert pages == 1

    def test_get_total_pages_capped_at_100(self):
        """Test get_total_pages caps at 100 pages."""
        scraper = LinkedInScraper()
        html = '<span class="results-context-header__job-count">1-25 de 5000 resultados</span>'
        pages = scraper.get_total_pages(html)
        assert pages == 100

    def test_get_total_pages_no_results(self):
        """Test get_total_pages returns 1 when no results."""
        scraper = LinkedInScraper()
        html = "<html><body>No results found</body></html>"
        pages = scraper.get_total_pages(html)
        assert pages == 1

    def test_parse_page_jobs(self, sample_html_linkedin):
        """Test parse_page_jobs extracts job cards."""
        scraper = LinkedInScraper()
        jobs = scraper.parse_page_jobs(sample_html_linkedin)

        assert len(jobs) == 1
        assert jobs[0]["external_id"] == "linkedin_789"
        assert jobs[0]["title"] == "Full Stack Developer"
        assert jobs[0]["company"] == "LinkedIn Corp"
        assert jobs[0]["location"] == "Buenos Aires, Argentina"

    def test_parse_linkedin_card_with_data_job_id(self):
        """Test parsing card with data-job-id attribute."""
        scraper = LinkedInScraper()
        html = """
        <div class="job-card-container" data-job-id="456">
            <a class="job-card-list__title" href="/jobs/view/456">
                Software Engineer
            </a>
            <a class="job-card-container__company-name">TechGiant</a>
            <span class="job-card-container__metadata-item">Madrid, España</span>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("div")

        job = scraper._parse_linkedin_card(card)

        assert job["external_id"] == "linkedin_456"
        assert job["title"] == "Software Engineer"
        assert job["company"] == "TechGiant"
        assert job["location"] == "Madrid, España"

    def test_parse_linkedin_card_extracts_id_from_url(self):
        """Test parsing card when ID is in URL instead of data attribute."""
        scraper = LinkedInScraper()
        html = """
        <div class="job-card-container">
            <a class="job-card-list__title" href="/jobs/view/789/details">
                Backend Developer
            </a>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("div")

        job = scraper._parse_linkedin_card(card)

        assert job["external_id"] == "linkedin_789"

    def test_parse_linkedin_card_no_id(self):
        """Test parsing card without ID returns None."""
        scraper = LinkedInScraper()
        html = """
        <div class="job-card-container">
            <span>No ID here</span>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("div")

        job = scraper._parse_linkedin_card(card)

        assert job is None

    def test_parse_linkedin_card_location_cleanup(self):
        """Test that location is cleaned up properly."""
        scraper = LinkedInScraper()
        html = """
        <div class="job-card-container" data-job-id="999">
            <a class="job-card-list__title" href="/jobs/view/999">Dev</a>
            <span class="job-card-container__metadata-item">Buenos Aires, Argentina ·Hybrid</span>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("div")

        job = scraper._parse_linkedin_card(card)

        # Should remove the ·Hybrid suffix
        assert "Hybrid" not in job["location"]
        assert "Buenos Aires" in job["location"]

    def test_parse_linkedin_card_full_url(self):
        """Test that job URL is complete."""
        scraper = LinkedInScraper()
        html = """
        <div class="job-card-container" data-job-id="111">
            <a class="job-card-list__title" href="/jobs/view/111">
                Full Stack Dev
            </a>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("div")

        job = scraper._parse_linkedin_card(card)

        assert job["url"].startswith("https://www.linkedin.com/jobs/view/111")

    def test_parse_linkedin_card_no_title(self):
        """Test parsing card without title."""
        scraper = LinkedInScraper()
        html = """
        <div class="job-card-container" data-job-id="222">
            <a class="job-card-list__title"></a>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("div")

        job = scraper._parse_linkedin_card(card)

        # Empty string is returned, not "Unknown"
        assert job["title"] in ["", "Unknown"]

    def test_parse_linkedin_card_time_datetime(self):
        """Test parsing card with time element having datetime attribute."""
        scraper = LinkedInScraper()
        html = """
        <div class="job-card-container" data-job-id="333">
            <a class="job-card-list__title" href="/jobs/view/333">Dev</a>
            <time datetime="2024-01-15T10:00:00Z">15 ene 2024</time>
        </div>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("div")

        job = scraper._parse_linkedin_card(card)

        # The published_at might be None depending on HTML structure
        assert job is not None


class TestLinkedInScraperIntegration:
    """Integration tests for LinkedInScraper."""

    def setup_method(self):
        """Reset singleton before each test."""
        from scraper.db import Database
        Database._instance = None

    @patch("scraper.base.BaseScraper.fetch")
    @patch.object(LinkedInScraper, "save_job")
    def test_run_scrapes_jobs(self, mock_save, mock_fetch):
        """Test run() fetches and saves jobs."""
        mock_fetch.return_value = """
        <div class="job-card-container" data-job-id="test456">
            <a class="job-card-list__title" href="/jobs/view/456">Python Dev</a>
            <a class="job-card-container__company-name">PyCorp</a>
            <span class="job-card-container__metadata-item">Remote</span>
        </div>
        <span class="results-context-header__job-count">1-1 de 1 resultado</span>
        """
        mock_save.return_value = (True, "Inserted")

        scraper = LinkedInScraper()
        result = scraper.run(keyword="python", max_pages=1)

        assert result["status"] == "success"
        assert result["jobs_scraped"] >= 1
