import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings
from app.tasks.celery_app import celery_app


logger = logging.getLogger("hotelx.email")


def send_email_sync(recipient_email: str, subject: str, body: str) -> bool:
    """Send an email via SMTP when configured; log cleanly in development."""
    if not settings.SMTP_HOST:
        logger.info("[DEV EMAIL] To=%s | Subject=%s | Body=%s", recipient_email, subject, body)
        return True

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = recipient_email
    msg.set_content(body)

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
        smtp.starttls()
        if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
            smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        smtp.send_message(msg)
    return True


@celery_app.task(name="hotelx.send_email")
def send_email_task(recipient_email: str, subject: str, body: str) -> bool:
    return send_email_sync(recipient_email, subject, body)


def queue_or_send_email(recipient_email: str, subject: str, body: str) -> None:
    """Queue via Celery when enabled, otherwise dispatch safely inline."""
    if settings.USE_CELERY:
        send_email_task.delay(recipient_email, subject, body)
    else:
        send_email_sync(recipient_email, subject, body)
