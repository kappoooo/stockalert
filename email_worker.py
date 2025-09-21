
import os
from celery import Celery
import smtplib
from email.mime.text import MIMEText
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Environment Variables ---
REDIS_HOST = os.environ.get("REDIS_HOST", "stock_alert_redis")

# Configure Celery
celery = Celery(
    'email_worker',
    broker=f'redis://{REDIS_HOST}:6379/0',
    backend=f'redis://{REDIS_HOST}:6379/0'
)

# --- Email Configuration (for a real email server) ---
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'localhost')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 1025))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'False').lower() in ('true', '1', 't')
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')

@celery.task
def send_email(to_email, subject, body):
    """Celery task to send an email. This is a simulated version."""
    logger.info(f"Received email task for: {to_email}")
    logger.info(f"Subject: {subject}")
    logger.info(f"Body:\n{body}")
    
    # In a real application, you would uncomment and configure this section
    # try:
    #     msg = MIMEText(body)
    #     msg['Subject'] = subject
    #     msg['From'] = EMAIL_HOST_USER
    #     msg['To'] = to_email
    #
    #     with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
    #         if EMAIL_USE_TLS:
    #             server.starttls()
    #         if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD:
    #             server.login(EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)
    #         server.send_message(msg)
    #     logger.info(f"Successfully sent email to {to_email}")
    # except Exception as e:
    #     logger.error(f"Failed to send email to {to_email}: {e}", exc_info=True)
    #     # Optional: self.retry(exc=e) to retry the task on failure

    logger.info(f"--- (SIMULATED) Email sent to {to_email} ---")
    return f"Email task for {to_email} completed successfully."
