#!/usr/bin/env bash
set -e

APP_DIR="/var/www/itsm"
PYTHON="python3"

sudo apt update
sudo apt install -y python3-venv python3-pip nginx postgresql postgresql-contrib

sudo mkdir -p "$APP_DIR"
sudo chown -R ubuntu:ubuntu "$APP_DIR"

# Copy project files to $APP_DIR before running this script.

cd "$APP_DIR"
$PYTHON -m venv .venv
source .venv/bin/activate

pip install --upgrade pip
pip install -r deployment/requirements.txt

sudo -u postgres psql -c "CREATE DATABASE itsm;" || true
sudo -u postgres psql -c "CREATE USER itsm WITH PASSWORD 'change-me';" || true
sudo -u postgres psql -c "ALTER ROLE itsm SET client_encoding TO 'utf8';" || true
sudo -u postgres psql -c "ALTER ROLE itsm SET default_transaction_isolation TO 'read committed';" || true
sudo -u postgres psql -c "ALTER ROLE itsm SET timezone TO 'UTC';" || true
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE itsm TO itsm;" || true

$PYTHON manage.py migrate
$PYTHON manage.py collectstatic --noinput

sudo cp deployment/itsm.service /etc/systemd/system/itsm.service
sudo systemctl daemon-reload
sudo systemctl enable itsm
sudo systemctl start itsm

sudo cp deployment/nginx.conf /etc/nginx/sites-available/itsm
sudo ln -sf /etc/nginx/sites-available/itsm /etc/nginx/sites-enabled/itsm
sudo nginx -t
sudo systemctl restart nginx

echo "Setup complete. Update /var/www/itsm/.env and restart services if needed."
