-- Migration: 006_seed_portals
-- Description: Seeds initial portal data for job scraping sources
-- Database: MySQL
-- Created: 2026-07-24

INSERT INTO portals (name, base_url, is_active) VALUES
    ('linkedin', 'https://www.linkedin.com', 1),
    ('indeed', 'https://www.indeed.com', 1),
    ('computrabajo', 'https://www.computrabajo.com', 1);

-- Verify seed data
SELECT id, name, base_url, is_active FROM portals;
