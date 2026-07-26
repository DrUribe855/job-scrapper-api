"""
LinkedIn scraper for job-scraper-api.
Note: LinkedIn requires authentication for most job searches.
This scraper uses their public job search URL with pagination.
"""

import re
import logging
from datetime import datetime
from typing import Optional
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from .base import BaseScraper


logger = logging.getLogger(__name__)


class LinkedInScraper(BaseScraper):
    """Scraper for LinkedIn job listings."""

    PORTAL_NAME = "linkedin"
    BASE_URL = "https://www.linkedin.com"

    def __init__(self):
        super().__init__(self.PORTAL_NAME)

    @property
    def base_url(self) -> str:
        return self.BASE_URL

    def get_search_url(self, keyword: str, location: str, page: int = 1) -> str:
        """
        Build LinkedIn job search URL.
        
        LinkedIn uses 25 jobs per page.
        """
        base = f"{self.BASE_URL}/jobs/search"
        params = []

        if keyword:
            params.append(f"keywords={quote_plus(keyword)}")
        if location:
            params.append(f"location={quote_plus(location)}")

        params.append(f"start={ (page - 1) * 25 }")

        return f"{base}?{'&'.join(params)}"

    def get_total_pages(self, html: str) -> int:
        """
        Parse total number of jobs and calculate pages.
        LinkedIn shows total count in the results.
        """
        soup = BeautifulSoup(html, "html.parser")

        # Look for total results count
        total_elem = soup.find("span", class_="results-context-header__job-count")
        if total_elem:
            try:
                total_text = total_elem.get_text(strip=True)
                # Extract number from "1-25 of 1,234 jobs"
                numbers = re.findall(r"[\d,]+", total_text)
                if numbers:
                    total = int(numbers[-1].replace(",", ""))
                    return min((total // 25) + 1, 100)  # Cap at 100 pages
            except (ValueError, IndexError):
                pass

        # Fallback: look for pagination
        pagination = soup.find_all("li", class_="artdeco-pagination__indicator")
        if pagination:
            try:
                return int(pagination[-1].get_text(strip=True))
            except (ValueError, IndexError):
                pass

        return 1  # Default to 1 page

    def parse_page_jobs(self, html: str) -> list[dict]:
        """
        Parse all job cards from LinkedIn search results page.
        
        LinkedIn uses semantic HTML with data attributes.
        """
        soup = BeautifulSoup(html, "html.parser")
        jobs = []

        # LinkedIn job cards use 'job-search-card' class
        job_cards = soup.find_all(
            "div",
            class_=lambda x: x and "job-search-card" in x
        )

        # Also try the base-search-card selector
        if not job_cards:
            job_cards = soup.find_all(
                "div",
                class_=lambda x: x and "base-search-card" in str(x)
            )

        for card in job_cards:
            try:
                job_data = self._parse_linkedin_card(card)
                if job_data:
                    jobs.append(job_data)
            except Exception as e:
                logger.debug(f"Failed to parse LinkedIn card: {e}")
                continue

        return jobs

    def _parse_linkedin_card(self, card) -> Optional[dict]:
        """
        Parse a LinkedIn job card element.

        LinkedIn's HTML structure (updated 2024):
        - Job title: <a class="base-card__full-link">
        - Company: <a class="hidden-nested-link">
        - Location: <span class="job-search-card__location">
        - Job ID: extracted from URL slug
        - Link: href on the title anchor
        """
        import hashlib

        # Find job ID from URL slug
        job_id = None
        link = card.find("a", href=lambda x: x and "/jobs/view/" in str(x) if x else False)
        if link:
            href = link.get("href", "")
            # Try numeric ID first (old format)
            match = re.search(r"/jobs/view/(\d+)", href)
            if match:
                job_id = match.group(1)
            else:
                # New format: use URL slug, create hash for uniqueness
                match = re.search(r"/jobs/view/([^?#]+)", href)
                if match:
                    slug = match.group(1)[:40]
                    job_id = hashlib.md5(href.encode()).hexdigest()[:16]

        if not job_id:
            return None

        # Find title link - LinkedIn uses base-card__full-link or href /jobs/view/
        title_elem = card.find(
            "a",
            class_=lambda x: x and "base-card__full-link" in x
        )
        if not title_elem:
            title_elem = card.find("a", href=lambda x: x and "/jobs/view/" in str(x) if x else False)

        title = title_elem.get_text(strip=True) if title_elem else "Unknown"

        # Get job URL
        job_url = ""
        if title_elem and title_elem.get("href"):
            href = title_elem["href"]
            if href.startswith("/"):
                job_url = f"{self.BASE_URL}{href}"
            else:
                job_url = href

        # Company name - LinkedIn uses hidden-nested-link
        company_elem = card.find(
            "a",
            class_=lambda x: x and "hidden-nested-link" in x
        )
        company = company_elem.get_text(strip=True) if company_elem else None

        # Location
        location_elem = card.find(
            "span",
            class_=lambda x: x and ("location" in str(x).lower() or "metadata" in str(x).lower())
        )
        location = location_elem.get_text(strip=True) if location_elem else None

        # Clean up location - remove "·" separators and extra text
        if location:
            location = re.sub(r"\s*[·|]\s*.*$", "", location).strip()

        # Salary (not common on LinkedIn but sometimes present)
        salary_elem = card.find(
            "span",
            class_=lambda x: x and "salary" in str(x).lower()
        )
        salary = salary_elem.get_text(strip=True) if salary_elem else None

        # Posted date
        posted_elem = card.find(
            "time",
            class_=lambda x: x and "posted" in str(x).lower()
        )
        published_at = None
        if posted_elem and posted_elem.get("datetime"):
            try:
                published_at = datetime.fromisoformat(posted_elem["datetime"].replace("Z", "+00:00"))
            except (ValueError, TypeError):
                pass

        return {
            "external_id": f"linkedin_{job_id}",
            "title": title,
            "company": company,
            "location": location,
            "salary": salary,
            "description": None,  # LinkedIn requires detail page for description
            "url": job_url,
            "published_at": published_at,
            "portal": self.portal_name,
        }

    def parse_job_card(self, element) -> Optional[dict]:
        """Implemented for compatibility - uses parse_page_jobs instead."""
        return self._parse_linkedin_card(element)
