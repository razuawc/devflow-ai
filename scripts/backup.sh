#!/usr/bin/env bash
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

log_info()  { echo -e "${CYAN}[INFO]${NC}  $1"; }
log_ok()    { echo -e "${GREEN}[OK]${NC}    $1"; }
log_warn()  { echo -e "${YELLOW}[WARN]${NC}  $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

BACKUP_DIR="${BACKUP_DIR:-/opt/devflow/backups}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RETENTION_DAYS="${RETENTION_DAYS:-30}"

POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"
POSTGRES_USER="${POSTGRES_USER:-devflow}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-}"
POSTGRES_DB="${POSTGRES_DB:-devflow}"

UPLOAD_DIR="${UPLOAD_DIR:-/opt/devflow/uploads}"

mkdir -p "$BACKUP_DIR"

log_info "Starting backup process at $(date)..."
log_info "Backup directory: ${BACKUP_DIR}"

backup_postgres() {
    log_info "Backing up PostgreSQL database..."

    local backup_file="${BACKUP_DIR}/database_${TIMESTAMP}.sql.gz"

    if [ -n "$POSTGRES_PASSWORD" ]; then
        export PGPASSWORD="$POSTGRES_PASSWORD"
    fi

    if pg_dump \
        -h "$POSTGRES_HOST" \
        -p "$POSTGRES_PORT" \
        -U "$POSTGRES_USER" \
        -d "$POSTGRES_DB" \
        --clean \
        --if-exists \
        --no-owner \
        --no-privileges \
        | gzip > "$backup_file"
    then
        local size
        size=$(du -h "$backup_file" | cut -f1)
        log_ok "Database backup created: ${backup_file} (${size})"
    else
        log_error "Database backup failed!"
        return 1
    fi

    unset PGPASSWORD
    return 0
}

backup_uploads() {
    if [ ! -d "$UPLOAD_DIR" ]; then
        log_warn "Upload directory not found: ${UPLOAD_DIR}. Skipping."
        return 0
    fi

    log_info "Backing up uploaded files..."
    local backup_file="${BACKUP_DIR}/uploads_${TIMESTAMP}.tar.gz"

    if tar -czf "$backup_file" -C "$(dirname "$UPLOAD_DIR")" "$(basename "$UPLOAD_DIR")" 2>/dev/null; then
        local size
        size=$(du -h "$backup_file" | cut -f1)
        log_ok "Uploads backup created: ${backup_file} (${size})"
    else
        log_warn "Uploads backup encountered issues (directory may be empty)."
    fi
}

prune_old_backups() {
    log_info "Pruning backups older than ${RETENTION_DAYS} days..."
    local count=0

    local old_files
    old_files=$(find "$BACKUP_DIR" -name "*.sql.gz" -o -name "*.tar.gz" -type f -mtime +"$RETENTION_DAYS" 2>/dev/null || true)

    if [ -n "$old_files" ]; then
        count=$(echo "$old_files" | wc -l)
        echo "$old_files" | xargs rm -f
        log_ok "Removed ${count} old backup(s)."
    else
        log_info "No old backups to prune."
    fi
}

verify_backups() {
    log_info "Verifying backup integrity..."
    local errors=0

    for f in "$BACKUP_DIR"/*.sql.gz; do
        [ -f "$f" ] || continue
        if ! gzip -t "$f" 2>/dev/null; then
            log_error "Corrupt backup file: $f"
            errors=$((errors + 1))
        fi
    done

    for f in "$BACKUP_DIR"/*.tar.gz; do
        [ -f "$f" ] || continue
        if ! tar -tzf "$f" >/dev/null 2>&1; then
            log_error "Corrupt backup file: $f"
            errors=$((errors + 1))
        fi
    done

    if [ "$errors" -eq 0 ]; then
        log_ok "All backups verified successfully."
    else
        log_error "${errors} backup file(s) are corrupt."
    fi

    return "$errors"
}

list_recent_backups() {
    echo ""
    log_info "Recent backups:"
    ls -lh "$BACKUP_DIR" 2>/dev/null | tail -10 || echo "  (none)"
    echo ""
}

main() {
    echo ""
    echo -e "${CYAN}================================${NC}"
    echo -e "${CYAN}  DevFlow AI Backup Script${NC}"
    echo -e "${CYAN}  $(date)${NC}"
    echo -e "${CYAN}================================${NC}"
    echo ""

    backup_postgres
    backup_uploads
    verify_backups || true
    prune_old_backups
    list_recent_backups

    echo ""
    echo -e "${GREEN}================================${NC}"
    echo -e "${GREEN}  Backup completed successfully!${NC}"
    echo -e "${GREEN}================================${NC}"
}

main "$@"
