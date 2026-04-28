# NexusCoreAPI - Service Architecture & Service Mapping

**Project Name:** NexusCoreAPI  
**Description:** Enterprise AI Backend with LLM Integration  
**Version:** 1.0.0  
**Date:** April 28, 2026

---

## 🏗️ Service Overview

NexusCoreAPI is composed of multiple integrated services working together to provide an enterprise-grade backend. Each service is marked with comments throughout the codebase for easy identification.

---

## 📋 Services Map

### 1. **Core FastAPI Application**
- **File:** `app/main.py`
- **Role:** Main application entry point, service orchestration
- **Handles:** HTTP routing, middleware, exception handling, lifespan management
- **Status:** Comments added - "Service: NexusCoreAPI - Enterprise AI Backend"

### 2. **Authentication Service**
- **File:** `app/services/auth_service.py`
- **Role:** User authentication, JWT token management, authorization
- **Provides:** User registration, login, token refresh, role-based access
- **Status:** Comments added - "Service: NexusCoreAPI - Authentication & Authorization Module"

### 3. **AI/LLM Service**
- **File:** `app/services/ai_service.py`
- **Role:** AI request processing, dynamic provider selection (OpenAI, Gemini)
- **Provides:** LLM inference, model availability, request tracking
- **Features:** Database-driven model configuration, dynamic provider routing
- **Status:** Comments added - "Service: NexusCoreAPI - Handles LLM Integration and AI Requests"

### 4. **User Management Service**
- **File:** `app/services/user_service.py`
- **Role:** User profile management, user listing, admin operations
- **Provides:** CRUD operations for users, admin access control
- **Status:** Comments added - "Service: NexusCoreAPI - User Management Module"

### 5. **Cache Service**
- **File:** `app/services/cache_service.py`
- **Role:** Redis caching, performance optimization, cache invalidation
- **Provides:** Get/set cache, TTL management, cache warming
- **Status:** Comments added - "Service: NexusCoreAPI - Redis Caching & Performance Module"

### 6. **PostgreSQL Database Service**
- **File:** `app/db/session.py`
- **Role:** Database connection management, session pooling
- **Database Name:** `nexuscore_api` (previously `myapp`)
- **Configuration:** Connection pooling, async SQLAlchemy
- **Status:** Comments added - "Module: NexusCoreAPI - PostgreSQL Database Connection & Session Management"

### 7. **Redis Service**
- **File:** `app/db/redis.py`
- **Role:** Redis connection management, pub/sub, caching
- **Used By:** Celery (broker), Cache Service, Rate Limiter
- **URL:** `redis://redis:6379/0` (local dev)
- **Status:** Infrastructure service for NexusCoreAPI

### 8. **Background Task Queue (Celery)**
- **File:** `app/tasks/celery_app.py`
- **Role:** Asynchronous task processing
- **Broker:** Redis (URL: `redis://redis:6379/1`)
- **Result Backend:** Redis (URL: `redis://redis:6379/2`)
- **Status:** Comments added - "Service: NexusCoreAPI - Background Task Queue (Celery) Setup"

### 9. **Email Task Service**
- **File:** `app/tasks/email_tasks.py`
- **Role:** Async email sending (welcome, notifications)
- **Triggered:** By Celery when users register or events occur

### 10. **Event Streaming Service (Kafka)**
- **File:** `app/kafka_app/producer.py`
- **Role:** Event publishing for analytics and monitoring
- **Topics:** 
  - `user-events` - User registration, login, profile updates
  - `ai-events` - AI request submissions, completions
- **Configuration:** Bootstrap servers `kafka:9092`
- **Status:** Infrastructure service for NexusCoreAPI

### 11. **Rate Limiting Middleware**
- **File:** `app/middleware/rate_limiter.py`
- **Role:** API rate limiting, DDoS protection
- **Status:** Comments added - "Module: NexusCoreAPI - Rate Limiting & Security Protection"

### 12. **Request Logger Middleware**
- **File:** `app/middleware/request_logger.py`
- **Role:** Request/response logging, debugging
- **Status:** Middleware for NexusCoreAPI

### 13. **Logging Service**
- **File:** `app/core/logging_config.py`
- **Role:** Centralized logging configuration, log levels
- **Features:** Environment-aware, noise reduction for third-party libs
- **Status:** Central service for NexusCoreAPI

---

## 🔄 API Routes (Service Endpoints)

### Authentication Endpoints
- **File:** `app/api/routes/auth.py`
- **Endpoints:**
  - `POST /auth/register` → Uses Auth Service
  - `POST /auth/login` → Uses Auth Service
  - `POST /auth/refresh` → Uses Auth Service
- **Status:** Comments added - "Endpoint: NexusCoreAPI - User Authentication & Authorization"

### User Management Endpoints
- **File:** `app/api/routes/users.py`
- **Endpoints:**
  - `GET /users/me` → Uses User Service + Cache Service
  - `GET /users` → Uses User Service
  - `GET /users/{user_id}` → Uses User Service
  - `PATCH /users/{user_id}` → Uses User Service
  - `DELETE /users/{user_id}` → Uses User Service
- **Status:** Comments added - "Endpoint: NexusCoreAPI - User Management & Profile API"

### AI/LLM Endpoints
- **File:** `app/api/routes/ai.py`
- **Endpoints:**
  - `POST /api/v1/ai/chat` → Uses AI Service (dynamic provider)
  - `GET /api/v1/ai/models` → Uses LLM Repository (database-driven)
- **Status:** Comments added - "Endpoint: NexusCoreAPI - AI/LLM Chat and Model Management"

---

## 🗄️ Database Schema

**Database Name:** `nexuscore_api` (previously `myapp`)

### Key Tables
- `users` - User accounts, authentication
- `ai_requests` - AI chat history, requests
- `llm_models` - Available LLM models (dynamic configuration)

---

## 🌐 Docker Services (docker-compose.yml)

All services marked with NexusCoreAPI service identification:

1. **Nginx** (Reverse Proxy)
   - Entry point for NexusCoreAPI traffic
   - Port: 80

2. **FastAPI App (NexusCoreAPI)**
   - Main application
   - Runs on port 8000 (behind Nginx)

3. **Celery Worker**
   - Background task processing
   - Runs async jobs (email, image processing)

4. **PostgreSQL Database**
   - Database: `nexuscore_api`
   - Port: 5432
   - Service identification added to comments

5. **Redis**
   - Caching + Message Broker
   - Port: 6379
   - Service identification added to comments

6. **Kafka + Zookeeper**
   - Event streaming
   - Port: 9092
   - Service identification added to comments

---

## 🔐 Configuration Management

**File:** `app/core/config.py`

### Where Service Names Appear
- `app_name: str = "NexusCoreAPI"` - Application name
- Database URLs reference `nexuscore_api` database
- Comments indicate which service uses which configuration
- Service annotations added throughout

### Environment Configuration
- `.env` - Local development (ignored by Git)
- `.env.example` - Template (in Git, no secrets)
- Production - Via secret manager (AWS Secrets, Vault)

---

## 📊 Data Flow Architecture

```
Client Request
    ↓
[Nginx Load Balancer]
    ↓
[FastAPI App / NexusCoreAPI]
    ↓
[Middleware: Rate Limit, Request Logger]
    ↓
[Routes: Auth, Users, AI]
    ↓
[Services: Auth, User, AI, Cache]
    ↓
[Repositories: User, LLM Model]
    ↓
[Database: PostgreSQL / Redis / Kafka]
    ↓
[Response back through middleware]
    ↓
[Nginx]
    ↓
Client Response

Async Tasks (Celery):
[Background Jobs] → [Redis Broker] → [Celery Worker] → [Email Service, etc.]

Events (Kafka):
[Application Events] → [Kafka Topics] → [Analytics, Monitoring]
```

---

## 🎯 Where NexusCoreAPI Service Comments Are Added

| File | Comment Type | Status |
|---|---|---|
| `app/main.py` | Service name in FastAPI init | ✅ Added |
| `app/core/config.py` | Service identifier in settings | ✅ Added |
| `app/services/ai_service.py` | Service: NexusCoreAPI - LLM | ✅ Added |
| `app/services/auth_service.py` | Service: NexusCoreAPI - Auth | ✅ Added |
| `app/services/user_service.py` | Service: NexusCoreAPI - Users | ✅ Added |
| `app/services/cache_service.py` | Service: NexusCoreAPI - Cache | ✅ Added |
| `app/db/session.py` | Module: NexusCoreAPI - DB | ✅ Added |
| `app/tasks/celery_app.py` | Service: NexusCoreAPI - Celery | ✅ Added |
| `app/middleware/rate_limiter.py` | Module: NexusCoreAPI - Security | ✅ Added |
| `app/api/routes/auth.py` | Endpoint: NexusCoreAPI - Auth | ✅ Added |
| `app/api/routes/users.py` | Endpoint: NexusCoreAPI - Users | ✅ Added |
| `app/api/routes/ai.py` | Endpoint: NexusCoreAPI - AI | ✅ Added |
| `docker-compose.yml` | Service headers for all containers | ✅ Added |
| `.env` | APP_NAME=NexusCoreAPI | ✅ Updated |
| `.env.example` | APP_NAME=NexusCoreAPI | ✅ Updated |
| `SECURITY.md` | References NexusCoreAPI | ✅ Updated |
| `alembic/env.py` | Database: NexusCoreAPI DB | ✅ Updated |

---

## 🚀 Running NexusCoreAPI

### Local Development
```bash
# Start all services
docker-compose up -d

# Run migrations
docker-compose run --rm app alembic upgrade head

# Seed LLM models
python scripts/seed_llm_models.py

# Access API
http://localhost/docs  # Swagger UI
```

### Production Deployment
- Use secret managers for credentials
- Replace database name: `nexuscore_api_prod`
- Use managed services: AWS RDS, ElastiCache, MSK

---

## 📝 Service Dependencies

```
NexusCoreAPI (FastAPI)
├── PostgreSQL (Users, AI Requests, Models)
├── Redis (Cache, Rate Limit, Celery Broker)
├── Kafka (Event Streaming)
├── Celery (Background Tasks)
└── External APIs (OpenAI, Google Gemini)
```

---

## ✅ Completed Renaming

- ✅ Project renamed to **NexusCoreAPI** everywhere
- ✅ Database renamed from `myapp` to `nexuscore_api`
- ✅ Service comments added to all major modules
- ✅ Configuration updated with service identifiers
- ✅ Docker Compose services marked with NexusCoreAPI references
- ✅ API routes documented as NexusCoreAPI endpoints
- ✅ Security documentation references NexusCoreAPI

---

## 📖 Quick Reference

**To find where a service is used:**
```bash
# Search for NexusCoreAPI mentions
grep -r "Service: NexusCoreAPI" app/

# Search for database references
grep -r "nexuscore_api" . --include="*.py" --include="*.yml"

# Search for endpoint references
grep -r "Endpoint: NexusCoreAPI" app/api/
```

---

## 🎓 Architecture Philosophy

NexusCoreAPI follows **clean architecture principles:**
- Separation of concerns (routes, services, repositories)
- Dependency injection for testability
- Service layer between routes and data access
- Clear, documented service boundaries
- Enterprise-ready configuration management
