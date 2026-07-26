-- Migration: 005_create_indexes
-- Description: Creates additional indexes on the jobs table for query performance
-- Database: MySQL
-- Created: 2026-07-24

-- Index on portal_id for filtering jobs by source
CREATE INDEX idx_jobs_portal_id ON jobs(portal_id);

-- Index on published_at for sorting by publication date (descending)
-- Note: MySQL doesn't support DESC for index columns prior to 8.0; use descending index if MySQL 8.0+
-- For broad compatibility, create ascending index (MySQL optimizer handles ORDER DESC efficiently)
CREATE INDEX idx_jobs_published_at ON jobs(published_at);

-- Index on title for keyword searches
CREATE INDEX idx_jobs_title ON jobs(title);

-- Index on location for geographic filtering
CREATE INDEX idx_jobs_location ON jobs(location);

-- Index on created_at for recent jobs queries
CREATE INDEX idx_jobs_created_at ON jobs(created_at);

-- Composite index for common query pattern: portal + published
CREATE INDEX idx_jobs_portal_published ON jobs(portal_id, published_at);
