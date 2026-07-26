"""
Pytest configuration and shared fixtures.
"""

import os
import sys
import pytest
from unittest.mock import MagicMock, patch

# Add scraper to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture
def mock_db_connection():
    """Mock database connection for tests."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
    mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
    mock_conn.open = True
    return mock_conn, mock_cursor


@pytest.fixture
def sample_job_data():
    """Sample job data dict."""
    return {
        "external_id": "indeed_abc123",
        "title": "Python Developer",
        "company": "Tech Corp",
        "location": "Remote",
        "salary": "$80,000 - $120,000 a year",
        "description": "We are looking for a Python developer...",
        "url": "https://www.indeed.com/jobs/view/abc123",
        "published_at": None,
        "portal": "indeed",
    }


@pytest.fixture
def sample_html_indeed():
    """Sample Indeed search results HTML."""
    return """
    <html>
    <div id="resultsList">
        <div class="job_seen_beacon" data-jk="abc123">
            <a class="jcs-JobTitle" href="/jobs/view?jk=abc123">
                Senior Python Developer
            </a>
            <span class="companyName">Tech Corp</span>
            <div class="companyLocation">Remote</div>
            <span class="salaryText">$80,000 - $120,000 a year</span>
            <span class="date">3 days ago</span>
            <div class="job-snippet">We are looking for a Python developer...</div>
        </div>
        <div class="job_seen_beacon" data-jk="def456">
            <a class="jcs-JobTitle" href="/jobs/view?jk=def456">
                Junior Python Engineer
            </a>
            <span class="companyName">Startup Inc</span>
            <div class="companyLocation">New York, NY</div>
            <span class="salaryText">$60,000 - $80,000 a year</span>
            <span class="date">Just posted</span>
            <div class="job-snippet">Join our team as a Python engineer...</div>
        </div>
    </div>
    <div id="searchCountPages">Page 1 of 50 jobs</div>
    </html>
    """


@pytest.fixture
def sample_html_linkedin():
    """Sample LinkedIn search results HTML."""
    return """
    <html>
    <div class="jobs-search-results-list">
        <div class="job-card-container" data-job-id="789">
            <a class="job-card-list__title" href="/jobs/view/789">
                Full Stack Developer
            </a>
            <a class="job-card-container__company-name">LinkedIn Corp</a>
            <span class="job-card-container__metadata-item">Buenos Aires, Argentina</span>
            <time datetime="2024-01-15">15 ene 2024</time>
        </div>
    </div>
    <span class="results-context-header__job-count">1-25 de 150 resultados</span>
    </html>
    """


@pytest.fixture
def sample_html_computrabajo():
    """Sample CompuTrabajo search results HTML."""
    return """
    <html>
    <article class="box_hover">
        <h2>
            <a href="/job/12345/desarrollador-python">Desarrollador Python Senior</a>
        </h2>
        <span class="company">Tech Argentina SA</span>
        <span class="location">Remoto</span>
        <span class="salary">$3.000.000 - $5.000.000</span>
        <span class="fecha">Hace 5 días</span>
        <p class="description">Buscamos desarrollador Python con experiencia...</p>
    </article>
    </html>
    """
