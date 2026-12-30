import smtplib
from email.message import EmailMessage

from starlette.concurrency import run_in_threadpool

from src.config import settings


class EmailDeliveryError(Exception):
    pass


def _send_email_sync(recipient: str, subject: str, body: str) -> None:
    if not settings.SMTP_HOST or not settings.SMTP_FROM_EMAIL:
        raise EmailDeliveryError("Email delivery is not configured.")
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
            if settings.SMTP_USE_TLS:
                smtp.starttls()
            if settings.SMTP_USERNAME:
                smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        raise EmailDeliveryError("Could not send verification email.") from exc


async def send_email(recipient: str, subject: str, body: str) -> None:
    await run_in_threadpool(_send_email_sync, recipient, subject, body)
