# Scheduler Setup

## Cron Configuration

The scraper is configured to run twice daily (6am and 6pm UTC) via cron.

### Cron Expression
```
0 6,18 * * * cd /path/to/job-scraper-api && python scraper/scheduler.py --portals=all
```

### Setup Steps

1. **Open crontab editor:**
   ```bash
   crontab -e
   ```

2. **Add the cron entry:**
   ```bash
   # Job Scraper - runs at 6am and 6pm UTC
   0 6,18 * * * cd /home/user/job-scraper-api && python scraper/scheduler.py --portals=all >> /var/log/jobs_scraper.log 2>&1
   ```

3. **For local development (Windows Task Scheduler):**
   - Create a batch file `run_scraper.bat`:
     ```batch
     @echo off
     cd C:\path\to\job-scraper-api
     python scraper/scheduler.py --portals=all
     ```
   - Schedule with Task Scheduler to run at 6:00 AM and 6:00 PM

### Scheduler Options

```bash
# Scrape all portals (default)
python scraper/scheduler.py

# Scrape specific portals
python scraper/scheduler.py --portals=linkedin,indeed

# Scrape with custom search
python scraper/scheduler.py --keyword=python --location=remote --max-pages=3

# Scrape single portal
python scraper/scheduler.py --portals=computrabajo
```

### Environment Variables

The scheduler reads from `scraper/.env`:

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=job_scraper
DB_USER=root
DB_PASS=your_password

# Admin Discord notifications (optional)
DISCORD_ADMIN_BOT_TOKEN=your_admin_token
DISCORD_ADMIN_CHANNEL_ID=123456789

# Logging
LOG_LEVEL=INFO
```

### Logs

Logs are written to stdout. Configure log redirection in cron:
```bash
>> /var/log/jobs_scraper.log 2>&1
```

### Notifications

When `DISCORD_ADMIN_BOT_TOKEN` and `DISCORD_ADMIN_CHANNEL_ID` are configured, the scheduler sends a summary to Discord after each run.
