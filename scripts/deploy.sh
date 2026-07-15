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

DEPLOY_DIR="/opt/devflow"
COMPOSE_FILE="${DEPLOY_DIR}/deploy/docker-compose.yml"
ENV_FILE="${DEPLOY_DIR}/deploy/.env.docker"
BACKUP_DIR="${DEPLOY_DIR}/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
MAX_HEALTH_RETRIES=30
HEALTH_RETRY_INTERVAL=5

cleanup() {
    local exit_code=$?
    if [ $exit_code -ne 0 ]; then
        log_error "Deployment failed (exit code: $exit_code)"
        rollback
    fi
    exit $exit_code
}
trap cleanup EXIT

rollback() {
    log_warn "Initiating rollback..."
    if [ -f "${BACKUP_DIR}/pre_deploy_${TIMESTAMP}.sql" ]; then
        log_info "Restoring database backup..."
        docker exec -i devflow-postgres psql -U "${POSTGRES_USER:-devflow}" "${POSTGRES_DB:-devflow}" < "${BACKUP_DIR}/pre_deploy_${TIMESTAMP}.sql" || true
    fi
    log_info "Restarting previous services..."
    docker compose -f "$COMPOSE_FILE" up -d --force-recreate || true
    log_info "Rollback completed."
}

verify_prerequisites() {
    log_info "Checking prerequisites..."
    command -v docker >/dev/null 2>&1 || { log_error "Docker is required but not installed."; exit 1; }
    command -v docker compose >/dev/null 2>&1 || { log_error "Docker Compose is required but not installed."; exit 1; }
    if [ ! -f "$COMPOSE_FILE" ]; then
        log_error "Compose file not found at ${COMPOSE_FILE}"
        exit 1
    fi
    if [ ! -f "$ENV_FILE" ]; then
        log_warn "Environment file not found at ${ENV_FILE}. Using defaults."
    fi
    log_ok "Prerequisites met."
}

backup_database() {
    log_info "Backing up database..."
    mkdir -p "$BACKUP_DIR"

    local db_user="${POSTGRES_USER:-devflow}"
    local db_name="${POSTGRES_DB:-devflow}"

    docker exec devflow-postgres pg_dump -U "$db_user" "$db_name" > "${BACKUP_DIR}/pre_deploy_${TIMESTAMP}.sql"
    gzip -f "${BACKUP_DIR}/pre_deploy_${TIMESTAMP}.sql"

    # Keep last 7 backups, remove older
    find "$BACKUP_DIR" -name "pre_deploy_*.sql.gz" -mtime +7 -delete 2>/dev/null || true

    log_ok "Database backup saved: ${BACKUP_DIR}/pre_deploy_${TIMESTAMP}.sql.gz"
}

pull_images() {
    log_info "Pulling latest Docker images..."
    docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" pull
    log_ok "Images pulled successfully."
}

run_migrations() {
    log_info "Running database migrations..."
    docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" run --rm backend alembic upgrade head
    log_ok "Migrations completed."
}

restart_services() {
    log_info "Restarting services..."
    docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" up -d --force-recreate --remove-orphans
    log_ok "Services restarted."
}

health_check() {
    log_info "Running health checks..."
    local retries=0
    local backend_healthy=false
    local frontend_healthy=false

    while [ $retries -lt $MAX_HEALTH_RETRIES ]; do
        retries=$((retries + 1))

        local backend_status
        backend_status=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health 2>/dev/null || echo "000")

        local frontend_status
        frontend_status=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3000 2>/dev/null || echo "000")

        if [ "$backend_status" = "200" ]; then
            backend_healthy=true
        fi
        if [ "$frontend_status" = "200" ]; then
            frontend_healthy=true
        fi

        if $backend_healthy && $frontend_healthy; then
            log_ok "All services are healthy!"
            return 0
        fi

        echo -ne "\r  Attempt ${retries}/${MAX_HEALTH_RETRIES} - Backend: ${backend_status} | Frontend: ${frontend_status}  "
        sleep $HEALTH_RETRY_INTERVAL
    done

    echo ""
    log_error "Health check failed after ${MAX_HEALTH_RETRIES} attempts."
    log_error "  Backend healthy: $backend_healthy"
    log_error "  Frontend healthy: $frontend_healthy"
    return 1
}

cleanup_old_images() {
    log_info "Cleaning up old Docker images..."
    docker image prune -af --filter "until=24h" 2>/dev/null || true
    docker builder prune -f 2>/dev/null || true
    log_ok "Cleanup completed."
}

main() {
    echo ""
    echo -e "${CYAN}====================================${NC}"
    echo -e "${CYAN}  DevFlow AI Deployment Script${NC}"
    echo -e "${CYAN}  $(date)${NC}"
    echo -e "${CYAN}====================================${NC}"
    echo ""

    verify_prerequisites
    backup_database
    pull_images
    run_migrations
    restart_services
    health_check
    cleanup_old_images

    echo ""
    echo -e "${GREEN}====================================${NC}"
    echo -e "${GREEN}  Deployment completed successfully!${NC}"
    echo -e "${GREEN}====================================${NC}"
}

main "$@"
