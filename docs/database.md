# Database Schema

## Technology
- PostgreSQL 16 with asyncpg driver
- SQLAlchemy 2.0 ORM (async)
- Alembic for migrations
- Redis 7 for caching and task queues

## Entity Relationships

```
Organization 1───* User
Organization 1───1 Subscription
Organization 1───* ApiKey
Organization 1───* AuditLog
Organization 1───* UsageRecord
Organization 1───* FeatureFlag
Organization 1───* Document
Organization 1───* PromptTemplate
Organization 1───* AIWorkflow
User 1───* Session
User 1───* OAuthAccount
User 1───* ApiKey
User 1───* AIConversation
User 1───* Document
AIConversation 1───* AIMessage
```

## Table Descriptions

### organizations
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| name | VARCHAR(255) | Organization name |
| slug | VARCHAR(255) | Unique URL-friendly identifier |
| domain | VARCHAR(255) | Custom domain |
| logo_url | VARCHAR(1024) | Logo URL |
| subscription_tier | VARCHAR(50) | free/starter/professional/enterprise |
| subscription_status | VARCHAR(50) | active/past_due/canceled |
| stripe_customer_id | VARCHAR(255) | Stripe customer reference |
| stripe_subscription_id | VARCHAR(255) | Stripe subscription reference |
| settings | JSONB | Organization settings |
| max_users | INTEGER | Maximum allowed users |
| metadata | JSONB | Arbitrary metadata |
| created_at | TIMESTAMPTZ | Creation timestamp |
| updated_at | TIMESTAMPTZ | Last update timestamp |

### users
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| email | VARCHAR(255) | Unique email (indexed) |
| email_verified | BOOLEAN | Email verification status |
| hashed_password | VARCHAR(255) | bcrypt-hashed password |
| full_name | VARCHAR(255) | Display name |
| avatar_url | VARCHAR(1024) | Profile picture URL |
| role | VARCHAR(50) | super_admin/org_admin/manager/employee/customer |
| organization_id | UUID (FK) | Belongs to organization |
| is_active | BOOLEAN | Account active status |
| is_super_admin | BOOLEAN | Global admin flag |
| mfa_enabled | BOOLEAN | MFA status |
| mfa_secret | VARCHAR(255) | TOTP secret |
| mfa_backup_codes | JSONB | Recovery codes |
| last_login_at | TIMESTAMPTZ | Last login timestamp |
| last_login_ip | VARCHAR(45) | Last login IP |
| login_attempts | INTEGER | Failed login count |
| locked_until | TIMESTAMPTZ | Lockout expiry |
| preferences | JSONB | User preferences |
| metadata | JSONB | Arbitrary metadata |

### sessions
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| user_id | UUID (FK) | Associated user |
| refresh_token | VARCHAR(512) | Refresh token (indexed, unique) |
| ip_address | VARCHAR(45) | Client IP |
| user_agent | VARCHAR(512) | Browser/device info |
| device_info | VARCHAR(255) | Device fingerprint |
| expires_at | TIMESTAMPTZ | Session expiry |
| is_revoked | BOOLEAN | Revocation flag |
| revoked_at | TIMESTAMPTZ | When revoked |

### audit_logs
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| organization_id | UUID (FK) | Organization scope |
| user_id | UUID (FK) | Acting user |
| action | VARCHAR(100) | Action identifier (indexed) |
| resource_type | VARCHAR(100) | Affected resource type |
| resource_id | VARCHAR(255) | Affected resource ID |
| details | JSONB | Action payload |
| ip_address | VARCHAR(45) | Client IP |
| user_agent | VARCHAR(512) | Client user agent |
| severity | VARCHAR(20) | info/warning/error/critical |

### Additional Tables
- `api_keys` - API key management with hashed keys and permissions
- `oauth_accounts` - OAuth provider accounts (Google, Microsoft)
- `ai_conversations` - AI chat conversations with metadata
- `ai_messages` - Individual messages within conversations
- `documents` - Uploaded documents with embeddings
- `prompt_templates` - Configurable AI prompt templates
- `ai_workflows` - Automated AI workflows
- `subscriptions` - Stripe subscription tracking
- `feature_flags` - Per-organization feature toggles
- `usage_records` - Usage metering for billing

## Index Strategies

| Table | Index | Type | Purpose |
|-------|-------|------|---------|
| users | email | B-tree | Unique lookup |
| users | organization_id | B-tree | Org scoped queries |
| sessions | refresh_token | B-tree | Token lookup |
| sessions | user_id | B-tree | User sessions |
| audit_logs | organization_id | B-tree | Org audit trail |
| audit_logs | user_id | B-tree | User audit trail |
| audit_logs | action | B-tree | Action filtering |
| audit_logs | (org_id, created_at) | Composite | Time-range queries |
| usage_records | (org_id, metric, recorded_at) | Composite | Usage aggregation |
| organizations | slug | B-tree | Unique URL lookup |

## Migration Workflow

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Review generated migration
# Edit if needed, then apply
alembic upgrade head

# Rollback
alembic downgrade -1

# View history
alembic history

# Apply to specific version
alembic upgrade <revision>
```

## Backup and Restore

```bash
# Backup
pg_dump -h localhost -U postgres devflow > backup_$(date +%Y%m%d).sql

# Restore
psql -h localhost -U postgres devflow < backup_20250101.sql

# Automated backup with pg_cron
SELECT cron.schedule('nightly-backup', '0 2 * * *',
  $$pg_dump -U postgres devflow -f /backups/devflow_$(date +%Y%m%d).sql$$
);
```
