# STUDLIFE Deployment & Operations Guide

## Target Free-Tier Architecture

- **Frontend**: Static Webpack 5 production bundle (`frontend/dist/`) hosted on **Cloudflare Pages** (free tier).
- **Backend**: Django + Gunicorn on an **OCI Always Free VM** (Ubuntu LTS).
- **Database**: Self-hosted **PostgreSQL** on the same VM initially.
- **Reverse Proxy**: **Nginx** terminating HTTPS via Let's Encrypt Certbot.

### Important Free-Tier Caveats & Risks
- OCI Always Free compute instances can experience idle reclamation if CPU/network utilization remains below provider thresholds, and free storage/bandwidth are finite.
- Maintain automated offsite backups (`scripts/backup_postgres.sh`) so data can be restored cleanly if a VM is reclaimed or replaced.
- Core features operate with zero paid third-party APIs; optional AI external providers remain disabled gracefully when `AI_API_KEY` is unset.

## Step 1: PostgreSQL Setup on Ubuntu VM

```bash
sudo apt update && sudo apt install -y postgresql postgresql-contrib nginx python3-venv
sudo -u postgres psql -c "CREATE USER studlife_user WITH PASSWORD 'STRONG_PASSWORD';"
sudo -u postgres psql -c "CREATE DATABASE studlife_db OWNER studlife_user;"
```

## Step 2: Backend Setup & Migrations

```bash
cd /opt/studlife
cp .env.example .env
# Edit .env: set DJANGO_ENV=production, DJANGO_DEBUG=False, USE_SQLITE=False, strong DJANGO_SECRET_KEY, DB_*, ALLOWED_HOSTS, CORS_ALLOWED_ORIGINS
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements/prod.txt
DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py migrate
DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py collectstatic --noinput
```

## Step 3: Gunicorn + Systemd + Nginx + HTTPS

```bash
sudo cp /opt/studlife/scripts/studlife.service /etc/systemd/system/studlife.service
sudo systemctl daemon-reload
sudo systemctl enable --now studlife

sudo cp /opt/studlife/scripts/nginx-studlife.conf /etc/nginx/sites-available/studlife
sudo ln -sf /etc/nginx/sites-available/studlife /etc/nginx/sites-enabled/studlife
sudo nginx -t && sudo systemctl reload nginx

# Provision HTTPS certificate
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d api.studlife.example.com
```

## Step 4: Frontend Build & Cloudflare Pages

1. Set `REACT_APP_API_BASE_URL=https://api.studlife.example.com/api/v1` in Cloudflare Pages environment variables.
2. Build command: `cd frontend && npm ci && npm run build`
3. Build output directory: `frontend/dist`
4. Add SPA fallback `_redirects` rule (`/* /index.html 200`) if deploying directly.

## Step 5: Database Backups & Restore

```bash
chmod +x /opt/studlife/scripts/backup_postgres.sh
# Cron daily at 02:30 UTC: 30 2 * * * /opt/studlife/scripts/backup_postgres.sh

# Restore:
pg_restore -U studlife_user -h 127.0.0.1 -d studlife_db --clean /var/backups/studlife/studlife_YYYYMMDD_HHMMSS.dump
```

## Troubleshooting

- **502 Bad Gateway**: Check `sudo systemctl status studlife` and `journalctl -u studlife -n 50`.
- **CORS errors**: Ensure `CORS_ALLOWED_ORIGINS` in `.env` matches your Cloudflare Pages domain (`https://...pages.dev`).
- **413 Payload Too Large**: Verify Nginx `client_max_body_size 26M;` matches `MAX_UPLOAD_SIZE_MB=25`.
