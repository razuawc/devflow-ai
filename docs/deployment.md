# Deployment Guide

## Prerequisites

- Python 3.13+
- Node.js 20+
- PostgreSQL 16
- Redis 7
- Docker & Docker Compose (optional)

## Environment Setup

### Backend (.env)
```bash
APP_NAME=DevFlow AI
APP_VERSION=1.0.0
DEBUG=false
ENVIRONMENT=production

DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/devflow
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-256-bit-secret-key-here

SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey
SMTP_PASSWORD=your-sendgrid-api-key
SMTP_FROM_EMAIL=noreply@devflow.ai

SENTRY_DSN=https://key@sentry.io/project
```

### Frontend (.env.local)
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
NEXT_PUBLIC_SENTRY_DSN=https://key@sentry.io/project
```

## Docker Deployment

### Docker Compose
```yaml
version: "3.8"
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: devflow
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s

  redis:
    image: redis:7-alpine
    volumes:
      - redisdata:/data

  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:${DB_PASSWORD}@postgres:5432/devflow
      REDIS_URL: redis://redis:6379/0
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_started
    ports:
      - "8000:8000"

  frontend:
    build: ./frontend
    environment:
      NEXT_PUBLIC_API_URL: https://api.devflow.ai
    ports:
      - "3000:3000"

  celery:
    build: ./backend
    command: celery -A app.infrastructure.background_tasks.celery_app worker -l info
    depends_on:
      - redis
      - backend

volumes:
  pgdata:
  redisdata:
```

## Production Checklist

- [ ] SECRET_KEY changed to strong random value
- [ ] DEBUG=false in production
- [ ] Database password rotated
- [ ] SSL/TLS certificates configured
- [ ] CORS origins restricted to your domain
- [ ] Rate limiting enabled
- [ ] Sentry or error tracking configured
- [ ] Database backups scheduled
- [ ] Monitoring dashboards set up
- [ ] Health check endpoints configured
- [ ] Security headers applied
- [ ] Email service configured
- [ ] File storage backend configured (S3/MinIO)
- [ ] Redis persistence configured
- [ ] Celery worker concurrency tuned

## Monitoring Setup

### Prometheus
```yaml
scrape_configs:
  - job_name: "devflow-backend"
    static_configs:
      - targets: ["backend:8000"]
    metrics_path: "/metrics"
```

### Grafana Dashboards
- API Request Rate & Latency
- Error Rate by Endpoint
- Database Connection Pool
- Redis Cache Hit Ratio
- Celery Queue Depth
- AI API Usage & Costs

### Health Checks
```
GET /health         - Basic health
GET /api/v1/health   - Full health with DB/Redis checks
GET /metrics        - Prometheus metrics
```

## Backup Procedures

### Database
```bash
# Daily backup at 2 AM
0 2 * * * pg_dump -U postgres devflow | gzip > /backups/daily/devflow_$(date +\%Y\%m\%d).sql.gz

# Weekly full backup
0 3 * * 0 pg_dump -U postgres -Fc devflow > /backups/weekly/devflow_$(date +\%Y\%m\%d).dump
```

### File Storage
```bash
# Sync to backup bucket
aws s3 sync s3://devflow-uploads s3://devflow-backups/uploads --delete
```

## Scaling Guide

| Component | Scale Strategy | Trigger |
|-----------|---------------|---------|
| API Servers | Horizontal (load balancer) | CPU > 70% |
| Database | Read replicas | Query latency > 100ms |
| Redis | Cluster mode | Memory > 80% |
| Celery | More workers | Queue depth > 1000 |
| File Storage | S3/CDN | Bandwidth > 1 Gbps |
