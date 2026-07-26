"""
Database module for job-scraper-api.
Handles MySQL connection and job upsert logic.
"""

import os
import json
import logging
from datetime import datetime
from typing import Optional

import pymysql
from pymysql.cursors import DictCursor

logger = logging.getLogger(__name__)


class Database:
    """MySQL database handler for job scraper."""

    _instance: Optional["Database"] = None

    def __init__(self):
        self.host = os.getenv("DB_HOST", "127.0.0.1")
        self.port = int(os.getenv("DB_PORT", "3306"))
        self.database = os.getenv("DB_NAME", "job_scraper")
        self.user = os.getenv("DB_USER", "root")
        self.password = os.getenv("DB_PASS", "")
        self._connection: Optional[pymysql.Connection] = None

    @classmethod
    def get_instance(cls) -> "Database":
        """Singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def connect(self) -> pymysql.Connection:
        """Get or create database connection."""
        if self._connection is None or not self._connection.open:
            self._connection = pymysql.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password,
                charset="utf8mb4",
                cursorclass=DictCursor,
                autocommit=True,
            )
            logger.info(f"Connected to MySQL at {self.host}:{self.port}/{self.database}")
        return self._connection

    def close(self):
        """Close database connection."""
        if self._connection and self._connection.open:
            self._connection.close()
            self._connection = None
            logger.info("Database connection closed")

    def get_portal_id(self, portal_name: str) -> Optional[int]:
        """Get portal ID by name."""
        conn = self.connect()
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM portals WHERE name = %s AND is_active = 1",
                (portal_name,)
            )
            result = cursor.fetchone()
            return result["id"] if result else None

    def get_portals(self) -> list[dict]:
        """Get all active portals."""
        conn = self.connect()
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, name, base_url FROM portals WHERE is_active = 1")
            return cursor.fetchall()

    def upsert_job(
        self,
        portal_id: int,
        external_id: str,
        title: str,
        company: Optional[str],
        location: Optional[str],
        salary: Optional[str],
        description: Optional[str],
        url: str,
        published_at: Optional[datetime],
        raw_data: dict,
    ) -> tuple[bool, str]:
        """
        Insert or update a job record.
        
        Returns:
            tuple: (is_new, status_message)
        """
        conn = self.connect()
        scraped_at = datetime.utcnow()

        # Serialize raw_data to JSON string for MySQL JSON type
        raw_data_json = json.dumps(raw_data, default=str, ensure_ascii=False)

        with conn.cursor() as cursor:
            # Check if job already exists
            cursor.execute(
                """
                SELECT id FROM jobs 
                WHERE portal_id = %s AND external_id = %s
                """,
                (portal_id, external_id)
            )
            existing = cursor.fetchone()

            if existing:
                return False, f"Job {external_id} already exists, skipping"

            # Insert new job
            cursor.execute(
                """
                INSERT INTO jobs (
                    portal_id, external_id, title, company, location,
                    salary, description, url, published_at, scraped_at, raw_data
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                """,
                (
                    portal_id, external_id, title, company, location,
                    salary, description, url, published_at, scraped_at, raw_data_json
                )
            )
            job_id = cursor.lastrowid
            return True, f"Inserted job {external_id} with ID {job_id}"

    def get_last_scraped_at(self, portal_id: int) -> Optional[datetime]:
        """Get the most recent scrape time for a portal."""
        conn = self.connect()
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT MAX(scraped_at) as last_scraped 
                FROM jobs 
                WHERE portal_id = %s
                """,
                (portal_id,)
            )
            result = cursor.fetchone()
            return result["last_scraped"] if result and result["last_scraped"] else None

    def job_exists(self, portal_id: int, external_id: str) -> bool:
        """Check if a job already exists."""
        conn = self.connect()
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT 1 FROM jobs 
                WHERE portal_id = %s AND external_id = %s
                LIMIT 1
                """,
                (portal_id, external_id)
            )
            return cursor.fetchone() is not None


def get_db() -> Database:
    """Convenience function to get database instance."""
    return Database.get_instance()
