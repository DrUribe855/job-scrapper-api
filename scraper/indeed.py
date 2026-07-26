"""
Indeed scraper for job-scraper-api.
Scrapes job listings from Indeed.com using their public search results.
"""

import re
import logging
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import quote_plus, urlencode

from bs4 import BeautifulSoup

from .base import BaseScraper


logger = logging.getLogger(__name__)


class IndeedScraper(BaseScraper):
    """Scraper for Indeed job listings."""

    PORTAL_NAME = "indeed"
    BASE_URL = "https://www.indeed.com"

    def __init__(self):
        super().__init__(self.PORTAL_NAME)

    @property
    def base_url(self) -> str:
        return self.BASE_URL

    def get_search_url(self, keyword: str, location: str, page: int = 1) -> str:
        """
        Build Indeed job search URL.
        
        Indeed uses 15 jobs per page, starting from 0.
        """
        params = {
            "q": keyword or "",
            "l": location or "",
            "start": (page - 1) * 10,  # Indeed uses 10 jobs per page increment
        }

        # Remove empty params
        params = {k: v for k, v in params.items() if v}

        return f"{self.BASE_URL}/jobs?{urlencode(params)}"

    def get_total_pages(self, html: str) -> int:
        """
        Parse total number of jobs and calculate pages.
        Indeed shows pagination with page numbers.
        """
        soup = BeautifulSoup(html, "html.parser")

        # Look for pagination
        pagination = soup.find("div", id="searchCountPages")
        if pagination:
            text = pagination.get_text(strip=True)
            # Format: "Page 1 of X jobs"
            match = re.search(r"Page \d+ of (\d+)", text)
            if match:
                total_jobs = int(match.group(1).replace(",", ""))
                return min((total_jobs // 10) + 1, 100)  # Cap at 100 pages

        # Fallback: count page number links
        page_links = soup.find_all("a", {"data-testid": "pagination-page"})
        if page_links:
            try:
                pages = [int(a.get_text(strip=True)) for a in page_links if a.get_text(strip=True).isdigit()]
                return max(pages) if pages else 1
            except (ValueError, TypeError):
                pass

        return 1

    def parse_page_jobs(self, html: str) -> list[dict]:
        """
        Parse all job cards from Indeed search results page.
        
        Indeed uses class 'job_seen_beacon' for job cards.
        """
        soup = BeautifulSoup(html, "html.parser")
        jobs = []

        # Indeed job cards
        job_cards = soup.find_all(
            "div",
            class_=lambda x: x and "job_seen_beacon" in str(x)
        )

        for card in job_cards:
            try:
                job_data = self._parse_indeed_card(card)
                if job_data:
                    jobs.append(job_data)
            except Exception as e:
                logger.debug(f"Failed to parse Indeed card: {e}")
                continue

        return jobs

    def _parse_indeed_card(self, card) -> Optional[dict]:
        """
        Parse an Indeed job card element.
        
        Indeed HTML structure:
        - Title: <a class="jcs-JobTitle"> or <a class="jobTitle">
        - Company: <span class="companyName"> or <a class="companyName">
        - Location: <div class="companyLocation"> or <span class="location">
        - Job key (ID): data-jk attribute
        - Salary: <span class="salaryText"> or <div class="salary-snippet-container">
        - Posted: <span class="date"> or <span class="new"> (new within 24h)
        """
        # Get job key (Indeed's internal job ID)
        job_key = card.get("data-jk")
        if not job_key:
            # Try to get from parent
            parent = card.find_parent("a", {"data-jk": True})
            if parent:
                job_key = parent.get("data-jk")

        if not job_key:
            return None

        # Title
        title_elem = card.find(
            "a",
            class_=lambda x: x and ("jcs-JobTitle" in x or "jobTitle" in x or "jobtitle" in x.lower())
        )
        if not title_elem:
            title_elem = card.find("a", class_=lambda x: x and "title" in str(x).lower())
        title = title_elem.get_text(strip=True) if title_elem else "Unknown"

        # Job URL
        job_url = f"{self.BASE_URL}/jobs/view?jk={job_key}"
        if title_elem and title_elem.get("href"):
            href = title_elem["href"]
            if href.startswith("/"):
                job_url = f"{self.BASE_URL}{href}"
            elif not href.startswith("http"):
                job_url = f"{self.BASE_URL}/{href}"

        # Company
        company_elem = card.find(
            "span",
            class_=lambda x: x and "companyName" in str(x)
        )
        if not company_elem:
            company_elem = card.find(
                "a",
                class_=lambda x: x and "companyName" in str(x)
            )
        company = company_elem.get_text(strip=True) if company_elem else None

        # Location
        location_elem = card.find(
            "div",
            class_=lambda x: x and "companyLocation" in str(x)
        )
        if not location_elem:
            location_elem = card.find(
                "span",
                class_=lambda x: x and "location" in str(x).lower()
            )
        location = location_elem.get_text(strip=True) if location_elem else None

        # Salary
        salary_elem = card.find(
            "span",
            class_=lambda x: x and "salaryText" in str(x)
        )
        if not salary_elem:
            salary_elem = card.find(
                "div",
                class_=lambda x: x and "salary-snippet" in str(x)
            )
        salary = salary_elem.get_text(strip=True) if salary_elem else None

        # Posted date
        posted_at = None
        posted_elem = card.find(
            "span",
            class_=lambda x: x and "date" in str(x).lower()
        )
        if posted_elem:
            text = posted_elem.get_text(strip=True).lower()
            posted_at = self._parse_indeed_date(text)

        # Description snippet (often available in card)
        desc_elem = card.find(
            "div",
            class_=lambda x: x and ("job-snippet" in str(x) or "summary" in str(x).lower())
        )
        description = desc_elem.get_text(strip=True) if desc_elem else None

        return {
            "external_id": f"indeed_{job_key}",
            "title": title,
            "company": company,
            "location": location,
            "salary": salary,
            "description": description,
            "url": job_url,
            "published_at": posted_at,
            "portal": self.portal_name,
        }

    def _parse_indeed_date(self, date_text: str) -> Optional[datetime]:
        """
        Parse Indeed's relative date text to datetime.
        
        Examples: "Just posted", "Today", "3 days ago", "30+ days ago"
        """
        text = date_text.lower().strip()

        if "just posted" in text or "today" in text:
            return datetime.utcnow()

        if "yesterday" in text:
            return datetime.utcnow() - timedelta(days=1)

        # Extract number of days
        match = re.search(r"(\d+)\+?\s*day", text)
        if match:
            days = int(match.group(1))
            return datetime.utcnow() - timedelta(days=days)

        # Indeed sometimes shows " EmployerActive" suffix
        match = re.search(r"(\d+)", text)
        if match:
            days = int(match.group(1))
            return datetime.utcnow() - timedelta(days=days)

        return None

    def parse_job_card(self, element) -> Optional[dict]:
        """Implemented for compatibility - uses parse_page_jobs instead."""
        return self._parse_indeed_card(element)
