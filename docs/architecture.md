# Architecture

## Clean Architecture Overview

DevFlow AI follows Clean Architecture principles with clear separation of concerns across layers:

```
┌─────────────────────────────────────────────────────────────┐
│                        API Layer                             │
│              FastAPI Routes / Middleware                      │
├─────────────────────────────────────────────────────────────┤
│                     Application Layer                         │
│           Services / Use Cases / DTOs                        │
├─────────────────────────────────────────────────────────────┤
│                      Domain Layer                             │
│      Entities / Business Rules / Repository Interfaces       │
├─────────────────────────────────────────────────────────────┤
│                   Infrastructure Layer                        │
│    Database / Cache / AI Client / File Storage / Logging     │
└─────────────────────────────────────────────────────────────┘
```

## System Architecture

```
┌──────────┐     ┌──────────┐     ┌──────────┐
│  Next.js  │────▶│  FastAPI  │────▶│PostgreSQL│
│  Frontend │     │  Backend  │     │    DB    │
└──────────┘     └──────────┘     └──────────┘
       │               │                │
       │               │                │
       ▼               ▼                ▼
┌──────────┐     ┌──────────┐     ┌──────────┐
│   CDN    │     │  Redis   │     │  S3/Minio│
│  Assets  │     │ Cache/Sessions │ File Store│
└──────────┘     └──────────┘     └──────────┘
                        │
                        ▼
                  ┌──────────┐
                  │  Celery  │
                  │  Workers │
                  └──────────┘
                        │
                        ▼
                  ┌──────────┐
                  │ OpenAI / │
                  │  AI API  │
                  └──────────┘
```

## Data Flow

### Authentication Flow
```
Client ──▶ POST /auth/login ──▶ AuthService.login() ──▶ Verify password
    │                                                     │
    │                                                     ▼
    │                                             Check MFA status
    │                                                     │
    │                                                     ▼
    │                                             Create JWT tokens
    │                                                     │
    │                                                     ▼
    ◀───────────────────────────────────────── TokenResponse
```

### AI Chat Flow
```
Client ──▶ POST /ai/chat ──▶ AIService.chat() ──▶ Load conversation
    │                                                 │
    │                                                 ▼
    │                                         Build message context
    │                                                 │
    │                                                 ▼
    │                                         OpenAI API call
    │                                                 │
    │                                         Stream response
    │                                                 │
    ◀─────────────────────────────────────────── Stream chunks
```

## Component Interaction

### Layer Dependencies
- **API Layer** depends on Application Layer (services)
- **Application Layer** depends on Domain Layer (interfaces)
- **Infrastructure Layer** implements Domain interfaces
- No layer depends on outer layers (Dependency Inversion)

### Dependency Injection
```python
# API endpoint injects dependencies
@router.post("/users")
async def create_user(
    body: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    service = UserService(db)
    return await service.create_user(body, current_user.id)
```

## Scalability Design

### Horizontal Scaling
- Stateless API servers behind load balancer
- Redis session storage for distributed state
- Celery workers for async task processing
- Database read replicas for query scaling

### Caching Strategy
| Layer | Cache | TTL | Invalidation |
|-------|-------|-----|-------------|
| API Response | Redis | 5-60s | Write-through |
| Database Query | Redis | 60-300s | Key pattern delete |
| Session Data | Redis | Session TTL | Manual revoke |
| File Assets | CDN | 1 year | Cache busting |

### Rate Limiting
```
Auth endpoints:    10 requests/minute
AI endpoints:      30 requests/minute
General API:       100 requests/minute
Admin endpoints:   200 requests/minute
```

## Security Architecture

- JWT-based authentication (access + refresh tokens)
- Multi-factor authentication (TOTP)
- OAuth2 integration (Google, Microsoft)
- Role-based access control (RBAC)
- Password hashing with bcrypt (12 rounds)
- Email verification flow
- Account lockout after failed attempts
- Request rate limiting
- SQL injection prevention (parameterized queries)
- CORS configuration
- Security headers via middleware
