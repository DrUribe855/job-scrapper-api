"""
API Client for Job Scraper API.
Handles HTTP requests to the Laravel API with retry logic.
"""

import os
import logging
from typing import Optional
from dotenv import load_dotenv

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Load environment variables from .env file
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

logger = logging.getLogger(__name__)


class ApiClient:
    """HTTP client for the Job Scraper API."""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or os.getenv("API_BASE_URL", "http://localhost:8000/api")
        self._session: Optional[requests.Session] = None

    def _get_session(self) -> requests.Session:
        """Get or create HTTP session with retry logic."""
        if self._session is None:
            self._session = requests.Session()

            retry_strategy = Retry(
                total=3,
                backoff_factor=1,
                status_forcelist=[429, 500, 502, 503, 504],
            )

            adapter = HTTPAdapter(max_retries=retry_strategy)
            self._session.mount("http://", adapter)
            self._session.mount("https://", adapter)

        return self._session

    def _get_headers(self, discord_id: Optional[str] = None) -> dict:
        """Get headers for API requests."""
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        if discord_id:
            headers["X-Discord-Id"] = str(discord_id)

        return headers

    def get_health(self) -> dict:
        """Check API health."""
        session = self._get_session()
        try:
            response = session.get(f"{self.base_url}/health", timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Health check failed: {e}")
            return {"status": "error", "error": str(e)}

    def get_jobs(
        self,
        keyword: Optional[str] = None,
        location: Optional[str] = None,
        portal: Optional[str] = None,
        page: int = 1,
        per_page: int = 10,
    ) -> dict:
        """Get list of jobs with optional filters."""
        session = self._get_session()

        params = {"page": page, "per_page": per_page}
        if keyword:
            params["keyword"] = keyword
        if location:
            params["location"] = location
        if portal:
            params["portal"] = portal

        try:
            response = session.get(
                f"{self.base_url}/jobs",
                params=params,
                headers=self._get_headers(),
                timeout=30,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get jobs: {e}")
            return {"error": str(e)}

    def get_user(self, discord_id: str) -> dict:
        """Get user profile."""
        session = self._get_session()

        try:
            response = session.get(
                f"{self.base_url}/users/discord/{discord_id}",
                headers=self._get_headers(discord_id),
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                return None
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get user: {e}")
            return {"error": str(e)}

    def get_matches(
        self,
        discord_id: str,
        page: int = 1,
        per_page: int = 10,
    ) -> dict:
        """Get jobs matching user preferences."""
        session = self._get_session()

        try:
            response = session.get(
                f"{self.base_url}/users/discord/{discord_id}/matches",
                params={"page": page, "per_page": per_page},
                headers=self._get_headers(discord_id),
                timeout=30,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get matches: {e}")
            return {"error": str(e)}

    def get_preferences(self, discord_id: str) -> dict:
        """Get user preferences."""
        session = self._get_session()

        try:
            response = session.get(
                f"{self.base_url}/users/discord/{discord_id}/preferences",
                headers=self._get_headers(discord_id),
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get preferences: {e}")
            return {"error": str(e)}

    def create_preference(
        self,
        discord_id: str,
        keyword: Optional[str] = None,
        location: Optional[str] = None,
        portal_id: Optional[int] = None,
        min_salary: Optional[str] = None,
    ) -> dict:
        """Create a new preference."""
        session = self._get_session()

        data = {}
        if keyword:
            data["keyword"] = keyword
        if location:
            data["location"] = location
        if portal_id:
            data["portal_id"] = portal_id
        if min_salary:
            data["min_salary"] = min_salary

        try:
            response = session.post(
                f"{self.base_url}/users/discord/{discord_id}/preferences",
                json=data,
                headers=self._get_headers(discord_id),
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to create preference: {e}")
            return {"error": str(e)}

    def delete_preference(
        self,
        discord_id: str,
        pref_id: int,
    ) -> dict:
        """Delete a preference (soft delete)."""
        session = self._get_session()

        try:
            response = session.delete(
                f"{self.base_url}/users/discord/{discord_id}/preferences/{pref_id}",
                headers=self._get_headers(discord_id),
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to delete preference: {e}")
            return {"error": str(e)}


# Convenience function
def get_api_client() -> ApiClient:
    """Get configured API client instance."""
    return ApiClient()
