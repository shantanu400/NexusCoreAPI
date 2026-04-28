# Security Guidelines

## Overview

This document explains how secrets and configuration are managed in this project to comply with enterprise security standards.

---

## Key Principles

### 1. **Never Commit Secrets to Git**

```bash
# ❌ WRONG: Hardcoded in code
DATABASE_URL = "postgresql://admin:password123@prod.example.com/nexuscore_api"

# ✅ CORRECT: Read from environment
DATABASE_URL = "postgresql://admin:${DB_PASSWORD}@prod.example.com/nexuscore_api"
```

### 2. **Git Strategy**

| File | Committed? | Content | Purpose |
|---|---|---|---|
| `.env` | ❌ NO | Real secrets | Local development only |
| `.env.example` | ✅ YES | Placeholder values | Show structure to developers |
| `config.py` | ✅ YES | Default values, env var names | App configuration schema |
| `.gitignore` | ✅ YES | Rules excluding `.env` | Prevent accidental commits |

### 3. **Configuration Hierarchy** (in order of precedence)

```
1. Environment Variables (highest priority)
   └─ Injected by: Secret Manager, Docker, CI/CD
   └─ Used for: Production, staging, CI/CD pipelines

2. .env File
   └─ Used for: Local development only
   └─ NOT in Git

3. Hardcoded Defaults in config.py (lowest priority)
   └─ Used for: Local development
   └─ Only if env var not set
```

**Example Flow:**
```python
# In config.py
# Service: NexusCoreAPI - AI Backend with LLM Integration
database_url: str = "postgresql+asyncpg://postgres:postgres@db:5432/nexuscore_api"

# In .env (local dev)
DATABASE_URL=postgresql+asyncpg://dev_user:dev_pass@localhost:5432/dev_nexuscore_api

# In Production (AWS Secret Manager)
DATABASE_URL=postgresql+asyncpg://prod_user:prod_secure_password@prod-rds-host:5432/nexuscore_api_prod

# Pydantic BaseSettings reads in order:
# 1. Check DATABASE_URL environment variable (prod secret manager)
# 2. If not found, check .env file (local dev)
# 3. If not found, use default from config.py (local fallback)
```

---

## What Goes Where

### ✅ SAFE to commit to Git

- Service hostnames: `kafka:9092`, `db:5432`
- Topic names: `user-events`, `ai-events`
- Non-sensitive configs: `DEBUG=true`, `APP_ENV=development`
- Default development values that are safe for anyone to use locally
- `.env.example` (placeholders only)

### ❌ NEVER commit to Git

- API keys: `sk-...`, `AIza...`
- Database passwords
- JWT secret keys
- SMTP credentials
- OAuth tokens
- SSH keys
- `.env` file (contains real secrets)

---

## Local Development Setup

### 1. Copy the example file

```bash
cp .env.example .env
```

### 2. Fill in your local values

```bash
# For local development with Docker Compose
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/myapp
OPENAI_API_KEY=sk-your-local-test-key  # or leave empty if not testing locally
GEMINI_API_KEY=your-local-gemini-key   # or leave empty
```

### 3. Add `.env` to `.gitignore` (already done)

```bash
# Ensure .env is NOT tracked
git check-ignore .env  # Should return: .env
```

---

## Production Deployment

### DO NOT use environment variables in production. Use Secret Managers.

#### AWS Example

```bash
# Store in AWS Secrets Manager
aws secretsmanager create-secret \
  --name nexuscore-api/prod/db-url \
  --secret-string "postgresql+asyncpg://prod_user:secure_password@prod-rds:5432/nexuscore_api_prod"

# In deployment (ECS, Lambda, EC2), the secret is injected as env var
# Your code reads: os.getenv("DATABASE_URL")
```

#### Google Cloud Example

```bash
# Store in Google Secret Manager
gcloud secrets create nexuscore-api-db-url --data-file=-
echo "postgresql+asyncpg://prod_user:secure_password@cloudsql:5432/nexuscore_api_prod" | \
  gcloud secrets versions add nexuscore-api-db-url --data-file=-

# In Cloud Run deployment, inject as env var
```

#### HashiCorp Vault Example

```bash
# Store in Vault
vault kv put secret/nexuscore-api/prod/db-url \
  value="postgresql+asyncpg://prod_user:secure_password@prod-rds:5432/nexuscore_api_prod"

# Your app reads via Vault client or injects on container startup
```

---

## CI/CD Pipeline Setup

### GitHub Actions Example

```yaml
# .github/workflows/deploy.yml
name: Deploy NexusCoreAPI to Production

on: [push]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Deploy NexusCoreAPI with secrets
        env:
          DATABASE_URL: ${{ secrets.PROD_DATABASE_URL }}
          OPENAI_API_KEY: ${{ secrets.PROD_OPENAI_API_KEY }}
          SECRET_KEY: ${{ secrets.PROD_SECRET_KEY }}
        run: |
          docker build -t nexuscore-api:latest .
          docker run -e DATABASE_URL -e OPENAI_API_KEY -e SECRET_KEY nexuscore-api:latest
```

Secrets stored in: GitHub → Settings → Secrets → Actions

---

## Audit Trail

### What's visible in Git?

```bash
git log --all --source --full-history -- .env
# Returns: (nothing) - .env is never in history
```

### What's visible on GitHub?

```bash
# ✅ Safe
config.py - Default development values
.env.example - Placeholder structure
docker-compose.yml - Service definitions

# ❌ Never Visible
.env - Excluded by .gitignore
Production credentials - Stored in secret manager, not in code
```

---

## Common Mistakes to Avoid

| Mistake | Risk | Solution |
|---|---|---|
| Committing `.env` to Git | Secrets exposed to anyone with repo access | Add to `.gitignore`, use pre-commit hooks |
| Hardcoding API keys in config.py | Secrets in source code forever | Use environment variables only |
| Using same credentials for dev and prod | Prod secrets accessible to developers | Separate credentials, use secret managers |
| Checking in `docker-compose.override.yml` | Personal overrides leak | Add to `.gitignore` |
| Not rotating secrets after exposure | Attacker can still access systems | Use secret manager to rotate immediately |

---

## How to Respond to a Security Incident

If you accidentally commit a secret to Git:

1. **Immediately revoke the secret**
   ```bash
   # If it's an API key, delete it from the provider (OpenAI, AWS, etc.)
   # If it's a password, change it everywhere
   ```

2. **Remove it from Git history**
   ```bash
   # Use git-filter-repo (better than BFG)
   git filter-repo --invert-paths --path .env
   ```

3. **Force push to all branches** (⚠️ destructive)
   ```bash
   git push origin --force-with-lease
   ```

4. **Notify your team immediately**

---

## Reference: What Your App Uses

```python
# config.py reads these in order:

# 1. Environment Variables (highest priority)
os.getenv("DATABASE_URL")  # NexusCoreAPI DB
os.getenv("OPENAI_API_KEY")  # AI Service
os.getenv("REDIS_URL")  # Cache & Broker

# 2. .env file (medium priority)
# Loaded by Pydantic BaseSettings

# 3. Hardcoded defaults in config.py (lowest priority)
database_url: str = "postgresql+asyncpg://postgres:postgres@db:5432/nexuscore_api"
```

---

## Questions?

- For secrets management: Ask your DevOps/Infrastructure team
- For local dev setup: Refer to `README.md`
- For production deployment: Consult deployment documentation
