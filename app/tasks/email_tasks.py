"""
Email Background Tasks
=======================

These tasks run in Celery workers, NOT in the API process.

EXAMPLE USAGE IN API:
  from app.tasks.email_tasks import send_welcome_email
  
  # This returns IMMEDIATELY
  # Task is sent to Redis queue
  # Celery worker picks it up later
  send_welcome_email.delay("alice@example.com", "Alice")
"""

import logging
import smtplib
from email.mime.text import MIMEText

from app.tasks.celery_app import celery_app
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@celery_app.task(
    name="send_welcome_email",
    bind=True,             # gives access to self (task instance)
    max_retries=3,         # retry up to 3 times
    default_retry_delay=60, # wait 60 seconds between retries
)
def send_welcome_email(self, email: str, full_name: str):
    """
    Send welcome email to new user.

    WHY RETRY?
    Email servers can be temporarily down.
    Retrying after 60 seconds often succeeds.

    bind=True gives us self.retry() capability.
    """
    try:
        logger.info(f"Sending welcome email to {email}")

        # Build email
        subject = f"Welcome to {settings.app_name}!"
        body = f"""
        Hi {full_name},

        Welcome to {settings.app_name}!
        Your account has been created successfully.

        Best regards,
        {settings.app_name} Team
        """

        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = settings.smtp_user
        msg["To"] = email

        # Send email
        if settings.smtp_host and settings.smtp_user:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
                server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)

            logger.info(f"Welcome email sent to {email}")
        else:
            logger.warning("SMTP not configured, skipping email")

    except Exception as e:
        logger.error(f"Email failed for {email}: {str(e)}")
        # Retry the task
        raise self.retry(exc=e)


@celery_app.task(name="send_password_reset_email", bind=True, max_retries=3)
def send_password_reset_email(self, email: str, reset_token: str):
    """Send password reset email."""
    try:
        logger.info(f"Sending password reset email to {email}")
        # Implementation similar to welcome email
        # with reset link containing token
        pass
    except Exception as e:
        logger.error(f"Password reset email failed: {str(e)}")
        raise self.retry(exc=e)