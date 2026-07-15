# DevFlow AI - Backend

Production-ready AI-powered SaaS backend built with FastAPI.

## Tech Stack
- FastAPI + Python 3.13
- SQLAlchemy 2.0 + Alembic
- PostgreSQL + Redis
- Celery for background tasks
- JWT + OAuth2 + MFA authentication
- OpenAI-compatible AI integration
- Prometheus metrics
- Structured logging

## Quick Start

```bash
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

## API Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure
```
app/
├── domain/          # Enterprise business logic
├── application/     # Use cases & services
├── infrastructure/  # DB, cache, AI, storage
├── api/             # REST endpoints
├── schemas/         # Pydantic models
├── core/            # Config & constants
└── utils/           # Helpers
```
