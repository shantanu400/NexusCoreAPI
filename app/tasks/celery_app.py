# Service: NexusCoreAPI - Background Task Queue (Celery) Setup
# WHY CELERY?

# Imagine user registers → we need to:

# Create user in DB ← must be instant
# Send welcome email ← takes 2-5 seconds
# Generate profile image ← takes 3 seconds
# If we do all in one request → user waits 8+ seconds.

# BETTER: Do step 1, return immediately, do steps 2-3 in background.

# ANALOGY:
# Restaurant:

# Cashier takes your order → returns immediately
# Kitchen cooks in background
# You don't stand at counter waiting for food to cook

"""
Celery Configuration
=====================

WHAT IS CELERY?
  A distributed task queue.
  
  Your API says: "Please do this task later"
  Celery worker picks it up and does it.

COMPONENTS:
  1. Your FastAPI app (producer) → creates tasks
  2. Redis (broker) → holds task queue
  3. Celery worker (consumer) → executes tasks

FLOW:
  API: send_email.delay("alice@example.com")
       ↓
  Redis: [task stored in queue]
       ↓
  Celery Worker: picks up task, sends email
       ↓
  Redis: [result stored]

WHY NOT JUST USE async?
  async handles I/O waiting efficiently
  but still runs in the same process.
  
  Celery runs tasks in SEPARATE processes.
  
  Benefits:
  - API stays fast (doesn't wait for task)
  - Tasks can be retried if they fail
  - Tasks can be scheduled (like cron)
  - Multiple workers can process in parallel
  - Task failure doesn't crash the API
"""

from celery import Celery
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "pyproject",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

# Configuration
celery_app.conf.update(
    # Serialize tasks as JSON (readable, safe)
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    
    # Timezone
    timezone="UTC",
    enable_utc=True,
    
    # Retry failed tasks
    task_acks_late=True,  # acknowledge AFTER task completes
    
    # Don't lose tasks if worker crashes
    worker_prefetch_multiplier=1,
    
    # Task time limit (prevent infinite tasks)
    task_soft_time_limit=300,   # 5 min warning
    task_time_limit=600,        # 10 min hard kill
)