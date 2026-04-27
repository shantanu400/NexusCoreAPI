"""


Celery (task queue):
  "Please do this ONE task"
  → send email
  → process image
  One worker picks it up, does it, done.

Kafka (event stream):
  "This event HAPPENED"
  → user registered
  → order placed
  Multiple services may react to same event.
  Events are stored and replayable.
Kafka Event Producer
=====================

WHAT:
  Publishes events to Kafka topics.

EVENTS ARE FACTS:
  "User X registered at time T"
  "Order Y was placed for amount Z"
  "AI request completed with N tokens"

WHY EVENTS?
  1. Decoupling
     - Auth service doesn't need to know about email service
     - It just says "user registered"
     - Email service listens and sends welcome email
     - Analytics service listens and updates dashboard
     - Neither service knows about the other

  2. Replay
     - Events are stored
     - New service can read OLD events
     - Example: you add analytics later, replay past events

  3. Scalability
     - Multiple consumers process independently
     - No bottleneck

INDUSTRY EXAMPLE:
  User registers → Kafka event "user.registered"
  
  Consumer 1: Email service → sends welcome email
  Consumer 2: Analytics → updates signup dashboard
  Consumer 3: CRM → creates customer record
  Consumer 4: Notification → sends push notification
  
  All independently, all from ONE event.
"""

import json
import logging
from typing import Optional

from aiokafka import AIOKafkaProducer

from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class KafkaEventProducer:
    """Manages Kafka producer connection and event publishing."""

    _producer: Optional[AIOKafkaProducer] = None

    @classmethod
    async def connect(cls):
        """Start Kafka producer. Called when app starts."""
        try:
            cls._producer = AIOKafkaProducer(
                bootstrap_servers=settings.kafka_bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            )
            await cls._producer.start()
            logger.info("✅ Kafka producer connected")
        except Exception as e:
            logger.warning(f"⚠️ Kafka connection failed: {str(e)}")
            logger.warning("App will continue without Kafka")
            cls._producer = None

    @classmethod
    async def disconnect(cls):
        """Stop Kafka producer. Called when app shuts down."""
        if cls._producer:
            await cls._producer.stop()
            logger.info("Kafka producer disconnected")

    @classmethod
    async def publish(cls, topic: str, event: dict):
        """
        Publish event to Kafka topic.

        EXAMPLE:
          await KafkaEventProducer.publish(
              topic="user-events",
              event={
                  "type": "user.registered",
                  "user_id": 1,
                  "email": "alice@example.com",
                  "timestamp": "2024-01-15T10:30:00Z",
              }
          )

        GRACEFUL DEGRADATION:
          If Kafka is down, we LOG the error but don't crash.
          The main operation (user registration) still succeeds.
          We just lose the event notification temporarily.
        """
        if cls._producer is None:
            logger.warning(
                f"Kafka not connected. Event dropped: "
                f"topic={topic}, type={event.get('type')}"
            )
            return

        try:
            await cls._producer.send_and_wait(topic, event)
            logger.info(
                f"Kafka event published: "
                f"topic={topic}, type={event.get('type')}"
            )
        except Exception as e:
            # DON'T crash the app
            logger.error(
                f"Kafka publish failed: {str(e)}, "
                f"topic={topic}, type={event.get('type')}"
            )