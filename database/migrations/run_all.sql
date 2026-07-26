-- Master Migration File: run_all.sql
-- Description: Runs all migrations in sequence for fresh database setup
-- Database: MySQL
-- Created: 2026-07-24
-- Usage: mysql -u root -p job_scraper < run_all.sql

SOURCE 001_create_portals_table.sql;
SOURCE 002_create_jobs_table.sql;
SOURCE 003_create_users_table.sql;
SOURCE 004_create_user_preferences_table.sql;
SOURCE 005_create_indexes.sql;
SOURCE 006_seed_portals.sql;

-- Verify all tables created
SELECT table_name FROM information_schema.tables
WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE';
