
import os
import requests
import psycopg2
import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Environment Variables ---
DB_HOST = os.environ.get("DB_HOST", "stock_alert_db")
DB_NAME = os.environ.get("DB_NAME", "stock_alerts")
DB_USER = os.environ.get("DB_USER", "admin")
DB_PASS = os.environ.get("DB_PASS", "secret")
FINNHUB_API_KEY = os.environ.get("FINNHUB_API_KEY")

def get_db_connection():
    """Establishes a connection to the PostgreSQL database."""
    while True:
        try:
            conn = psycopg2.connect(
                host=DB_HOST, 
                dbname=DB_NAME, 
                user=DB_USER, 
                password=DB_PASS
            )
            logger.info("Price Service successfully connected to the database.")
            return conn
        except psycopg2.OperationalError as e:
            logger.error(f"Database connection failed: {e}. Retrying in 5 seconds...")
            time.sleep(5)

def get_stock_tickers(conn):
    """Fetches a distinct list of all stock tickers from the user_stocks table."""
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT DISTINCT stock_ticker FROM user_stocks;")
            tickers = [row[0] for row in cur.fetchall()]
            logger.info(f"Found {len(tickers)} unique tickers to update.")
            return tickers
    except psycopg2.Error as e:
        logger.error(f"Error fetching stock tickers: {e}")
        return []

def fetch_stock_price(ticker):
    """Fetches the current price of a stock from the Finnhub API."""
    if not FINNHUB_API_KEY:
        logger.critical("FINNHUB_API_KEY is not set. Cannot fetch prices.")
        return None

    url = f"https://finnhub.io/api/v1/quote?symbol={ticker}&token={FINNHUB_API_KEY}"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status() # Raise an exception for bad status codes
        data = response.json()
        price = data.get('c')
        if price is not None:
            logger.info(f"Fetched price for {ticker}: ${price}")
            return price
        else:
            logger.warning(f"No current price ('c') found in API response for {ticker}.")
            return None
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching price for {ticker} from Finnhub API: {e}")
        return None

def update_stock_price(conn, ticker, price):
    """Updates the current price and last_updated timestamp for a stock in the database."""
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE stocks SET current_price = %s, last_updated = NOW() WHERE ticker = %s;", 
                (price, ticker)
            )
        conn.commit()
        logger.info(f"Successfully updated {ticker} price to ${price} in the database.")
    except psycopg2.Error as e:
        conn.rollback()
        logger.error(f"Database error updating price for {ticker}: {e}")

def run_price_service():
    """Main loop for the price fetching service."""
    logger.info("Price update service is starting...")
    conn = get_db_connection()

    while True:
        logger.info("--- Starting new price update cycle ---")
        tickers = get_stock_tickers(conn)

        if not tickers:
            logger.info("No tickers found in user portfolios. Waiting...")
        else:
            for ticker in tickers:
                price = fetch_stock_price(ticker)
                if price is not None:
                    update_stock_price(conn, ticker, price)
                time.sleep(2) # To respect API rate limits

        logger.info("--- Price update cycle finished. Waiting 60 seconds. ---")
        time.sleep(60) # Wait for a minute before the next full cycle

if __name__ == "__main__":
    run_price_service()
