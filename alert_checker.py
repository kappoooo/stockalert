
import os
import requests
import time
import logging
from celery import Celery

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Environment Variables ---
REDIS_HOST = os.environ.get("REDIS_HOST", "stock_alert_redis")
API_BASE_URL = os.environ.get("API_BASE_URL", "http://test_db:5001")

# Configure Celery
celery = Celery(
    'tasks', 
    broker=f'redis://{REDIS_HOST}:6379/0',
    backend=f'redis://{REDIS_HOST}:6379/0'
)
SEND_EMAIL_TASK = 'email_worker.send_email'

def get_user_email(user_id):
    """Fetches a user's email from the database API."""
    logger.info(f"Fetching email for user_id: {user_id}")
    try:
        response = requests.get(f"{API_BASE_URL}/internal/user/{user_id}/email", timeout=5)
        response.raise_for_status()
        email = response.json().get('email')
        if email:
            logger.info(f"Successfully fetched email for user_id: {user_id}")
            return email
        else:
            logger.warning(f"No email found for user_id: {user_id}")
            return None
    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed when fetching email for user_id {user_id}: {e}")
        return None

def check_alerts():
    """The main loop for checking and processing alerts."""
    logger.info("Alert checker service started.")
    while True:
        logger.info("--- Starting new alert check cycle ---")
        try:
            # Get active alerts from the API
            response = requests.get(f"{API_BASE_URL}/internal/alerts/active", timeout=10)
            response.raise_for_status()
            alerts = response.json()

            if not alerts:
                logger.info("No active alerts found this cycle.")
            else:
                logger.info(f"Found {len(alerts)} active alerts to check.")

            for alert in alerts:
                is_triggered = False
                current_price = alert.get('current_price')
                target_price = alert.get('target_price')
                direction = alert.get('direction')

                if current_price is None:
                    logger.warning(f"Skipping alert {alert['id']} because current_price is missing.")
                    continue

                logger.info(f"Checking alert {alert['id']}: ticker={alert['ticker']}, current_price={current_price}, direction={direction}, target_price={target_price}")

                # Check trigger condition
                if direction == 'above' and float(current_price) >= float(target_price):
                    is_triggered = True
                elif direction == 'below' and float(current_price) <= float(target_price):
                    is_triggered = True

                if is_triggered:
                    logger.info(f"Alert {alert['id']} triggered for {alert['ticker']}! Price: {current_price}, Target: {target_price}")
                    # Update alert status
                    update_response = requests.put(f"{API_BASE_URL}/internal/alerts/{alert['id']}/status", json={'status': 'triggered'}, timeout=5)
                    if update_response.status_code == 200:
                        logger.info(f"Alert {alert['id']} status updated to triggered in database.")

                        # Get user email and send notification task
                        user_email = get_user_email(alert['user_id'])
                        if user_email:
                            subject = f"Stock Alert for {alert['ticker']}"
                            body = (
                                f"Hello,\n\nYour price alert for {alert['ticker']} has been triggered.\n"
                                f"Target Price: ${target_price:.2f}\nCurrent Price: ${current_price:.2f}\n\nThank you for using StockAlert."
                            )
                            celery.send_task(SEND_EMAIL_TASK, args=[user_email, subject, body])
                            logger.info(f"Email notification task sent to Celery for alert {alert['id']}.")
                        else:
                            logger.error(f"Could not send email for alert {alert['id']}: user email not found.")
                    else:
                        logger.error(f"Failed to update alert {alert['id']} status: {update_response.text}")

        except requests.exceptions.RequestException as e:
            logger.error(f"Error checking alerts: API connection failed. Retrying... - {e}")
        except Exception as e:
            logger.error(f"An unexpected error occurred in alert checker: {e}")

        logger.info(f"--- Alert check cycle finished. Waiting 15 seconds. ---")
        time.sleep(15)

if __name__ == "__main__":
    check_alerts()
