# Development Guide

## Setup Instructions

### Prerequisites
```bash
# Python 3.13+
python --version

# Node.js 20+
node --version

# PostgreSQL 16
psql --version

# Redis 7
redis-server --version
```

### Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
pip install -e ".[dev]"

# Environment
cp .env.example .env
# Edit .env with local settings

# Database
createdb devflow
alembic upgrade head

# Run
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend

# Install
npm install

# Environment
cp .env.local.example .env.local

# Run
npm run dev
```

### Running Tests
```bash
cd backend

# All tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Specific test file
pytest tests/unit/test_password.py -v

# Specific test class
pytest tests/unit/test_password.py::TestHashPassword -v

# Specific test
pytest tests/unit/test_password.py::TestHashPassword::test_hash_returns_string -v

# With markers
pytest -m "not slow" -v

# Parallel
pytest -n auto
```

## Code Conventions

### Python
- Follow PEP 8 (enforced by ruff)
- Use type hints everywhere
- Async/await for I/O operations
- Use `from __future__ import annotations`
- Pydantic models for data validation

### Imports (sorted by ruff)
```python
# Standard library
import logging
from datetime import datetime

# Third-party
from fastapi import APIRouter, Depends
from sqlalchemy import select

# Application
from app.core.config import settings
from app.domain.models import User
```

### Naming
- `snake_case` for variables, functions, methods
- `PascalCase` for classes, exceptions
- `UPPER_CASE` for constants
- `_leading_underscore` for private/internal

## Testing Guidelines

### Test Structure
```
tests/
├── unit/           # Unit tests (no external deps)
│   ├── test_password.py
│   ├── test_jwt.py
│   └── test_helpers.py
├── integration/    # Integration tests (DB, Redis)
│   ├── test_auth.py
│   └── test_users.py
└── api/            # API endpoint tests
    ├── test_auth_api.py
    ├── test_users_api.py
    └── test_health.py
```

### Writing Tests
- Use pytest-asyncio with `asyncio_mode = auto`
- One assertion per test where possible
- Use fixtures for reusable setup
- Mock external services (AI API, email)
- Test both success and error paths

## PR Workflow

1. Create feature branch from `main`
2. Write tests first (TDD recommended)
3. Implement changes
4. Run tests: `pytest`
5. Run linter: `ruff check .`
6. Run type checker: `mypy app`
7. Create PR with description
8. Request review
9. Squash merge to `main`

## Commit Conventions
```
feat: new feature
fix: bug fix
docs: documentation
style: formatting
refactor: code restructuring
test: adding tests
chore: maintenance
ci: CI/CD changes
```

Format: `<type>(<scope>): <description>`

Examples:
```
feat(auth): add MFA setup endpoint
fix(api): correct rate limiter key prefix
docs: add deployment guide
test(auth): add login integration tests
```
