#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-/var/backups/studlife}"
DB_NAME="${DB_NAME:-studlife_db}"
DB_USER="${DB_USER:-studlife_user}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

mkdir -p "${BACKUP_DIR}"
pg_dump -U "${DB_USER}" -h 127.0.0.1 -Fc "${DB_NAME}" -f "${BACKUP_DIR}/studlife_${TIMESTAMP}.dump"

# Retain last 14 daily backups
find "${BACKUP_DIR}" -name "studlife_*.dump" -mtime +14 -delete
echo "Backup created: ${BACKUP_DIR}/studlife_${TIMESTAMP}.dump"
