"""
Tests for scraper/db.py - Database module.
"""

import json
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scraper.db import Database, get_db


class TestDatabase:
    """Test cases for Database class."""

    def test_singleton_pattern(self):
        """Test that Database uses singleton pattern."""
        # Reset singleton
        Database._instance = None

        db1 = Database.get_instance()
        db2 = Database.get_instance()

        assert db1 is db2

    def test_database_connection_params_from_env(self):
        """Test database reads connection params from environment."""
        with patch.dict(os.environ, {
            "DB_HOST": "localhost",
            "DB_PORT": "3306",
            "DB_NAME": "test_db",
            "DB_USER": "test_user",
            "DB_PASS": "test_pass",
        }):
            Database._instance = None
            db = Database()

            assert db.host == "localhost"
            assert db.port == 3306
            assert db.database == "test_db"
            assert db.user == "test_user"
            assert db.password == "test_pass"

    def test_database_default_params(self):
        """Test database uses default values when env vars not set."""
        with patch.dict(os.environ, {}, clear=True):
            Database._instance = None
            db = Database()

            assert db.host == "127.0.0.1"
            assert db.port == 3306
            assert db.database == "job_scraper"
            assert db.user == "root"
            assert db.password == ""

    @patch("scraper.db.pymysql.connect")
    def test_connect_creates_connection(self, mock_connect):
        """Test that connect() creates a database connection."""
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        Database._instance = None
        db = Database()
        db._connection = None  # Reset

        conn = db.connect()

        mock_connect.assert_called_once()
        assert conn is mock_conn
        assert db._connection is mock_conn

    @patch("scraper.db.pymysql.connect")
    def test_connect_reuses_existing_connection(self, mock_connect):
        """Test that connect() reuses existing connection."""
        mock_conn = MagicMock()
        mock_conn.open = True

        Database._instance = None
        db = Database()
        db._connection = mock_conn

        conn = db.connect()

        mock_connect.assert_not_called()
        assert conn is mock_conn

    @patch("scraper.db.pymysql.connect")
    def test_get_portal_id(self, mock_connect):
        """Test get_portal_id returns correct ID."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"id": 1}
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_connect.return_value = mock_conn

        Database._instance = None
        db = Database()
        db._connection = None

        result = db.get_portal_id("linkedin")

        assert result == 1
        mock_cursor.execute.assert_called_with(
            "SELECT id FROM portals WHERE name = %s AND is_active = 1",
            ("linkedin",)
        )

    @patch("scraper.db.pymysql.connect")
    def test_get_portal_id_not_found(self, mock_connect):
        """Test get_portal_id returns None when portal not found."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = None
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_connect.return_value = mock_conn

        Database._instance = None
        db = Database()
        db._connection = None

        result = db.get_portal_id("nonexistent")

        assert result is None

    @patch("scraper.db.pymysql.connect")
    def test_get_portals(self, mock_connect):
        """Test get_portals returns all active portals."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [
            {"id": 1, "name": "linkedin", "base_url": "https://linkedin.com"},
            {"id": 2, "name": "indeed", "base_url": "https://indeed.com"},
        ]
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_connect.return_value = mock_conn

        Database._instance = None
        db = Database()
        db._connection = None

        result = db.get_portals()

        assert len(result) == 2
        assert result[0]["name"] == "linkedin"
        assert result[1]["name"] == "indeed"

    @patch("scraper.db.pymysql.connect")
    def test_job_exists_true(self, mock_connect):
        """Test job_exists returns True when job exists."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"1": 1}
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_connect.return_value = mock_conn

        Database._instance = None
        db = Database()
        db._connection = None

        result = db.job_exists(1, "abc123")

        assert result is True

    @patch("scraper.db.pymysql.connect")
    def test_job_exists_false(self, mock_connect):
        """Test job_exists returns False when job does not exist."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = None
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_connect.return_value = mock_conn

        Database._instance = None
        db = Database()
        db._connection = None

        result = db.job_exists(1, "nonexistent")

        assert result is False

    @patch("scraper.db.pymysql.connect")
    def test_upsert_job_inserts_new(self, mock_connect):
        """Test upsert_job inserts new job."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.side_effect = [None, {"lastrowid": 42}]  # First: no existing, Second: insert result
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_connect.return_value = mock_conn

        Database._instance = None
        db = Database()
        db._connection = None

        is_new, message = db.upsert_job(
            portal_id=1,
            external_id="abc123",
            title="Python Developer",
            company="Tech Corp",
            location="Remote",
            salary="$100k",
            description="Great job",
            url="https://example.com/job/1",
            published_at=None,
            raw_data={"key": "value"},
        )

        assert is_new is True
        assert "Inserted" in message
        mock_cursor.execute.assert_called()

    @patch("scraper.db.pymysql.connect")
    def test_upsert_job_skips_existing(self, mock_connect):
        """Test upsert_job skips existing job."""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"id": 1}  # Job exists
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
        mock_connect.return_value = mock_conn

        Database._instance = None
        db = Database()
        db._connection = None

        is_new, message = db.upsert_job(
            portal_id=1,
            external_id="abc123",
            title="Python Developer",
            company="Tech Corp",
            location="Remote",
            salary="$100k",
            description="Great job",
            url="https://example.com/job/1",
            published_at=None,
            raw_data={"key": "value"},
        )

        assert is_new is False
        assert "already exists" in message

    def test_close_connection(self):
        """Test close() closes the connection."""
        Database._instance = None
        db = Database()

        mock_conn = MagicMock()
        mock_conn.open = True
        db._connection = mock_conn

        db.close()

        mock_conn.close.assert_called_once()
        assert db._connection is None

    def test_close_when_no_connection(self):
        """Test close() handles None connection gracefully."""
        Database._instance = None
        db = Database()
        db._connection = None

        # Should not raise
        db.close()


class TestGetDb:
    """Test convenience function get_db()."""

    def test_get_db_returns_singleton(self):
        """Test get_db returns Database singleton."""
        Database._instance = None
        db1 = get_db()
        db2 = get_db()

        assert db1 is db2
