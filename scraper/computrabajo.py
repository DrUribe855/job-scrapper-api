"""
CompuTrabajo scraper for job-scraper-api.
Scrapes job listings from CompuTrabajo.com (Latin American job portal).
"""

import re
import logging
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import quote_plus, urlencode

from bs4 import BeautifulSoup

from .base import BaseScraper


logger = logging.getLogger(__name__)


class CompuTrabajoScraper(BaseScraper):
    """Scraper for CompuTrabajo job listings."""

    PORTAL_NAME = "computrabajo"
    BASE_URL = "https://www.computrabajo.com"

    def __init__(self):
        super().__init__(self.PORTAL_NAME)

    @property
    def base_url(self) -> str:
        return self.BASE_URL

    def get_search_url(self, keyword: str, location: str, page: int = 1) -> str:
        """
        Build CompuTrabajo job search URL.
        
        CompuTrabajo uses standard pagination with page number in URL.
        """
        if page == 1:
            # First page has cleaner URL
            parts = []
            if keyword:
                parts.append(f"k-{quote_plus(keyword)}")
            if location:
                parts.append(f"l-{quote_plus(location)}")
            
            if parts:
                return f"{self.BASE_URL}/{'--'.join(parts)}.htm"
            return f"{self.BASE_URL}/trabajo-en-argentina.htm"
        
        # Pagination
        params = {}
        if keyword:
            params["k"] = keyword
        if location:
            params["l"] = location
        params["p"] = page

        return f"{self.BASE_URL}/jobs.htm?{urlencode(params)}"

    def get_total_pages(self, html: str) -> int:
        """
        Parse total number of pages from CompuTrabajo pagination.
        """
        soup = BeautifulSoup(html, "html.parser")

        # Look for pagination
        pagination = soup.find(
            "nav",
            class_=lambda x: x and "pagination" in str(x).lower()
        )
        if pagination:
            page_links = pagination.find_all("a", class_=lambda x: x and "page" in str(x).lower())
            if page_links:
                try:
                    pages = []
                    for a in page_links:
                        text = a.get_text(strip=True)
                        if text.isdigit():
                            pages.append(int(text))
                    if pages:
                        return max(pages)
                except (ValueError, TypeError):
                    pass

        # Fallback: check for last page indicator
        last_page = soup.find(
            "a",
            class_=lambda x: x and "last" in str(x).lower()
        )
        if last_page:
            href = last_page.get("href", "")
            match = re.search(r"p-(\d+)", href)
            if match:
                return int(match.group(1))

        return 1

    def parse_page_jobs(self, html: str) -> list[dict]:
        """
        Parse all job cards from CompuTrabajo search results page.
        
        CompuTrabajo uses class 'box_hover' for job cards.
        """
        soup = BeautifulSoup(html, "html.parser")
        jobs = []

        # CompuTrabajo job cards - typically article or div elements
        job_cards = soup.find_all(
            "article",
            class_=lambda x: x and "box_hover" in str(x)
        )
        
        # Also try div-based cards
        if not job_cards:
            job_cards = soup.find_all(
                "div",
                class_=lambda x: x and "box_hover" in str(x)
            )

        # Also try the offer list items
        if not job_cards:
            job_cards = soup.find_all(
                "div",
                class_=lambda x: x and "offer" in str(x).lower()
            )

        for card in job_cards:
            try:
                job_data = self._parse_computrabajo_card(card)
                if job_data:
                    jobs.append(job_data)
            except Exception as e:
                logger.debug(f"Failed to parse CompuTrabajo card: {e}")
                continue

        return jobs

    def _parse_computrabajo_card(self, card) -> Optional[dict]:
        """
        Parse a CompuTrabajo job card element.
        
        CompuTrabajo HTML structure varies, but typically:
        - Title: h2 a or h3 a with title class
        - Company: span or div with company class
        - Location: span or div with location class
        - Salary: span with salary class
        - Job ID: often in the URL or data attributes
        """
        # Find title link - usually in h2 or h3
        title_elem = card.find(
            "h2"
        )
        if not title_elem:
            title_elem = card.find(
                "h3"
            )
        if not title_elem:
            title_elem = card.find(
                "a",
                class_=lambda x: x and "title" in str(x).lower()
            )

        if title_elem:
            link = title_elem.find("a") if title_elem.name != "a" else title_elem
        else:
            link = card.find("a", href=lambda x: x and "/job" in str(x))

        if not link:
            return None

        title = link.get_text(strip=True) if link else "Unknown"

        # Job URL
        job_url = ""
        if link and link.get("href"):
            href = link["href"]
            if href.startswith("/"):
                job_url = f"{self.BASE_URL}{href}"
            elif href.startswith("http"):
                job_url = href
            else:
                job_url = f"{self.BASE_URL}/{href}"

        # Extract job ID from URL if possible
        external_id = None
        if job_url:
            match = re.search(r"/job/([^/]+)", job_url)
            if match:
                external_id = f"computrabajo_{match.group(1)}"

        if not external_id:
            # Generate from title hash as fallback
            external_id = f"computrabajo_{hash(title) % 1000000}"

        # Company
        company_elem = card.find(
            lambda tag: tag.name in ("span", "div", "a") and 
                   "company" in str(tag.get("class", [])).lower()
        )
        if not company_elem:
            # Try common patterns
            company_elem = card.find(
                "span",
                class_=lambda x: x and ("empresa" in str(x).lower() or "company" in str(x).lower())
            )
        company = company_elem.get_text(strip=True) if company_elem else None

        # Location
        location_elem = card.find(
            lambda tag: tag.name in ("span", "div") and 
                   "location" in str(tag.get("class", [])).lower()
        )
        if not location_elem:
            location_elem = card.find(
                "span",
                class_=lambda x: x and ("ubicacion" in str(x).lower() or "city" in str(x).lower())
            )
        if not location_elem:
            location_elem = card.find(
                "p",
                class_=lambda x: x and ("location" in str(x).lower() or "direccion" in str(x).lower())
            )
        location = location_elem.get_text(strip=True) if location_elem else None

        # Clean up location
        if location:
            location = re.sub(r"\s+", " ", location).strip()
            # Remove labels like "Ubicación:"
            location = re.sub(r"^ubicación:\s*", "", location, flags=re.IGNORECASE).strip()

        # Salary
        salary_elem = card.find(
            lambda tag: tag.name in ("span", "div") and 
                   "salary" in str(tag.get("class", [])).lower()
        )
        if not salary_elem:
            salary_elem = card.find(
                "span",
                class_=lambda x: x and ("sueldo" in str(x).lower() or "remuneration" in str(x).lower())
            )
        salary = salary_elem.get_text(strip=True) if salary_elem else None

        # Posted date
        posted_at = None
        date_elem = card.find(
            lambda tag: tag.name in ("span", "div", "small") and 
                   "date" in str(tag.get("class", [])).lower()
        )
        if not date_elem:
            date_elem = card.find(
                "span",
                class_=lambda x: x and ("fecha" in str(x).lower() or "tiempo" in str(x).lower())
            )
        if date_elem:
            text = date_elem.get_text(strip=True).lower()
            posted_at = self._parse_fecha(text)

        # Description snippet
        desc_elem = card.find(
            "p",
            class_=lambda x: x and ("description" in str(x).lower() or "extracto" in str(x).lower())
        )
        if not desc_elem:
            desc_elem = card.find(
                "div",
                class_=lambda x: x and ("description" in str(x).lower() or "copy" in str(x).lower())
            )
        description = desc_elem.get_text(strip=True) if desc_elem else None

        return {
            "external_id": external_id,
            "title": title,
            "company": company,
            "location": location,
            "salary": salary,
            "description": description,
            "url": job_url,
            "published_at": posted_at,
            "portal": self.portal_name,
        }

    def _parse_fecha(self, date_text: str) -> Optional[datetime]:
        """
        Parse CompuTrabajo's Spanish date text to datetime.
        
        Examples: "Hace 2 días", "Hoy", "Ayer", "30+ días"
        """
        text = date_text.lower().strip()

        # Clean the text
        text = re.sub(r"\s+", " ", text)

        if "hoy" in text:
            return datetime.utcnow()

        if "ayer" in text:
            return datetime.utcnow() - timedelta(days=1)

        if "háce" in text or "hace" in text:
            # Extract days
            match = re.search(r"(\d+)\s*d[ií]as?", text)
            if match:
                days = int(match.group(1))
                return datetime.utcnow() - timedelta(days=days)

        # "publicado" prefix sometimes present
        match = re.search(r"(\d+)\s*d[ií]as?", text)
        if match:
            days = int(match.group(1))
            return datetime.utcnow() - timedelta(days=days)

        return None

    def parse_job_card(self, element) -> Optional[dict]:
        """Implemented for compatibility - uses parse_page_jobs instead."""
        return self._parse_computrabajo_card(element)
