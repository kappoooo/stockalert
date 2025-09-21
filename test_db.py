
import os
from flask import Flask, request, jsonify
import psycopg2
from psycopg2.extras import RealDictCursor
import hashlib
from datetime import datetime
from decimal import Decimal
from flask_cors import CORS
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=os.environ.get("DB_HOST", "stock_alert_db"),
            port=5432,
            database="stock_alerts",
            user="admin",
            password="secret"
        )
        return conn
    except psycopg2.OperationalError as e:
        logger.critical(f"Database connection failed: {e}")
        raise

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def make_json_serializable(data):
    if isinstance(data, list):
        return [make_json_serializable(item) for item in data]
    if isinstance(data, dict):
        return {key: make_json_serializable(value) for key, value in data.items()}
    if isinstance(data, Decimal):
        return float(data)
    if isinstance(data, datetime):
        return data.isoformat()
    return data

# User endpoints
@app.route('/users', methods=['POST'])
def add_user():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    if not all([email, password]):
        logger.warning("User creation failed: email or password missing.")
        return jsonify({'error': 'email and password are required'}), 400
    
    password_hash = hash_password(password)
    logger.info(f"Creating user with email: {email}")
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, %s) RETURNING id;",
            (email, password_hash)
        )
        user_id = cur.fetchone()[0]
        conn.commit()
        logger.info(f"User {email} created successfully with ID: {user_id}")
        return jsonify({'message': 'User created', 'user_id': user_id}), 201
    except psycopg2.Error as e:
        conn.rollback()
        logger.error(f"Database error during user creation for {email}: {e}")
        return jsonify({'error': 'Email might already exist'}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    if not all([email, password]):
        logger.warning("Login failed: email or password missing.")
        return jsonify({'error': 'email and password are required'}), 400

    password_hash = hash_password(password)
    logger.info(f"Login attempt for user: {email}")
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(
            "SELECT id, email FROM users WHERE email = %s AND password_hash = %s;",
            (email, password_hash)
        )
        user = cur.fetchone()
        if user:
            logger.info(f"User {email} logged in successfully.")
            return jsonify({'message': 'Login successful', 'user': make_json_serializable(dict(user))}), 200
        else:
            logger.warning(f"Invalid login credentials for user: {email}")
            return jsonify({'error': 'Invalid credentials'}), 401
    except psycopg2.Error as e:
        logger.error(f"Database error during login for {email}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

# User-Stock endpoints
@app.route("/user_stocks", methods=["POST"])
def add_user_stock():
    data = request.get_json()
    user_id = data.get("user_id")
    ticker = data.get("ticker").upper()
    name = data.get("name", "")
    if not all([user_id, ticker]):
        logger.warning(f"Add stock failed for user {user_id}: missing ticker.")
        return jsonify({"error": "Missing user_id or ticker"}), 400

    logger.info(f"User {user_id} adding stock: {ticker}")
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT ticker FROM stocks WHERE ticker = %s", (ticker,))
        if not cur.fetchone():
            cur.execute("INSERT INTO stocks (ticker, name) VALUES (%s, %s)", (ticker, name))
            logger.info(f"New stock {ticker} added to the main stocks table.")

        cur.execute("INSERT INTO user_stocks (user_id, stock_ticker) VALUES (%s, %s)", (user_id, ticker))
        conn.commit()
        logger.info(f"Stock {ticker} successfully added to portfolio of user {user_id}.")
        return jsonify({"message": f"Stock {ticker} added to user's list"}), 201
    except psycopg2.Error as e:
        conn.rollback()
        logger.error(f"DB error adding stock {ticker} for user {user_id}: {e}")
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/user_stocks', methods=['GET'])
def get_user_stocks():
    user_id = request.args.get('user_id')
    if not user_id:
        logger.warning("Get user stocks failed: no user_id provided.")
        return jsonify({"error": "user_id is required"}), 400

    logger.info(f"Fetching stocks for user_id: {user_id}")
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute('''
            SELECT s.ticker, s.name, s.current_price, s.last_updated
            FROM stocks s JOIN user_stocks us ON s.ticker = us.stock_ticker
            WHERE us.user_id = %s ORDER BY s.ticker
        ''', (user_id,))
        stocks = cur.fetchall()
        logger.info(f"Found {len(stocks)} stocks for user_id: {user_id}")
        return jsonify(make_json_serializable([dict(s) for s in stocks]))
    except psycopg2.Error as e:
        logger.error(f"DB error fetching stocks for user {user_id}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/user_stocks', methods=['DELETE'])
def delete_user_stock():
    data = request.get_json()
    user_id = data.get('user_id')
    ticker = data.get('ticker')
    if not all([user_id, ticker]):
        logger.warning(f"Delete stock for user {user_id} failed: missing ticker.")
        return jsonify({'error': 'user_id and ticker are required'}), 400

    logger.info(f"User {user_id} attempting to delete stock: {ticker}")
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("SELECT 1 FROM alerts WHERE user_id = %s AND ticker = %s", (user_id, ticker))
        if cur.fetchone():
            logger.warning(f"User {user_id} failed to delete stock {ticker}: active alerts exist.")
            return jsonify({'error': 'Cannot delete stock with existing alerts.'}), 400

        cur.execute("DELETE FROM user_stocks WHERE user_id = %s AND stock_ticker = %s", (user_id, ticker))
        conn.commit()

        if cur.rowcount == 0:
            logger.warning(f"User {user_id} tried to delete non-existent stock {ticker}.")
            return jsonify({'error': 'Stock not found in user\'s portfolio'}), 404

        logger.info(f"Stock {ticker} successfully deleted from portfolio of user {user_id}.")
        return jsonify({'message': f'Stock {ticker} has been removed'}), 200

    except psycopg2.Error as e:
        conn.rollback()
        logger.error(f"DB error deleting stock {ticker} for user {user_id}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

# Alert endpoints
@app.route('/alerts', methods=['POST'])
def create_alert():
    data = request.get_json()
    user_id = data.get('user_id')
    ticker = data.get('ticker')
    target_price = data.get('target_price')
    if not all([user_id, ticker, target_price]):
        logger.warning("Alert creation failed: missing required fields.")
        return jsonify({'error': 'user_id, ticker, and target_price are required'}), 400

    logger.info(f"User {user_id} creating alert for {ticker} at ${target_price}")
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("SELECT current_price FROM stocks WHERE ticker = %s", (ticker,))
        stock = cur.fetchone()
        if not stock or stock['current_price'] is None:
            logger.warning(f"User {user_id} failed to create alert for {ticker}: no current price.")
            return jsonify({'error': 'Cannot create alert for a stock with no price'}), 400
        
        direction = 'above' if float(target_price) > float(stock['current_price']) else 'below'
        cur.execute(
            "INSERT INTO alerts (user_id, ticker, target_price, direction) VALUES (%s, %s, %s, %s) RETURNING id;",
            (user_id, ticker, target_price, direction)
        )
        alert_id = cur.fetchone()['id']
        conn.commit()
        logger.info(f"Alert {alert_id} created for user {user_id} on {ticker}.")
        return jsonify({'message': 'Alert created', 'alert_id': alert_id}), 201
    except psycopg2.Error as e:
        conn.rollback()
        logger.error(f"DB error creating alert for user {user_id} on {ticker}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/alerts', methods=['GET'])
def get_user_alerts():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id is required'}), 400
    
    logger.info(f"Fetching alerts for user_id: {user_id}")
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("SELECT * FROM alerts WHERE user_id = %s ORDER BY created_at DESC", (user_id,))
        alerts = cur.fetchall()
        logger.info(f"Found {len(alerts)} alerts for user_id: {user_id}")
        return jsonify(make_json_serializable([dict(a) for a in alerts]))
    except psycopg2.Error as e:
        logger.error(f"DB error fetching alerts for user {user_id}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/alerts/<int:alert_id>', methods=['DELETE'])
def delete_alert(alert_id):
    logger.info(f"Attempting to delete alert_id: {alert_id}")
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM alerts WHERE id = %s", (alert_id,))
        conn.commit()
        if cur.rowcount == 0:
            logger.warning(f"Attempted to delete non-existent alert_id: {alert_id}")
            return jsonify({'error': 'Alert not found'}), 404
        logger.info(f"Alert {alert_id} deleted successfully.")
        return jsonify({'message': 'Alert deleted'}), 200
    except psycopg2.Error as e:
        conn.rollback()
        logger.error(f"DB error deleting alert {alert_id}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

# Internal endpoints
@app.route('/internal/user/<int:user_id>/email', methods=['GET'])
def get_user_email(user_id):
    logger.info(f"Internal request for email of user_id: {user_id}")
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("SELECT email FROM users WHERE id = %s", (user_id,))
        user = cur.fetchone()
        if user:
            logger.info(f"Found email for user_id: {user_id}")
            return jsonify(make_json_serializable(user))
        else:
            logger.warning(f"Could not find email for user_id: {user_id}")
            return jsonify({'error': 'User not found'}), 404
    except psycopg2.Error as e:
        logger.error(f"DB error fetching email for user {user_id}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/internal/alerts/active', methods=['GET'])
def get_active_alerts():
    logger.info("Internal request for all active alerts.")
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute('''
            SELECT a.id, a.user_id, a.ticker, a.target_price, a.direction, s.current_price
            FROM alerts a JOIN stocks s ON a.ticker = s.ticker
            WHERE a.status = 'active' AND s.current_price IS NOT NULL
        ''')
        alerts = cur.fetchall()
        logger.info(f"Found {len(alerts)} active alerts.")
        return jsonify(make_json_serializable([dict(a) for a in alerts]))
    except psycopg2.Error as e:
        logger.error(f"DB error fetching active alerts: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/internal/alerts/<int:alert_id>/status', methods=['PUT'])
def update_alert_status(alert_id):
    data = request.get_json()
    status = data.get('status')
    if not status or status not in ['active', 'triggered']:
        logger.warning(f"Invalid status update for alert {alert_id}: {status}")
        return jsonify({'error': 'Invalid status'}), 400
    
    logger.info(f"Updating status of alert {alert_id} to {status}")
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE alerts SET status = %s WHERE id = %s", (status, alert_id))
        conn.commit()
        logger.info(f"Alert {alert_id} status updated successfully.")
        return jsonify({'message': f'Alert {alert_id} status updated'})
    except psycopg2.Error as e:
        conn.rollback()
        logger.error(f"DB error updating status for alert {alert_id}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

# Health check
@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy', 'service': 'StockAlert API'})

if __name__ == '__main__':
    app.run(debug=True, port=5001, host='0.0.0.0')
