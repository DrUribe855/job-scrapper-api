"""
Base scraper class for job-scraper-api.
All portal scrapers inherit from this class.
"""

import os
import time
import random
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .db import get_db
from .logging_config import ScraperLogger


class BaseScraper(ABC):
    """
    Abstract base class for portal scrapers.
    
    Subclasses must implement:
    - get_search_url(): Return the search URL for the portal
    - parse_job_card(): Parse a single job card element into job data
    - get_total_pages(): Get number of pages to scrape
    """

    # Default User-Agent rotation
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ]

    def __init__(self, portal_name: str):
        self.portal_name = portal_name
        self.db = get_db()
        self.logger = ScraperLogger(f"scraper.{portal_name}")
        self.portal_id: Optional[int] = None
        self._session: Optional[requests.Session] = None

    @property
    @abstractmethod
    def base_url(self) -> str:
        """Base URL for the portal."""
        pass

    def get_session(self) -> requests.Session:
        """Get or create HTTP session with retry logic."""
        if self._session is None:
            self._session = requests.Session()

            # Configure retry strategy
            retry_strategy = Retry(
                total=3,
                backoff_factor=2,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["HEAD", "GET", "OPTIONS"],
            )

            adapter = HTTPAdapter(max_retries=retry_strategy)
            self._session.mount("http://", adapter)
            self._session.mount("https://", adapter)

            # Set default headers
            self._session.headers.update({
                "User-Agent": random.choice(self.USER_AGENTS),
                "Accept-Language": "en-US,en;q=0.9,es;q=0.8",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            })

        return self._session

    def fetch(self, url: str, delay: float = 1.0) -> Optional[str]:
        """
        Fetch a URL with rate limiting and error handling.
        
        Args:
            url: URL to fetch
            delay: Minimum delay between requests (seconds)
            
        Returns:
            HTML content or None if failed
        """
        session = self.get_session()

        try:
            # Rotate User-Agent for each request
            session.headers["User-Agent"] = random.choice(self.USER_AGENTS)

            response = session.get(url, timeout=30)
            response.raise_for_status()

            # Respect rate limiting
            time.sleep(delay + random.uniform(0.5, 1.5))

            return response.text

        except requests.exceptions.HTTPError as e:
            self.logger.log_scrape_error(
                self.portal_name,
                "HTTPError",
                f"Status {e.response.status_code} for {url}"
            )
            return None

        except requests.exceptions.ConnectionError as e:
            self.logger.log_scrape_error(
                self.portal_name,
                "ConnectionError",
                str(e)
            )
            return None

        except requests.exceptions.Timeout as e:
            self.logger.log_scrape_error(
                self.portal_name,
                "Timeout",
                f"Request timed out for {url}"
            )
            return None

        except Exception as e:
            self.logger.log_scrape_error(
                self.portal_name,
                type(e).__name__,
                str(e)
            )
            return None

    def fetch_with_proxy(self, url: str, proxy: str, delay: float = 1.0) -> Optional[str]:
        """Fetch URL using a proxy."""
        session = self.get_session()
        session.proxies = {"http": proxy, "https": proxy}
        try:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            time.sleep(delay + random.uniform(0.5, 1.5))
            return response.text
        except Exception as e:
            self.logger.log_scrape_error(self.portal_name, "ProxyError", str(e))
            return None

    def rotate_proxy(self) -> Optional[str]:
        """Get a random proxy from environment."""
        proxy_list = os.getenv("PROXY_LIST", "")
        if not proxy_list:
            return None
        proxies = [p.strip() for p in proxy_list.split(",") if p.strip()]
        return random.choice(proxies) if proxies else None

    def get_portal_id(self) -> Optional[int]:
        """Get or cache portal ID from database."""
        if self.portal_id is None:
            self.portal_id = self.db.get_portal_id(self.portal_name)
        return self.portal_id

    @abstractmethod
    def get_search_url(self, keyword: str, location: str, page: int = 1) -> str:
        """Build search URL for a given keyword/location/page."""
        pass

    @abstractmethod
    def parse_job_card(self, element) -> Optional[dict]:
        """
        Parse a job card element into a standardized dict.
        
        Returns:
            dict with keys: external_id, title, company, location, 
            salary, description, url, published_at
        """
        pass

    @abstractmethod
    def get_total_pages(self, html: str) -> int:
        """Parse total number of pages from search results HTML."""
        pass

    def scrape_search_results(
        self,
        keyword: str = "",
        location: str = "",
        max_pages: int = 5,
    ) -> list[dict]:
        """
        Scrape job listings from search results pages.
        
        Args:
            keyword: Job search keyword
            location: Job location
            max_pages: Maximum pages to scrape
            
        Returns:
            List of job data dicts
        """
        all_jobs = []

        for page in range(1, max_pages + 1):
            url = self.get_search_url(keyword, location, page)
            self.logger.logger.info(f"Fetching page {page}: {url}")

            html = self.fetch(url)
            if not html:
                break

            # Parse jobs from page
            jobs = self.parse_page_jobs(html)
            all_jobs.extend(jobs)

            # Check if we've hit the last page
            total_pages = self.get_total_pages(html)
            if page >= total_pages:
                break

        return all_jobs

    def parse_page_jobs(self, html: str) -> list[dict]:
        """Parse all job cards from a page's HTML. Override in subclass."""
        return []

    def save_job(self, job_data: dict) -> tuple[bool, str]:
        """
        Save a job to the database using upsert logic.
        
        Args:
            job_data: Dict with job information
            
        Returns:
            tuple: (is_new, message)
        """
        portal_id = self.get_portal_id()
        if not portal_id:
            return False, f"Portal {self.portal_name} not found in database"

        return self.db.upsert_job(
            portal_id=portal_id,
            external_id=job_data["external_id"],
            title=job_data.get("title", "Unknown"),
            company=job_data.get("company"),
            location=job_data.get("location"),
            salary=job_data.get("salary"),
            description=job_data.get("description"),
            url=job_data.get("url", ""),
            published_at=job_data.get("published_at"),
            raw_data=job_data,
        )

    def run(self, keyword: str = "", location: str = "", max_pages: int = 5) -> dict:
        """
        Main scrape run for this portal.
        
        Args:
            keyword: Search keyword
            location: Search location
            max_pages: Max pages to scrape
            
        Returns:
            dict with stats: jobs_scraped, jobs_new, jobs_skipped, duration
        """
        start_time = datetime.now()
        portal_id = self.get_portal_id()

        if not portal_id:
            self.logger.logger.error(f"Portal {self.portal_name} not found in database")
            return {
                "portal": self.portal_name,
                "status": "error",
                "error": "Portal not found",
                "jobs_scraped": 0,
                "jobs_new": 0,
                "jobs_skipped": 0,
                "duration": 0,
            }

        self.logger.logger.info(f"Starting scrape for {self.portal_name}")

        jobs = self.scrape_search_results(keyword, location, max_pages)

        jobs_new = 0
        jobs_skipped = 0

        for job_data in jobs:
            is_new, message = self.save_job(job_data)
            if is_new:
                jobs_new += 1
            else:
                jobs_skipped += 1
            self.logger.log_job_upsert(
                self.portal_name,
                job_data["external_id"],
                is_new,
                message
            )

        duration = (datetime.now() - start_time).total_seconds()

        self.logger.log_scrape_complete(
            self.portal_name,
            len(jobs),
            jobs_new,
            jobs_skipped,
            duration
        )

        return {
            "portal": self.portal_name,
            "status": "success",
            "jobs_scraped": len(jobs),
            "jobs_new": jobs_new,
            "jobs_skipped": jobs_skipped,
            "duration": duration,
        }

    def close(self):
        """Clean up resources."""
        if self._session:
            self._session.close()
            self._session = None
