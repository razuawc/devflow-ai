# API Documentation

## Authentication

DevFlow AI uses JWT bearer tokens for authentication.

### Token Flow
1. Client sends credentials to `/api/v1/auth/login`
2. Server returns `access_token` (short-lived, 30 min) and `refresh_token` (long-lived, 7 days)
3. Client includes `Authorization: Bearer <access_token>` in requests
4. When access token expires, use `/api/v1/auth/refresh` to get new tokens

### Token Response
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

## Endpoints

### Authentication (`/api/v1/auth`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | `/register` | Create new account | No |
| POST | `/login` | Sign in | No |
| POST | `/refresh` | Refresh tokens | No |
| POST | `/logout` | Sign out | Yes |
| POST | `/verify-email` | Verify email address | No |
| POST | `/forgot-password` | Request password reset | No |
| POST | `/reset-password` | Reset password with token | No |
| POST | `/mfa/setup` | Set up MFA | Yes |
| POST | `/mfa/verify` | Verify MFA code | Yes |
| POST | `/mfa/disable` | Disable MFA | Yes |
| GET | `/oauth/google` | Google OAuth URL | No |
| GET | `/oauth/microsoft` | Microsoft OAuth URL | No |

### Register
```json
// POST /api/v1/auth/register
// Request
{
  "email": "user@example.com",
  "password": "StrongPass123!@#",
  "full_name": "John Doe",
  "organization_name": "My Corp"  // optional
}
// Response 201
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Login
```json
// POST /api/v1/auth/login
// Request
{
  "email": "user@example.com",
  "password": "StrongPass123!@#",
  "mfa_code": "123456"  // optional, required when MFA enabled
}
// Response 200 - TokenResponse
// Response 423 - Account locked
{
  "detail": "Account locked until 2025-01-01T00:00:00+00:00"
}
// Response 428 - MFA required
{
  "detail": "MFA code required"
}
```

### Users (`/api/v1/users`)

| Method | Path | Description | Auth | Permissions |
|--------|------|-------------|------|-------------|
| GET | `/` | List users | Yes | `user:read` |
| GET | `/me` | Get current user | Yes | None |
| PATCH | `/me` | Update current user | Yes | None |
| GET | `/{user_id}` | Get user by ID | Yes | `user:read` |
| PATCH | `/{user_id}` | Update user | Yes | `user:update` |
| DELETE | `/{user_id}` | Soft-delete user | Yes | `user:delete` |

### List Users
```json
// GET /api/v1/users?page=1&page_size=20&search=john&role=customer&sort_by=created_at&sort_order=desc
// Response 200
{
  "items": [
    {
      "id": "uuid",
      "email": "user@example.com",
      "full_name": "John Doe",
      "role": "customer",
      "is_active": true,
      "created_at": "2025-01-01T00:00:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20,
  "total_pages": 1
}
```

## Error Codes

| Status | Code | Description |
|--------|------|-------------|
| 400 | Bad Request | Invalid input |
| 401 | Unauthorized | Missing or invalid credentials |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 409 | Conflict | Duplicate resource |
| 422 | Validation Error | Invalid request body |
| 423 | Locked | Account temporarily locked |
| 428 | Precondition Required | MFA code needed |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Unexpected error |

## Rate Limiting

```
Global:       100 requests/minute
Auth:          10 requests/minute
AI:            30 requests/minute
Admin:        200 requests/minute
```

Headers included in responses:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1704067200
```

## Pagination

All list endpoints support:
- `page`: Page number (1-based, default: 1)
- `page_size`: Items per page (1-100, default: 20)
- `sort_by`: Field to sort by
- `sort_order`: `asc` or `desc`

Response includes `total`, `page`, `page_size`, and `total_pages`.
