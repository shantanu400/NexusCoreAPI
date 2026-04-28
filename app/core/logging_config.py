"""
Logging Configuration
=====================

WHY LOGGING MATTERS:
- In production, you cannot attach debugger
- print() has no timestamp, no level, no structure
- Logs help you debug issues AFTER they happen
- Monitoring tools read logs automatically

LOG LEVELS (from least to most severe):
- DEBUG   → detailed developer info (not in production)
- INFO    → normal events (user login, order created)
- WARNING → unexpected but not breaking
- ERROR   → something failed
- CRITICAL → system is broken

INDUSTRY PRACTICE:
- Use structured JSON logs in production
- Include: timestamp, level, message, request_id, user_id
- Never log passwords, tokens, credit cards
- Send logs to ELK Stack, Datadog, CloudWatch, etc.

ANALOGY:
Logging = CCTV + event diary for your system.
When something goes wrong, you rewind and check.
"""

import logging
import sys
from app.core.config import get_settings


def setup_logging():
    """
    Configure application logging.

    Development: human-readable format
    Production: could be JSON format for log aggregation
    """
    settings = get_settings()

    # Determine log level based on environment
    # If settings.debug is True, logs will include everything from DEBUG and above (DEBUG, INFO, WARNING, ERROR, CRITICAL).
    log_level = logging.DEBUG if settings.debug else logging.INFO

    

    # Log format
    # %(asctime)s     → timestamp
    # %(levelname)s   → INFO, ERROR, etc.
    # %(name)s        → which module/file
    # %(message)s     → actual log message
    log_format = (
        "%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s"
    )

    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format=log_format,
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            # Console output
            logging.StreamHandler(sys.stdout),
        ],
    )

    # Reduce noise from third-party libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.debug else logging.WARNING
    )
    logging.getLogger("aiokafka").setLevel(logging.WARNING)

    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured | level={logging.getLevelName(log_level)}")
    logger.info(f"Environment: {settings.app_env}")



# WHAT WE DID:

# Central logging configuration
# Debug-friendly in development
# Quiets noisy libraries
# Every module can now do: logger = logging.getLogger(__name__)
