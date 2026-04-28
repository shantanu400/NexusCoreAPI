#!/usr/bin/env python3
"""
Debug Script: See What's Actually Stored in Redis When Task is Queued
=======================================================================

Run this to see the internal task structure in Redis.
"""

import asyncio
import json
import redis
from app.core.config import get_settings
from app.tasks.email_tasks import send_welcome_email

settings = get_settings()

# Connect to Redis (Celery uses database 1)
redis_client = redis.from_url(settings.celery_broker_url)

def show_redis_queue_before():
    """Show what's in Redis queue BEFORE we add a task"""
    print("\n" + "="*60)
    print("REDIS QUEUE BEFORE .delay()")
    print("="*60)
    
    try:
        # Get all items in celery queue
        queue_key = "celery"
        queue_length = redis_client.llen(queue_key)
        print(f"✓ Queue length: {queue_length} tasks")
        
        if queue_length > 0:
            # Get first 3 tasks
            for i in range(min(3, queue_length)):
                task_json = redis_client.lindex(queue_key, i)
                if task_json:
                    task = json.loads(task_json)
                    print(f"\nTask {i+1}:")
                    print(json.dumps(task, indent=2))
    except Exception as e:
        print(f"✗ Error reading queue: {e}")

def queue_task():
    """Queue a task using .delay()"""
    print("\n" + "="*60)
    print("QUEUEING NEW TASK...")
    print("="*60)
    
    # This is what you do in your API route
    print("\n→ Calling: send_welcome_email.delay('test@example.com', 'Test User')")
    task_id = send_welcome_email.delay("test@example.com", "Test User")
    print(f"✓ Task queued! Task ID: {task_id}")
    return task_id

def show_redis_queue_after():
    """Show what's in Redis queue AFTER we added a task"""
    print("\n" + "="*60)
    print("REDIS QUEUE AFTER .delay()")
    print("="*60)
    
    try:
        queue_key = "celery"
        queue_length = redis_client.llen(queue_key)
        print(f"✓ Queue length: {queue_length} tasks")
        
        if queue_length > 0:
            # Get last task (the one we just added)
            last_task_json = redis_client.lindex(queue_key, -1)
            if last_task_json:
                task = json.loads(last_task_json)
                print(f"\n← Latest Task (this is what we just added):")
                print(json.dumps(task, indent=2))
                
                print("\n📌 EXPLANATION:")
                print(f"   - 'task': Function name in Celery registry")
                print(f"   - 'args': Positional arguments (empty)")
                print(f"   - 'kwargs': Named arguments (email, full_name)")
                print(f"   - 'id': Unique task ID (track this task)")
                print(f"   - 'retries': How many times to retry if it fails")
    except Exception as e:
        print(f"✗ Error reading queue: {e}")

def main():
    print("\n╔════════════════════════════════════════════════════════════╗")
    print("║  Celery Task in Redis - Behind the Scenes Debug Script     ║")
    print("╚════════════════════════════════════════════════════════════╝")
    
    print(f"\n📍 Redis Broker URL: {settings.celery_broker_url}")
    print(f"   (Database: 1, used by Celery for task queue)")
    
    # Show initial state
    show_redis_queue_before()
    
    # Queue a task
    queue_task()
    
    # Show new state
    show_redis_queue_after()
    
    print("\n" + "="*60)
    print("HOW IT WORKS:")
    print("="*60)
    print("""
1. You call: send_welcome_email.delay("test@example.com", "Test User")

2. Celery Client internally:
   - Takes the function name: "send_welcome_email"
   - Takes the arguments: {"email": "test@example.com", "full_name": "Test User"}
   - Creates a unique task ID
   - Converts to JSON
   
3. Celery connects to Redis using: redis://redis:6379/1
   
4. Celery pushes the JSON message to Redis queue: "celery"

5. Your API returns IMMEDIATELY to the user
   (Celery worker picks up the task later from Redis)

6. Celery Worker:
   - Polls Redis queue continuously
   - Finds the task
   - Deserializes the JSON
   - Executes: send_welcome_email(email="...", full_name="...")
   - Stores result back in Redis (database 2)
    """)
    
    print("\n" + "="*60)
    print("NEXT STEP:")
    print("="*60)
    print("""
To actually process the queued task, run in a separate terminal:

    cd /Users/shantanu/shan/Projects/pyproject
    source venv/bin/activate
    celery -A app.tasks.celery_app worker --loglevel=info

You'll see the worker pick up and execute the task!
    """)

if __name__ == "__main__":
    main()
