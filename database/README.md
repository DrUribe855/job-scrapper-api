# Database Migrations - MySQL

This directory contains raw SQL migrations for the job-scraper-api project using **MySQL** syntax.

## Prerequisites

- MySQL 5.7+ or MySQL 8.0+
- Access to a MySQL database

## Quick Start

### Option 1: Run All Migrations at Once

```bash
mysql -u your_username -p job_scraper < run_all.sql
```

### Option 2: Run Migrations Individually

```bash
mysql -u your_username -p job_scraper < 001_create_portals_table.sql
mysql -u your_username -p job_scraper < 002_create_jobs_table.sql
mysql -u your_username -p job_scraper < 003_create_users_table.sql
mysql -u your_username -p job_scraper < 004_create_user_preferences_table.sql
mysql -u your_username -p job_scraper < 005_create_indexes.sql
mysql -u your_username -p job_scraper < 006_seed_portals.sql
```

## Migration Files

| File | Description |
|------|-------------|
| `001_create_portals_table.sql` | Creates the `portals` table for job portal sources |
| `002_create_jobs_table.sql` | Creates the `jobs` table for scraped job listings |
| `003_create_users_table.sql` | Creates the `users` table for Telegram/Discord accounts |
| `004_create_user_preferences_table.sql` | Creates the `user_preferences` table for job alerts |
| `005_create_indexes.sql` | Creates performance indexes on the `jobs` table |
| `006_seed_portals.sql` | Seeds initial portal data (LinkedIn, Indeed, CompuTrabajo) |
| `run_all.sql` | Master script that runs all migrations in sequence |

## Tables Created

### `portals`
| Column | Type | Description |
|--------|------|-------------|
| id | INT AUTO_INCREMENT | Primary key |
| name | VARCHAR(50) | Portal name (unique) |
| base_url | VARCHAR(255) | Portal base URL |
| is_active | TINYINT(1) | Active status (default: 1) |
| created_at | TIMESTAMP | Creation timestamp |
| updated_at | TIMESTAMP | Last update timestamp |

### `jobs`
| Column | Type | Description |
|--------|------|-------------|
| id | INT AUTO_INCREMENT | Primary key |
| portal_id | INT | FK to portals |
| external_id | VARCHAR(255) | External job ID from source |
| title | VARCHAR(500) | Job title |
| company | VARCHAR(255) | Company name |
| location | VARCHAR(255) | Job location |
| salary | VARCHAR(255) | Salary range |
| description | TEXT | Job description |
| raw_data | JSON | Raw scraped data |
| url | TEXT | Job posting URL |
| published_at | TIMESTAMP | Original publication date |
| scraped_at | TIMESTAMP | When the job was scraped |
| created_at | TIMESTAMP | Creation timestamp |
| updated_at | TIMESTAMP | Last update timestamp |

**Constraints:**
- UNIQUE(portal_id, external_id)
- FOREIGN KEY (portal_id) → portals(id)

### `users`
| Column | Type | Description |
|--------|------|-------------|
| id | INT AUTO_INCREMENT | Primary key |
| telegram_id | BIGINT | Telegram user ID (unique) |
| discord_id | VARCHAR(50) | Discord user ID (unique) |
| username | VARCHAR(255) | Username |
| created_at | TIMESTAMP | Creation timestamp |
| updated_at | TIMESTAMP | Last update timestamp |

**Constraints:**
- CHECK (telegram_id IS NOT NULL OR discord_id IS NOT NULL)

### `user_preferences`
| Column | Type | Description |
|--------|------|-------------|
| id | INT AUTO_INCREMENT | Primary key |
| user_id | INT | FK to users |
| keyword | VARCHAR(255) | Job search keyword |
| location | VARCHAR(255) | Preferred location |
| portal_id | INT | FK to portals (optional) |
| min_salary | VARCHAR(100) | Minimum salary |
| is_active | TINYINT(1) | Alert active status |
| created_at | TIMESTAMP | Creation timestamp |
| updated_at | TIMESTAMP | Last update timestamp |

**Constraints:**
- FOREIGN KEY (user_id) → users(id) ON DELETE CASCADE
- FOREIGN KEY (portal_id) → portals(id) ON DELETE SET NULL

## Laravel Integration

Laravel migrations are also provided in `api/database/migrations/` with the same structure. To run them:

```bash
cd api
php artisan migrate
```

## Environment Variables

Ensure your `.env` file has the correct database configuration:

```env
DB_CONNECTION=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=job_scraper
DB_USERNAME=your_username
DB_PASSWORD=your_password
```
