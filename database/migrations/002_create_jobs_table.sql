-- Migration: 002_create_jobs_table
-- Description: Creates the jobs table for storing scraped job listings
-- Database: MySQL
-- Created: 2026-07-24

CREATE TABLE jobs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    portal_id INT NOT NULL,
    external_id VARCHAR(255) NOT NULL,
    title VARCHAR(500) NOT NULL,
    company VARCHAR(255),
    location VARCHAR(255),
    salary VARCHAR(255),
    description TEXT,
    raw_data JSON,
    url TEXT NOT NULL,
    published_at TIMESTAMP NULL,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_portal_external (portal_id, external_id),
    FOREIGN KEY (portal_id) REFERENCES portals(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
