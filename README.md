<div align="center">

# 🤖 DevFlow AI

**AI-Powered Software Development & Project Management Platform**

[![GitHub](https://img.shields.io/badge/GitHub-razuawc-181717?style=flat-square&logo=github)](https://github.com/razuawc?tab=repositories)
[![License](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.0.0-green.svg?style=flat-square)](#)
[![Python](https://img.shields.io/badge/python-3.13+-3776AB?style=flat-square&logo=python&logoColor=white)](backend/pyproject.toml)
[![Node](https://img.shields.io/badge/node-20+-339933?style=flat-square&logo=node.js&logoColor=white)](frontend/package.json)
[![Docker](https://img.shields.io/badge/docker-ready-2496ED?style=flat-square&logo=docker&logoColor=white)](deploy/docker/docker-compose.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi)](backend/pyproject.toml)
[![Next.js](https://img.shields.io/badge/Next.js-15-000000?style=flat-square&logo=next.js)](frontend/package.json)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react)](frontend/package.json)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat-square&logo=postgresql)](#)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D?style=flat-square&logo=redis)](#)
[![Code style](https://img.shields.io/badge/code%20style-ruff-000000?style=flat-square)](#)
[![PRs](https://img.shields.io/badge/PRs-welcome-brightgreen.svg?style=flat-square)](#)

---

</div>

**DevFlow AI** is an open-source platform that helps developers and software teams plan, design, develop, test, deploy, and monitor software projects with AI assistance. It combines AI-powered chat, document summarization, content generation, semantic search, and workflow automation with enterprise-grade features — multi-tenant RBAC, subscription billing, MFA, audit logging, and real-time streaming.

> Built for developers, engineering teams, and organizations that need a production-ready AI platform with a polished admin panel and dashboard out of the box.

---

## 🎯 Goal

Build an open-source platform that helps developers and software teams **plan, design, develop, test, deploy, and monitor** software projects with AI assistance.

This repository is **production-ready, scalable, secure, well-documented**, and follows modern software engineering best practices.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🧠 **AI Chat Assistant** | Real-time streaming chat with OpenAI-compatible models |
| 📄 **Document Summarizer** | Upload PDFs, DOCX, TXT — get instant AI summaries |
| ✍️ **Content Generator** | Generate blog posts, reports, marketing copy, and more |
| 🔍 **Semantic Search** | Embedding-powered vector search across documents |
| 🔄 **Workflow Automation** | Chain AI actions into repeatable workflows |
| 🧑‍💼 **RBAC & Teams** | 5 roles with granular permissions per organization |
| 🔐 **Multi-Factor Auth** | TOTP-based MFA + Google/Microsoft OAuth2 |
| 💳 **Subscription Billing** | Stripe integration with tiered plans (Free → Enterprise) |
| 📊 **Analytics Dashboard** | Usage metrics, revenue charts, user growth, AI stats |
| 🛡️ **Audit Logging** | Full event trail for every user action |
| 🔑 **API Key Management** | Programmatic access with scoped keys |
| 🚩 **Feature Flags** | Toggle features on/off without redeploying |
| 📧 **Email Notifications** | SMTP-based transactional emails |
| ⚡ **Background Jobs** | Celery workers for async processing |
| 📈 **Monitoring** | Prometheus metrics + Grafana dashboards |

---

## 📸 Screenshots

> ![Dashboard](https://via.placeholder.com/800x450/1a1a2e/e0e0e0?text=Dashboard+%26+Analytics)
> _Dashboard with real-time usage charts and revenue metrics_
>
> ![AI Chat](https://via.placeholder.com/800x450/1a1a2e/e0e0e0?text=AI+Chat+with+Streaming)
> _AI Chat interface with SSE streaming and conversation history_
>
> ![Admin Panel](https://via.placeholder.com/800x450/1a1a2e/e0e0e0?text=Admin+Panel)
> _Admin panel — user management, audit logs, feature flags_
>
> ![Billing](https://via.placeholder.com/800x450/1a1a2e/e0e0e0?text=Billing+%26+Subscriptions)
> _Subscription management with Stripe integration_

---

## 🚀 Demo

| Resource | URL |
|----------|-----|
| 🌐 **Frontend** | `http://localhost:3000` |
| ⚙️ **Backend API** | `http://localhost:8000/api/v1` |
| 📖 **API Docs (Swagger)** | `http://localhost:8000/docs` |
| 📗 **API Docs (ReDoc)** | `http://localhost:8000/redoc` |
| 📊 **Grafana** | `http://localhost:3001` |
| 📈 **Prometheus** | `http://localhost:9090` |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | Next.js 15, React 19, TypeScript, Tailwind CSS, Shadcn UI, Framer Motion, Recharts, Zustand, React Query (TanStack Query v5), Zod |
| **Backend** | FastAPI 0.115+, Python 3.13, SQLAlchemy 2.0 (async), Alembic, Pydantic v2, Celery |
| **Database** | PostgreSQL 16 (async via asyncpg), Redis 7 (cache + broker) |
| **Authentication** | JWT (access + refresh), OAuth2 (Google, Microsoft), TOTP MFA, bcrypt |
| **AI / ML** | OpenAI API (chat, embeddings), tiktoken, sentence-transformers |
| **Deployment** | Docker Compose (8 services), Nginx (reverse proxy) |
| **DevOps** | GitHub Actions CI/CD, Prometheus, Grafana, OpenTelemetry |
| **Testing** | pytest, pytest-asyncio, Playwright (E2E), Jest, Testing Library |
| **Cloud** | AWS S3 / S3-compatible storage, SMTP email |
| **Other Tools** | Ruff (linting), structlog, python-jose, pyotp, boto3, httpx-oauth |

---

## 🏗️ Architecture

DevFlow AI follows **Clean Architecture** principles with a strict separation of concerns across four layers:

![Clean Architecture](https://via.placeholder.com/800x400/1a1a2e/e0e0e0?text=Clean+Architecture+Diagram)

```mermaid
flowchart TB
    subgraph Client["Client Layer"]
        NEXT["Next.js 15 Frontend<br/>React 19 / TypeScript / Tailwind"]
    end

    subgraph API["API Layer"]
        ROUTER["FastAPI Router v1"]
        DEP["Dependencies<br/>Auth / Rate Limit / Pagination"]
        SCHEMAS["Pydantic Schemas"]
    end

    subgraph APP["Application Layer"]
        SVC["Services<br/>Auth / User / Org / AI /<br/>Billing / Analytics / Audit"]
        UC["Use Cases"]
    end

    subgraph DOMAIN["Domain Layer"]
        MODELS["Entities & Aggregates"]
        IFACES["Repository Interfaces"]
    end

    subgraph INFRA["Infrastructure Layer"]
        DB["PostgreSQL 16<br/>SQLAlchemy 2.0 Async"]
        CACHE["Redis 7<br/>Cache / Session / Rate Limit"]
        AI["OpenAI API<br/>Chat / Embeddings"]
        STORE["S3 / Local Storage"]
        EMAIL["SMTP Mailer"]
        JOBS["Celery Workers<br/>5 Queues"]
        LOG["structlog<br/>Structured Logging"]
    end

    NEXT -->|HTTP / SSE| ROUTER
    ROUTER --> DEP
    ROUTER --> SCHEMAS
    SCHEMAS --> SVC
    SVC --> UC
    UC --> IFACES
    UC --> MODELS
    IFACES --> DB
    IFACES --> CACHE
    IFACES --> STORE
    SVC --> AI
    SVC --> EMAIL
    SVC --> JOBS
    SVC --> LOG
    JOBS --> AI
    JOBS --> DB
    JOBS --> EMAIL
```

**Key design decisions:**
- **API Layer** — FastAPI routers with dependency injection for auth, rate limiting, and pagination
- **Application Layer** — Orchestrates business logic via services and use cases
- **Domain Layer** — Pure Python entities with no framework coupling
- **Infrastructure Layer** — Concrete implementations of database, cache, AI, storage, and task queue

---

## 📁 Folder Structure

```
DevFlow AI/
├── backend/                         # FastAPI Python backend
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                  # FastAPI app entry point
│   │   ├── api/
│   │   │   ├── deps/                # Auth & rate-limit dependencies
│   │   │   │   └── auth_deps.py
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       └── endpoints/
│   │   │           ├── auth.py      # 13 auth endpoints
│   │   │           ├── users.py
│   │   │           ├── organizations.py
│   │   │           ├── ai.py        # 14 AI endpoints + SSE
│   │   │           ├── documents.py
│   │   │           ├── analytics.py
│   │   │           ├── billing.py
│   │   │           └── admin.py
│   │   ├── application/
│   │   │   ├── dto/
│   │   │   ├── services/           # Business logic
│   │   │   │   ├── auth_service.py
│   │   │   │   ├── user_service.py
│   │   │   │   ├── organization_service.py
│   │   │   │   ├── ai_service.py
│   │   │   │   ├── billing_service.py
│   │   │   │   ├── document_service.py
│   │   │   │   ├── analytics_service.py
│   │   │   │   ├── audit_service.py
│   │   │   │   ├── notification_service.py
│   │   │   │   └── usage_tracker.py
│   │   │   └── use_cases/
│   │   ├── core/
│   │   │   ├── config.py           # Pydantic settings
│   │   │   └── constants.py        # Enums, roles, permissions
│   │   ├── domain/
│   │   │   ├── interfaces/
│   │   │   └── models/
│   │   │       └── sqlalchemy_models.py  # 15 ORM models
│   │   ├── infrastructure/
│   │   │   ├── ai/openai_client.py
│   │   │   ├── background_tasks/celery_app.py
│   │   │   ├── cache/redis.py
│   │   │   ├── database/session.py
│   │   │   ├── logging/logger.py
│   │   │   ├── security/
│   │   │   │   ├── jwt.py
│   │   │   │   └── password.py
│   │   │   └── storage/file_storage.py
│   │   ├── schemas/                # Pydantic request/response
│   │   │   ├── auth.py
│   │   │   ├── user.py
│   │   │   ├── organization.py
│   │   │   ├── ai.py
│   │   │   ├── billing.py
│   │   │   ├── audit.py
│   │   │   └── common.py
│   │   └── utils/helpers.py
│   ├── migrations/                 # Alembic
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── unit/
│   │   │   ├── test_password.py
│   │   │   ├── test_jwt.py
│   │   │   └── test_helpers.py
│   │   ├── integration/
│   │   │   ├── test_auth.py
│   │   │   └── test_users.py
│   │   └── api/
│   │       ├── test_auth_api.py
│   │       ├── test_users_api.py
│   │       └── test_health.py
│   ├── scripts/
│   │   ├── init_db.py
│   │   └── create_super_admin.py
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── pytest.ini
│   └── .env.example
├── frontend/                        # Next.js frontend
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── loading.tsx
│   │   │   ├── error.tsx
│   │   │   ├── not-found.tsx
│   │   │   ├── middleware.ts
│   │   │   ├── (marketing)/         # Landing, pricing
│   │   │   ├── (auth)/              # Login, register, MFA
│   │   │   └── (dashboard)/         # Dashboard, admin, AI, etc.
│   │   ├── components/
│   │   │   ├── ui/                  # 24 Shadcn UI components
│   │   │   ├── auth/
│   │   │   ├── ai/
│   │   │   ├── dashboard/
│   │   │   ├── admin/
│   │   │   ├── marketing/
│   │   │   └── providers/
│   │   ├── hooks/                   # React Query hooks
│   │   ├── lib/                     # Axios, validations, utils
│   │   ├── styles/globals.css
│   │   └── types/
│   ├── next.config.ts
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── package.json
├── deploy/
│   └── docker/                      # Docker Compose + configs
│       ├── docker-compose.yml       # 8 services
│       ├── Dockerfile.backend
│       ├── Dockerfile.frontend
│       ├── nginx.conf
│       ├── prometheus.yml
│       └── grafana/
├── docs/                            # Extended documentation
│   ├── architecture.md
│   ├── api.md
│   ├── database.md
│   ├── deployment.md
│   ├── development.md
│   └── security.md
├── scripts/
│   ├── backup.sh
│   └── deploy.sh
├── .github/workflows/
│   ├── ci.yml                       # Lint → Test → Build → E2E
│   └── deploy.yml                   # Build → Push → SSH → Rollback
├── README.md
└── main.py
```

---

## 📦 Installation

### Clone Repository

```bash
git clone https://github.com/razuawc/devflow-ai.git
cd devflow-ai
```

### Backend Setup

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env with your database URLs, API keys, etc.

alembic upgrade head
python scripts/create_super_admin.py  # Create initial admin user
```

### Frontend Setup

```bash
cd frontend
npm install
cp .env.local.example .env.local
# Edit .env.local with your API URL
npm run dev
```

### Environment Variables

**Backend (`.env`):**

```env
APP_NAME=DevFlow AI
APP_VERSION=1.0.0
DEBUG=false
ENVIRONMENT=development

# Server
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
CORS_ORIGINS=["http://localhost:3000"]

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/devflow
DATABASE_SYNC_URL=postgresql://postgres:postgres@localhost:5432/devflow

# Redis
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2

# JWT
SECRET_KEY=your-secure-secret-key-change-in-production
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# OAuth
OAUTH_GOOGLE_CLIENT_ID=
OAUTH_GOOGLE_CLIENT_SECRET=
OAUTH_MICROSOFT_CLIENT_ID=
OAUTH_MICROSOFT_CLIENT_SECRET=

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_DEFAULT_MODEL=gpt-4o

# Storage
STORAGE_BACKEND=local
STORAGE_LOCAL_PATH=storage/uploads

# SMTP
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=noreply@devflow.ai
```

**Frontend (`.env.local`):**

```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_APP_URL=http://localhost:3000
NEXT_PUBLIC_GOOGLE_CLIENT_ID=
NEXT_PUBLIC_MICROSOFT_CLIENT_ID=
```

---

## 🚀 Running the Project

### Development

```bash
# Terminal 1 — Database
docker run -d --name devflow-pg -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:16
docker run -d --name devflow-redis -p 6379:6379 redis:7

# Terminal 2 — Backend
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 3 — Celery worker
cd backend
celery -A app.infrastructure.background_tasks.celery_app worker -l info -Q default,ai,email,analytics,admin

# Terminal 4 — Frontend
cd frontend
npm run dev
```

### Production

```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

cd frontend
npm run build
npm start
```

### Docker (Single Service)

```bash
# Backend
docker build -f deploy/docker/Dockerfile.backend -t devflow-backend .
docker run -p 8000:8000 --env-file backend/.env devflow-backend

# Frontend
docker build -f deploy/docker/Dockerfile.frontend -t devflow-frontend .
docker run -p 3000:3000 devflow-frontend
```

### Docker Compose (Full Stack — 8 Services)

```bash
cd deploy/docker
docker-compose up -d          # Start all services
docker-compose logs -f        # Follow logs
docker-compose down           # Stop all services
```

**Services started:** `postgres` · `redis` · `backend` · `celery` · `frontend` · `nginx` · `prometheus` · `grafana`

---

## 📖 API Documentation

### Important Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/auth/register` | Create new user account |
| `POST` | `/api/v1/auth/login` | Login with email & password |
| `POST` | `/api/v1/auth/refresh` | Refresh JWT access token |
| `POST` | `/api/v1/auth/logout` | Invalidate refresh token |
| `POST` | `/api/v1/auth/mfa/enable` | Enable TOTP MFA |
| `POST` | `/api/v1/auth/mfa/verify` | Verify MFA code |
| `POST` | `/api/v1/auth/oauth/{provider}` | OAuth2 login (google/microsoft) |
| `POST` | `/api/v1/auth/forgot-password` | Send password reset email |
| `POST` | `/api/v1/auth/reset-password` | Reset password with token |
| `GET` | `/api/v1/users/me` | Get current user profile |
| `PUT` | `/api/v1/users/me` | Update current user profile |
| `GET` | `/api/v1/users` | List users (admin/org_admin) |
| `POST` | `/api/v1/orgs` | Create organization |
| `GET` | `/api/v1/orgs/{id}` | Get organization details |
| `POST` | `/api/v1/ai/chat` | Send AI chat message |
| `GET` | `/api/v1/ai/chat/stream` | SSE streaming chat |
| `POST` | `/api/v1/ai/summarize` | Summarize document |
| `POST` | `/api/v1/ai/generate` | Generate content |
| `POST` | `/api/v1/ai/embeddings` | Create text embeddings |
| `POST` | `/api/v1/documents/upload` | Upload a document |
| `GET` | `/api/v1/documents` | List user documents |
| `GET` | `/api/v1/analytics/usage` | Usage statistics |
| `GET` | `/api/v1/analytics/revenue` | Revenue analytics (admin) |
| `GET` | `/api/v1/admin/users` | Admin — list all users |
| `GET` | `/api/v1/admin/health` | System health check |
| `POST` | `/api/v1/billing/create-checkout` | Create Stripe checkout |
| `POST` | `/api/v1/billing/webhook` | Stripe webhook handler |

Full API documentation is available at `/docs` (Swagger) or `/redoc` (ReDoc) when the backend is running.

---

## 🗄️ Database

DevFlow AI uses **PostgreSQL 16** with async SQLAlchemy 2.0 and Alembic for migrations.

**Core models (15 ORM tables):**
- User, OAuthAccount, Session, ApiKey
- Organization
- AuditLog
- AIConversation, AIMessage, Document, PromptTemplate, AIWorkflow
- Subscription, FeatureFlag, UsageRecord

### Migrations

```bash
cd backend

# Create a migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1

# View history
alembic history
```

### ER Diagram

```mermaid
erDiagram
    User ||--o{ Organization : "belongs to"
    User ||--o{ OAuthAccount : has
    User ||--o{ Session : has
    User ||--o{ ApiKey : owns
    User ||--o{ AuditLog : "triggers"
    User ||--o{ AIConversation : has
    User ||--o{ Document : uploads
    User ||--o{ UsageRecord : generates
    Organization ||--o{ User : contains
    Organization ||--o{ Subscription : has
    Organization ||--o{ FeatureFlag : configures
    AIConversation ||--o{ AIMessage : contains
    AIConversation ||--o{ AIWorkflow : uses
    PromptTemplate ||--o{ AIWorkflow : "used in"
```

---

## 🔐 Authentication

### Login Flow

```
User → POST /auth/login → Validate credentials → Issue JWT (access + refresh) → MFA challenge (if enabled) → Authenticated
```

### JWT

- **Algorithm:** HS256
- **Access token:** Short-lived (default 30 min)
- **Refresh token:** Long-lived (default 7 days) stored as HTTP-only cookie
- **Issuer:** `devflow-ai`
- **Audience:** `devflow-ai-users`

### Refresh Token Rotation

Refresh tokens are one-time use. Each refresh issues a new refresh token and invalidates the old one, providing protection against token theft.

### Role-Based Access Control (RBAC)

Every endpoint is guarded by a `RoleChecker` dependency that validates permissions at runtime. Permissions are granular strings (`user:create`, `ai:chat`, `admin:panel`, etc.) mapped to roles in `constants.py`.

---

## 👥 User Roles

| Role | Description | Key Permissions |
|------|-------------|-----------------|
| 👑 **Super Admin** | Full system access | All permissions across all orgs |
| 🏢 **Org Admin** | Manages a single org | User CRUD, billing, team management, API keys |
| 👔 **Manager** | Team lead within org | Create users, AI features, audit read, team manage |
| 🧑‍💻 **Employee** | Team member | AI chat, summarize, generate, read org info |
| 👤 **Customer** | End user | AI chat & summarize only |

---

## 🌐 Deployment

### Docker

The stack ships with a production-grade Docker Compose setup:

```bash
cd deploy/docker
docker-compose -f docker-compose.yml up -d
```

**Services:**

| Service | Port | Description |
|---------|------|-------------|
| `nginx` | 80 / 443 | Reverse proxy with SSL termination |
| `backend` | 8000 | FastAPI (4 workers) |
| `frontend` | 3000 | Next.js standalone |
| `celery` | — | Background task workers |
| `postgres` | 5432 | Database |
| `redis` | 6379 | Cache & message broker |
| `prometheus` | 9090 | Metrics collection |
| `grafana` | 3001 | Dashboards & alerting |

### Nginx

Nginx configuration is provided at `deploy/docker/nginx.conf` with:
- Reverse proxy to backend (API) and frontend
- SSL support
- Gzip compression
- Security headers (HSTS, CSP, X-Frame-Options)
- Rate limiting
- Static file caching

### CI/CD (GitHub Actions)

**`.github/workflows/ci.yml`**
- Lint with Ruff (Python) and ESLint (TypeScript)
- TypeScript type checking
- Run pytest (unit + integration + API)
- Build Docker images
- Run Playwright E2E tests

**`.github/workflows/deploy.yml`**
- Build & push Docker images to registry
- SSH into production server
- Deploy via Docker Compose
- Built-in rollback on failure

---

## 🧪 Testing

```bash
# Backend — all tests
cd backend
pytest                          # Run all tests
pytest -v                       # Verbose
pytest --cov=app                # With coverage report
pytest tests/unit/              # Unit tests only
pytest tests/integration/       # Integration tests only
pytest tests/api/               # API tests only

# Frontend — unit tests
cd frontend
npm test                        # Jest
npm run test:e2e                # Playwright E2E
npx playwright show-report      # View E2E report

# Run type checking
npm run typecheck               # tsc --noEmit
npm run lint                    # ESLint
```

---

## ⚡ Performance

| Technique | Implementation |
|-----------|---------------|
| 🗃️ **Database Indexing** | Composite indexes on foreign keys, JSONB indexes on metadata |
| 🧠 **Query Optimization** | Eager loading, selectinload, pagination via cursor/offset |
| 🔄 **Redis Caching** | Session data, rate limits, frequent queries, Celery result backend |
| 📦 **Connection Pooling** | SQLAlchemy async pool + Redis pool |
| ⚙️ **Background Processing** | Celery workers with 5 dedicated queues (default, ai, email, analytics, admin) |
| 🖼️ **Lazy Loading** | React Query with stale-while-revalidate, image lazy loading |
| 📄 **Pagination** | All list endpoints support pagination with configurable page sizes |
| 🎯 **Bundle Optimization** | Next.js automatic code splitting, tree shaking, dynamic imports |
| 🚄 **Edge Caching** | CDN-ready static assets, Nginx caching for API responses |
| 📉 **Monitoring** | Prometheus metrics + Grafana dashboards for bottleneck detection |

---

## 🛡️ Security

| Measure | Details |
|---------|---------|
| 🔑 **JWT Auth** | Signed tokens with short expiry, refresh rotation |
| 🔒 **HTTPS** | Nginx SSL termination with HSTS headers |
| 🌐 **CORS** | Strict origin whitelist, credentials policy |
| 🚦 **Rate Limiting** | Per-endpoint limits (auth: 10/min, AI: 30/min, default: 100/min) |
| ✅ **Input Validation** | Pydantic V2 schema validation on all endpoints |
| 🧪 **SQL Injection** | SQLAlchemy parameterized queries — no raw SQL |
| 🛡️ **XSS Protection** | CSP headers, React's built-in sanitization, output encoding |
| 🔐 **Password Security** | bcrypt hashing, minimum 12 chars, lockout after 5 failed attempts |
| 📋 **Audit Trail** | Every sensitive action logged with user, IP, timestamp, and metadata |
| 🎭 **MFA** | TOTP-based multi-factor authentication via authenticator apps |
| 🔄 **OAuth2** | Google & Microsoft OAuth with PKCE flow |
| 🔑 **API Keys** | Scoped, revocable, rate-limited programmatic access |
| 📧 **Email Verification** | Required before full access (configurable) |
| ⏰ **Session Timeout** | Automatic session expiry after inactivity |

---

## 🗺️ Roadmap

- [x] Core backend (FastAPI + Clean Architecture)
- [x] Frontend (Next.js 15 + Tailwind + Shadcn)
- [x] Authentication (JWT, OAuth2, MFA)
- [x] RBAC with dynamic permissions
- [x] AI Chat with streaming
- [x] Document summarization & content generation
- [x] Semantic search with embeddings
- [x] Subscription billing (Stripe)
- [x] Admin panel & analytics dashboard
- [x] Audit logging
- [x] Docker Compose deployment (8 services)
- [x] CI/CD pipelines
- [x] Monitoring (Prometheus + Grafana)
- [ ] Webhook system for external integrations
- [ ] Multi-language i18n support
- [ ] Mobile app (React Native)
- [ ] Real-time notifications (WebSockets)
- [ ] Advanced workflow builder (drag & drop)
- [ ] Team collaboration spaces
- [ ] Custom AI model fine-tuning interface
- [ ] SOC 2 / GDPR compliance documentation
- [ ] Performance benchmarking suite

---

## 🤝 Contributing

Contributions are welcome! Here's how to get involved:

1. **Fork** the repository
2. **Create a feature branch** (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'feat: add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open a Pull Request**

Please ensure your code passes all checks before submitting:
```bash
cd backend && ruff check . && pytest
cd frontend && npm run lint && npm run typecheck
```

---

## 📐 Coding Standards

| Practice | Standard |
|----------|----------|
| 🐍 **Python Linting** | Ruff (all rules enabled, line length 120) |
| 🟦 **TypeScript Linting** | ESLint with Next.js config |
| 📝 **Commit Convention** | [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`) |
| 🎨 **Code Formatting** | Ruff formatter (Python) / Prettier (TypeScript) |
| 🔍 **Type Checking** | mypy (Python) / tsc --noEmit (TypeScript) |
| ✅ **Pre-commit** | Pre-commit hooks configured via `.pre-commit-config.yaml` |

---

## 📋 Changelog

### v1.0.0 (2025-Q3)
- Initial release
- Full backend with Clean Architecture (15 models, 22 endpoints)
- Next.js 15 frontend with dashboard, admin, AI chat
- JWT + OAuth2 + MFA authentication
- RBAC with 5 roles and granular permissions
- AI chat, summarization, content generation, semantic search
- Stripe subscription billing
- Docker Compose for 8 production services
- Prometheus + Grafana monitoring
- CI/CD with GitHub Actions
- 185+ files across backend, frontend, devops, and docs

---

## ❓ FAQ

**Q: What databases does DevFlow AI support?**
A: PostgreSQL 16 (primary) with async SQLAlchemy. Redis for caching and Celery broker.

**Q: Can I use a different AI provider?**
A: Yes. The AI client is OpenAI-compatible — swap the `OPENAI_BASE_URL` to use Anthropic, Groq, Together, or any OpenAI-compatible provider.

**Q: How do I create the first admin user?**
A: Run `python scripts/create_super_admin.py` after applying migrations.

**Q: Do I need Stripe to run the platform?**
A: No. The billing module gracefully handles missing Stripe keys — subscription features are disabled but everything else works.

**Q: Is there a demo / sandbox environment?**
A: Not yet. Run the project locally with Docker Compose for a full sandbox.

---

## 🔧 Troubleshooting

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError` | Ensure you're in the virtual environment: `source .venv/bin/activate` |
| Database connection refused | Is PostgreSQL running? `docker ps` to check. Verify `DATABASE_URL` in `.env` |
| `alembic upgrade head` fails | Ensure the database exists: `createdb devflow` or use `python scripts/init_db.py` |
| OAuth callback not working | Check `NEXT_PUBLIC_APP_URL` matches your actual origin. Configure redirect URIs in Google/Microsoft console |
| AI streaming not showing | Verify `OPENAI_API_KEY` is set. Check browser console for SSE errors |
| Docker build slow | Docker layer caching — avoid changing `requirements.txt` unless needed |
| Celery tasks not executing | Is Redis running? Verify `CELERY_BROKER_URL`. Check `celery -A ... worker` starts without errors |
| Frontend blank page | Run `npm run typecheck` to catch TypeScript errors. Check browser console for API connection issues |

---

## 📄 License

Distributed under the **MIT License**. See [LICENSE](LICENSE) for more information.

---

## 👨‍💻 Author

**Razu Ahmed** — Full-Stack Developer & Cloud Architect

| Platform | Link |
|----------|------|
| 🌐 **Portfolio** | [deskcore-365.lovable.app](https://deskcore-365.lovable.app/) |
| 🔗 **LinkedIn** | [linkedin.com/in/razudc365](https://www.linkedin.com/in/razudc365/) |
| 🐦 **X / Twitter** | [@razuawc](https://x.com/razuawc) |
| 💻 **GitHub** | [github.com/razuawc](https://github.com/razuawc?tab=repositories) |
| 📧 **Email** | [razuawc@gmail.com](mailto:razuawc@gmail.com) |
| 📱 **WhatsApp** | [+880 1714-642388](https://wa.me/8801714642388) |

---

## 📬 Support

- 📧 **Email:** [razuawc@gmail.com](mailto:razuawc@gmail.com)
- 🐛 **Issues:** [GitHub Issues](https://github.com/razuawc/devflow-ai/issues)
- 💬 **WhatsApp:** [+880 1714-642388](https://wa.me/8801714642388)

---

## 🙏 Acknowledgements

- [Next.js](https://nextjs.org/) — React framework
- [FastAPI](https://fastapi.tiangolo.com/) — Python API framework
- [SQLAlchemy](https://www.sqlalchemy.org/) — ORM
- [Shadcn UI](https://ui.shadcn.com/) — UI component library
- [Tailwind CSS](https://tailwindcss.com/) — Utility-first CSS
- [TanStack Query](https://tanstack.com/query) — Data fetching & caching
- [Zustand](https://github.com/pmndrs/zustand) — State management
- [Framer Motion](https://www.framer.com/motion/) — Animations
- [Recharts](https://recharts.org/) — Charting library
- [Celery](https://docs.celeryq.dev/) — Task queue
- [Redis](https://redis.io/) — Cache & message broker
- [PostgreSQL](https://www.postgresql.org/) — Database
- [Docker](https://www.docker.com/) — Containerization
- [Prometheus](https://prometheus.io/) — Monitoring
- [Grafana](https://grafana.com/) — Dashboards
- [OpenAI](https://openai.com/) — AI models
- [Stripe](https://stripe.com/) — Payment processing
- [Pydantic](https://pydantic.dev/) — Data validation
- [Alembic](https://alembic.sqlalchemy.org/) — Database migrations

---

<div align="center">

**DevFlow AI** — Built with ❤️ by Razu Ahmed

If you find this project useful, consider ⭐ starring the repo!

</div>
