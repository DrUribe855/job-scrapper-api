"""
Tests for scraper/computrabajo.py - CompuTrabajo scraper.
"""

import pytest
import sys
import os
from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scraper.computrabajo import CompuTrabajoScraper


class TestCompuTrabajoScraper:
    """Test cases for CompuTrabajoScraper."""

    def setup_method(self):
        """Reset singleton before each test."""
        from scraper.db import Database
        Database._instance = None

    def test_init(self):
        """Test CompuTrabajoScraper initializes correctly."""
        scraper = CompuTrabajoScraper()
        assert scraper.portal_name == "computrabajo"
        assert scraper.base_url == "https://www.computrabajo.com"

    def test_get_search_url_page_1_keyword(self):
        """Test get_search_url first page with keyword."""
        scraper = CompuTrabajoScraper()
        url = scraper.get_search_url("python", "", 1)
        assert "k-python" in url
        assert "p-1" not in url  # No pagination on first page

    def test_get_search_url_page_1_location(self):
        """Test get_search_url first page with location."""
        scraper = CompuTrabajoScraper()
        url = scraper.get_search_url("", "buenos+aires", 1)
        # URL encoding converts + to %2B
        assert "l-buenos" in url

    def test_get_search_url_page_1_both(self):
        """Test get_search_url first page with keyword and location."""
        scraper = CompuTrabajoScraper()
        url = scraper.get_search_url("developer", "argentina", 1)
        assert "k-developer" in url
        assert "l-argentina" in url

    def test_get_search_url_page_2(self):
        """Test get_search_url second page."""
        scraper = CompuTrabajoScraper()
        url = scraper.get_search_url("python", "", 2)
        assert "p=2" in url

    def test_get_search_url_no_params_page_1(self):
        """Test get_search_url with no params returns default."""
        scraper = CompuTrabajoScraper()
        url = scraper.get_search_url("", "", 1)
        assert "trabajo-en-argentina" in url

    def test_get_total_pages_from_pagination(self):
        """Test get_total_pages parses pagination links."""
        scraper = CompuTrabajoScraper()
        html = """
        <nav class="pagination">
            <a class="page" href="?p=1">1</a>
            <a class="page" href="?p=2">2</a>
            <a class="page" href="?p=3">3</a>
        </nav>
        """
        pages = scraper.get_total_pages(html)
        assert pages == 3

    def test_get_total_pages_no_pagination(self):
        """Test get_total_pages returns 1 when no pagination."""
        scraper = CompuTrabajoScraper()
        html = "<html><body>Only one page</body></html>"
        pages = scraper.get_total_pages(html)
        assert pages == 1

    def test_parse_page_jobs(self, sample_html_computrabajo):
        """Test parse_page_jobs extracts job cards."""
        scraper = CompuTrabajoScraper()
        jobs = scraper.parse_page_jobs(sample_html_computrabajo)

        assert len(jobs) == 1
        assert "computrabajo_12345" in jobs[0]["external_id"]
        assert "Desarrollador Python Senior" in jobs[0]["title"]
        assert "Tech Argentina SA" in jobs[0]["company"]
        assert "Remoto" in jobs[0]["location"]

    def test_parse_computrabajo_card_complete(self):
        """Test parsing a complete job card."""
        scraper = CompuTrabajoScraper()
        html = """
        <article class="box_hover">
            <h2>
                <a href="/job/67890/desarrollador-java">Desarrollador Java Senior</a>
            </h2>
            <span class="company">Empresa Java SA</span>
            <span class="location">Capital Federal</span>
            <span class="salary">$2.500.000 - $4.000.000</span>
            <span class="fecha">Hace 10 días</span>
            <p class="description">Buscamos desarrollador Java con 5 años de experiencia.</p>
        </article>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("article")

        job = scraper._parse_computrabajo_card(card)

        assert "computrabajo_67890" in job["external_id"]
        assert "Desarrollador Java Senior" in job["title"]
        assert "Empresa Java SA" in job["company"]
        assert "Capital Federal" in job["location"]
        assert "$2.500.000" in job["salary"]
        assert "Java con 5 años" in job["description"]

    def test_parse_computrabajo_card_extracts_id_from_url(self):
        """Test that external_id is extracted from job URL."""
        scraper = CompuTrabajoScraper()
        html = """
        <article class="box_hover">
            <h2>
                <a href="/job/abc999/desarrollador-python">Dev Python</a>
            </h2>
        </article>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("article")

        job = scraper._parse_computrabajo_card(card)

        assert "computrabajo_abc999" in job["external_id"]

    def test_parse_computrabajo_card_no_link(self):
        """Test parsing card without link returns None."""
        scraper = CompuTrabajoScraper()
        html = """
        <article class="box_hover">
            <span class="company">No Link Corp</span>
        </article>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("article")

        job = scraper._parse_computrabajo_card(card)

        assert job is None

    def test_parse_computrabajo_card_location_cleanup(self):
        """Test that location is cleaned up properly."""
        scraper = CompuTrabajoScraper()
        html = """
        <article class="box_hover">
            <h2><a href="/job/1/dev">Dev</a></h2>
            <span class="location">  Ubicación:   Buenos Aires, Argentina  </span>
        </article>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("article")

        job = scraper._parse_computrabajo_card(card)

        assert "Ubicación:" not in job["location"]
        assert "Buenos Aires" in job["location"]

    def test_parse_computrabajo_card_full_url(self):
        """Test that job URL is complete."""
        scraper = CompuTrabajoScraper()
        html = """
        <article class="box_hover">
            <h2><a href="/job/555/dev">Dev Job</a></h2>
        </article>
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.find("article")

        job = scraper._parse_computrabajo_card(card)

        assert job["url"].startswith("https://www.computrabajo.com/job/555")

    def test_parse_fecha_hoy(self):
        """Test parsing 'Hoy' date."""
        scraper = CompuTrabajoScraper()
        result = scraper._parse_fecha("Hoy")
        assert result is not None
        assert (datetime.utcnow() - result).days == 0

    def test_parse_fecha_ayer(self):
        """Test parsing 'Ayer' date."""
        scraper = CompuTrabajoScraper()
        result = scraper._parse_fecha("Ayer")
        assert result is not None
        assert (datetime.utcnow() - result).days == 1

    def test_parse_fecha_hace_dias(self):
        """Test parsing 'Hace X días' date."""
        scraper = CompuTrabajoScraper()
        result = scraper._parse_fecha("Hace 5 días")
        assert result is not None
        assert (datetime.utcnow() - result).days == 5

    def test_parse_fecha_hacea_dias(self):
        """Test parsing 'Háce X días' (with accent) date."""
        scraper = CompuTrabajoScraper()
        result = scraper._parse_fecha("Háce 3 días")
        assert result is not None
        assert (datetime.utcnow() - result).days == 3

    def test_parse_fecha_publicado(self):
        """Test parsing 'publicado hace X días' date."""
        scraper = CompuTrabajoScraper()
        result = scraper._parse_fecha("publicado hace 7 días")
        assert result is not None
        assert (datetime.utcnow() - result).days == 7

    def test_parse_fecha_invalid(self):
        """Test parsing invalid date returns None."""
        scraper = CompuTrabajoScraper()
        result = scraper._parse_fecha("invalid date")
        assert result is None


class TestCompuTrabajoScraperIntegration:
    """Integration tests for CompuTrabajoScraper."""

    def setup_method(self):
        """Reset singleton before each test."""
        from scraper.db import Database
        Database._instance = None

    @patch("scraper.base.BaseScraper.fetch")
    @patch.object(CompuTrabajoScraper, "save_job")
    def test_run_scrapes_jobs(self, mock_save, mock_fetch):
        """Test run() fetches and saves jobs."""
        mock_fetch.return_value = """
        <article class="box_hover">
            <h2><a href="/job/ct123/devops">DevOps Engineer</a></h2>
            <span class="company">CloudCorp</span>
            <span class="location">Remoto</span>
            <span class="salary">$4.000.000</span>
        </article>
        """
        mock_save.return_value = (True, "Inserted")

        scraper = CompuTrabajoScraper()
        result = scraper.run(keyword="devops", max_pages=1)

        assert result["status"] == "success"
        assert result["jobs_scraped"] >= 1
