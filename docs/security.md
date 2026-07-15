# Security

## Authentication Flow

### Password-Based Auth
```
User → Login form → POST /api/v1/auth/login
    ↓
Validate credentials → bcrypt verify
    ↓
Check lockout status
    ↓
Check MFA (if enabled) → TOTP verify
    ↓
Generate JWT pair (access + refresh)
    ↓
Return tokens to client
    ↓
Client stores in httpOnly cookie or memory
```

### JWT Token Structure
```json
{
  "sub": "user-uuid",
  "jti": "unique-token-id",
  "iss": "devflow-ai",
  "aud": "devflow-ai-users",
  "iat": 1704067200,
  "exp": 1704069000,
  "type": "access",
  "email": "user@example.com",
  "role": "org_admin",
  "org_id": "org-uuid"
}
```

### Token Security
- Access tokens expire in 30 minutes
- Refresh tokens expire in 7 days
- Refresh token rotation (old token revoked on refresh)
- JWT signed with HS256 using strong SECRET_KEY
- Token validation includes issuer, audience, and signature

## Authorization (RBAC)

### Roles
| Role | Description |
|------|-------------|
| super_admin | Full system access |
| org_admin | Organization management |
| manager | Team and resource management |
| employee | Standard access |
| customer | Limited access |

### Permission Model
```python
PERMISSIONS = {
    "super_admin": ["*"],
    "org_admin": ["user:create", "user:read", "user:update", ...],
    "manager": ["user:read", "ai:chat", ...],
    "employee": ["ai:chat", "ai:summarize", ...],
    "customer": ["ai:chat"],
}
```

### Permission Enforcement
```python
# At endpoint level
@router.get("/users")
async def list_users(
    current_user = Depends(RoleChecker(Permissions.USER_READ)),
):
    ...

# At service level
def check_permission(user_role: str, required: str) -> bool:
    return required in ROLE_PERMISSIONS.get(SystemRoles(user_role), [])
```

## Data Encryption

### In Transit
- TLS 1.3 for all HTTP traffic
- PostgreSQL SSL connections
- Redis TLS when configured
- OpenAI API calls over HTTPS

### At Rest
- Database encryption at rest (PostgreSQL TDE)
- Password hashing with bcrypt (12 rounds)
- JWT signing with HS256
- API keys hashed with SHA-256 before storage
- File encryption with AES-256-GCM
- Secrets stored in environment variables or vault

### Sensitive Data
| Data | Protection |
|------|-----------|
| Passwords | bcrypt hash |
| MFA secrets | AES-256 encrypted |
| API keys | SHA-256 hash + prefix |
| JWT tokens | HS256 signature |
| Uploaded files | AES-256-GCM |
| PII | Encrypted at rest |
| Payment info | Stripe (never stored) |

## API Security

### Rate Limiting
```python
# Per endpoint configuration
RATE_LIMIT_AUTH = "10/minute"    # Login/register
RATE_LIMIT_AI = "30/minute"      # AI endpoints
RATE_LIMIT_DEFAULT = "100/minute" # General endpoints
```

### Security Headers
```python
Headers applied:
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  X-XSS-Protection: 1; mode=block
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  Content-Security-Policy: default-src 'self'
```

### Input Validation
- Pydantic models for request validation
- SQLAlchemy parameterized queries (no SQL injection)
- File upload type and size validation
- URL/redirect validation
- HTML content sanitization

### CORS
```python
CORS_ORIGINS = [
    "https://app.devflow.ai",
    "https://admin.devflow.ai",
]
CORS_CREDENTIALS = True  # Only with specific origins
```

## Infrastructure Security

### Network
- All services in private VPC
- Database accessible only from API servers
- Redis requires authentication
- Load balancer terminates TLS
- WAF for DDoS protection

### Secrets Management
- Never commit secrets to git
- Use environment variables or vault
- Rotate secrets regularly
- Audit secret access
- Use `.env` files locally, vault in production

### Monitoring & Alerting
- Failed login attempts → alert after 5
- Suspicious IP ranges → block
- API abuse patterns → rate limit
- Error rate spikes → page on-call
- Database connection pool exhaustion → alert

## Compliance

### Supported Frameworks
- SOC 2 (in progress)
- GDPR (data processing)
- ISO 27001 (planned)

### Audit Logging
All security-relevant events are logged:
```json
{
  "action": "login.failed",
  "user_id": "uuid",
  "ip_address": "203.0.113.1",
  "details": {"attempts": 3},
  "severity": "warning",
  "timestamp": "2025-01-01T00:00:00Z"
}
```

### Logged Events
- All authentication attempts (success/failure)
- Token refresh operations
- Password changes and resets
- MFA enable/disable
- User CRUD operations
- Role/permission changes
- API key creation and revocation
- Data export requests
- Admin panel access
