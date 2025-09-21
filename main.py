
import os
from flask import Flask, render_template_string, request, session, redirect, url_for, jsonify
import requests
from flask_cors import CORS
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)
app.secret_key = 'your-secret-key-change-this-in-production'

API_BASE_URL = os.environ.get("API_BASE_URL", "http://test_db:5001")

def login_user(email, password):
    try:
        response = requests.post(f"{API_BASE_URL}/login", json={'email': email, 'password': password}, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error logging in user: {e}")
        return None

def register_user(email, password):
    try:
        response = requests.post(f"{API_BASE_URL}/users", json={'email': email, 'password': password}, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error registering user: {e}")
        return None

def get_user_stocks(user_id):
    try:
        response = requests.get(f"{API_BASE_URL}/user_stocks?user_id={user_id}", timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching user stocks: {e}")
        return []

def add_user_stock(user_id, ticker, name):
    try:
        response = requests.post(f"{API_BASE_URL}/user_stocks", json={'user_id': user_id, 'ticker': ticker, 'name': name}, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error adding user stock: {e}")
        return None

def delete_user_stock(user_id, ticker):
    try:
        response = requests.delete(f"{API_BASE_URL}/user_stocks", json={'user_id': user_id, 'ticker': ticker}, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error deleting user stock: {e}")
        try:
            return response.json()
        except (ValueError, AttributeError):
            return {"error": f"Error deleting user stock: {e}"}

def get_user_alerts(user_id):
    try:
        response = requests.get(f"{API_BASE_URL}/alerts?user_id={user_id}", timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching user alerts: {e}")
        return []

def create_alert(user_id, ticker, target_price):
    try:
        response = requests.post(f"{API_BASE_URL}/alerts", json={'user_id': user_id, 'ticker': ticker, 'target_price': target_price}, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error creating alert: {e}")
        try:
            return response.json()
        except (ValueError, AttributeError):
            return {"error": f"Error creating alert: {e}"}

def delete_alert(alert_id):
    try:
        response = requests.delete(f"{API_BASE_URL}/alerts/{alert_id}", timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error deleting alert: {e}")
        return {"error": str(e)}

# --- Templates (remain unchanged) ---
LOGIN_PAGE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>StockAlert - Login</title>
    <style>
        body { font-family: sans-serif; background-color: #f4f4f9; display: flex; justify-content: center; align-items: center; height: 100vh; }
        .container { background-color: white; padding: 40px; border-radius: 10px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); width: 400px; }
        h1 { text-align: center; color: #333; margin-bottom: 20px; }
        .form-group { margin-bottom: 15px; }
        label { display: block; margin-bottom: 5px; color: #555; }
        input { width: 100%; padding: 10px; border-radius: 5px; border: 1px solid #ddd; }
        .btn { width: 100%; padding: 10px; border: none; border-radius: 5px; background-color: #007bff; color: white; cursor: pointer; font-size: 16px; }
        .btn:hover { background-color: #0056b3; }
        .error { color: red; margin-bottom: 10px; text-align: center; }
        .success { color: green; margin-bottom: 10px; text-align: center; }
        .tabs { display: flex; justify-content: space-around; margin-bottom: 20px; }
        .tab { cursor: pointer; padding: 10px; border-bottom: 2px solid transparent; }
        .tab.active { border-bottom: 2px solid #007bff; }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
    </style>
</head>
<body>
    <div class="container">
        <h1>StockAlert</h1>
        <div class="tabs">
            <div class="tab active" onclick="showTab('login')">Login</div>
            <div class="tab" onclick="showTab('register')">Register</div>
        </div>
        {% if error %}<div class="error">{{ error }}</div>{% endif %}
        {% if success %}<div class="success">{{ success }}</div>{% endif %}
        <div id="login" class="tab-content active">
            <form method="POST" action="/login">
                <div class="form-group">
                    <label for="email">Email</label>
                    <input type="email" name="email" required>
                </div>
                <div class="form-group">
                    <label for="password">Password</label>
                    <input type="password" name="password" required>
                </div>
                <button type="submit" class="btn">Login</button>
            </form>
        </div>
        <div id="register" class="tab-content">
            <form method="POST" action="/register">
                <div class="form-group">
                    <label for="email">Email</label>
                    <input type="email" name="email" required>
                </div>
                <div class="form-group">
                    <label for="password">Password</label>
                    <input type="password" name="password" required>
                </div>
                <button type="submit" class="btn">Register</button>
            </form>
        </div>
    </div>
    <script>
        function showTab(tabName) {
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.getElementById(tabName).classList.add('active');
            document.querySelector(`.tab[onclick="showTab('${tabName}')"]`).classList.add('active');
        }
    </script>
</body>
</html>
"""

DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard</title>
    <style>
        body { font-family: sans-serif; background-color: #f4f4f9; }
        .container { max-width: 1200px; margin: auto; padding: 20px; }
        .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
        h1, h2 { color: #333; }
        table { width: 100%; border-collapse: collapse; background-color: white; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        th, td { padding: 12px; border-bottom: 1px solid #ddd; text-align: left; }
        th { background-color: #007bff; color: white; }
        .form-container { background-color: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 20px; }
        .form-group { margin-bottom: 10px; }
        input, select { width: 100%; padding: 8px; border-radius: 4px; border: 1px solid #ddd; }
        .btn { padding: 10px 15px; border-radius: 5px; border: none; color: white; cursor: pointer; }
        .btn-primary { background-color: #007bff; }
        .btn-danger { background-color: #dc3545; }
        .message { padding: 10px; border-radius: 5px; margin-bottom: 15px; }
        .message.success { background-color: #d4edda; color: #155724; }
        .message.error { background-color: #f8d7da; color: #721c24; }
        tr.status-active { background-color: #d4edda; }
        tr.status-triggered { background-color: #e9ecef; color: #6c757d; }
        tr.status-active:hover { background-color: #c3e6cb; }
        tr.status-triggered:hover { background-color: #e2e6ea; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Welcome, {{ session.user.email }}</h1>
            <a href="/logout" class="btn btn-danger">Logout</a>
        </div>

        <div id="message-area"></div>

        <!-- Add Stock Section -->
        <div class="form-container">
            <h2>Add New Stock</h2>
            <form id="add-stock-form">
                <div class="form-group">
                    <label for="ticker">Ticker</label>
                    <input type="text" id="ticker" name="ticker" required>
                </div>
                <div class="form-group">
                    <label for="name">Company Name</label>
                    <input type="text" id="name" name="name" required>
                </div>
                <button type="submit" class="btn btn-primary">Add Stock</button>
            </form>
        </div>

        <!-- Add Alert Section -->
        <div class="form-container">
            <h2>Create New Alert</h2>
            <form id="create-alert-form">
                <div class="form-group">
                    <label for="alert-ticker">Stock</label>
                    <select id="alert-ticker" name="ticker" required>
                        <option value="">-- Select a Stock --</option>
                        {% for stock in stocks %}
                        <option value="{{ stock.ticker }}">{{ stock.name }} ({{ stock.ticker }}) - Current: ${{ "%.2f"|format(stock.current_price) if stock.current_price is not none else 'N/A' }}</option>
                        {% endfor %}
                    </select>
                </div>
                <div class="form-group">
                    <label for="target-price">Target Price</label>
                    <input type="number" step="0.01" id="target-price" name="target_price" required>
                </div>
                <button type="submit" class="btn btn-primary">Create Alert</button>
            </form>
        </div>

        <!-- Stocks Table -->
        <h2>Your Portfolio</h2>
        <table>
            <thead><tr><th>Ticker</th><th>Name</th><th>Current Price</th><th>Last Updated</th><th>Action</th></tr></thead>
            <tbody>
                {% for stock in stocks %}
                <tr>
                    <td>{{ stock.ticker }}</td>
                    <td>{{ stock.name }}</td>
                    <td>${{ "%.2f"|format(stock.current_price) if stock.current_price is not none else 'N/A' }}</td>
                    <td>{{ stock.last_updated if stock.last_updated else 'N/A' }}</td>
                    <td><button class="btn btn-danger" onclick="deleteStock('{{ stock.ticker }}')">Delete</button></td>
                </tr>
                {% else %}
                <tr><td colspan="5">No stocks in your portfolio.</td></tr>
                {% endfor %}
            </tbody>
        </table>

        <!-- Alerts Table -->
        <h2 style="margin-top: 30px;">Your Alerts</h2>
        <table>
            <thead><tr><th>Ticker</th><th>Target Price</th><th>Direction</th><th>Status</th><th>Created</th><th>Action</th></tr></thead>
            <tbody>
                {% for alert in alerts %}
                <tr class="status-{{ alert.status }}">
                    <td>{{ alert.ticker }}</td>
                    <td>${{ "%.2f"|format(alert.target_price) }}</td>
                    <td>{{ alert.direction }}</td>
                    <td>{{ alert.status }}</td>
                    <td>{{ alert.created_at }}</td>
                    <td><button class="btn btn-danger" onclick="deleteAlert({{ alert.id }})">Delete</button></td>
                </tr>
                {% else %}
                <tr><td colspan="6">You have no alerts.</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>

    <script>
        function showMessage(text, type) {
            const messageArea = document.getElementById('message-area');
            messageArea.innerHTML = `<div class="message ${type}">${text}</div>`;
            setTimeout(() => { messageArea.innerHTML = '' }, 3000);
        }

        document.getElementById('add-stock-form').addEventListener('submit', function(e) {
            e.preventDefault();
            const ticker = document.getElementById('ticker').value;
            const name = document.getElementById('name').value;
            fetch('/add_stock', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ ticker, name })
            })
            .then(res => res.json())
            .then(data => {
                if (data.message) {
                    showMessage(data.message, 'success');
                    setTimeout(() => location.reload(), 1000);
                } else {
                    showMessage(data.error || 'Failed to add stock', 'error');
                }
            });
        });

        document.getElementById('create-alert-form').addEventListener('submit', function(e) {
            e.preventDefault();
            const ticker = document.getElementById('alert-ticker').value;
            const target_price = document.getElementById('target-price').value;
            fetch('/create_alert', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ ticker, target_price })
            })
            .then(res => res.json())
            .then(data => {
                if (data.message) {
                    showMessage(data.message, 'success');
                    setTimeout(() => location.reload(), 1000);
                } else {
                    showMessage(data.error || 'Failed to create alert', 'error');
                }
            });
        });

        function deleteStock(ticker) {
            if (!confirm(`Are you sure you want to delete ${ticker}?`)) return;
            fetch(`/delete_stock/${ticker}`, { 
                method: 'POST' 
            })
            .then(res => res.json())
            .then(data => {
                if (data.message) {
                    showMessage(data.message, 'success');
                    setTimeout(() => location.reload(), 1000);
                } else {
                    showMessage(data.error || 'Failed to delete stock', 'error');
                }
            });
        }

        function deleteAlert(alertId) {
            if (!confirm('Are you sure you want to delete this alert?')) return;
            fetch(`/delete_alert/${alertId}`, { 
                method: 'POST' 
            })
            .then(res => res.json())
            .then(data => {
                if (data.message) {
                    showMessage(data.message, 'success');
                    setTimeout(() => location.reload(), 1000);
                } else {
                    showMessage(data.error || 'Failed to delete alert', 'error');
                }
            });
        }
    </script>
</body>
</html>
"""

# Routes
@app.route('/')
def home():
    if 'user' not in session:
        logger.info("User not in session, redirecting to login.")
        return redirect(url_for('login_page'))
    logger.info("User in session, redirecting to dashboard.")
    return redirect(url_for('dashboard'))

@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        logger.info(f"Login attempt for email: {email}")
        result = login_user(email, password)
        if result and 'user' in result:
            session['user'] = result['user']
            logger.info(f"Login successful for {email}, redirecting to dashboard.")
            return redirect(url_for('dashboard'))
        else:
            logger.warning(f"Invalid credentials for email: {email}")
            return render_template_string(LOGIN_PAGE_TEMPLATE, error='Invalid credentials')
    return render_template_string(LOGIN_PAGE_TEMPLATE)

@app.route('/register', methods=['POST'])
def register():
    email = request.form.get('email')
    password = request.form.get('password')
    logger.info(f"Registration attempt for email: {email}")
    result = register_user(email, password)
    if result and 'user_id' in result:
        logger.info(f"Registration successful for {email}.")
        return render_template_string(LOGIN_PAGE_TEMPLATE, success='Registration successful! Please login.')
    else:
        logger.warning(f"Registration failed for {email}. It might already exist.")
        return render_template_string(LOGIN_PAGE_TEMPLATE, error='Registration failed. Email might already exist.')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        logger.warning("Unauthorized access to dashboard, redirecting to login.")
        return redirect(url_for('login_page'))
    user_id = session['user']['id']
    logger.info(f"Fetching dashboard data for user_id: {user_id}")
    stocks = get_user_stocks(user_id)
    alerts = get_user_alerts(user_id)
    logger.info(f"Rendering dashboard for user_id: {user_id} with {len(stocks)} stocks and {len(alerts)} alerts.")
    return render_template_string(DASHBOARD_TEMPLATE, stocks=stocks, alerts=alerts)

@app.route('/add_stock', methods=['POST'])
def add_stock_route():
    if 'user' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    data = request.get_json()
    ticker = data.get('ticker')
    user_id = session['user']['id']
    logger.info(f"User {user_id} attempting to add stock: {ticker}")
    result = add_user_stock(user_id, ticker, data.get('name'))
    if result and 'message' in result:
        logger.info(f"Successfully added stock {ticker} for user {user_id}.")
        return jsonify(result), 201
    else:
        logger.error(f"Failed to add stock {ticker} for user {user_id}. Reason: {result.get('error') if result else 'Unknown'}")
        return jsonify({'error': result.get('error', 'Failed to add stock')}), 500

@app.route('/delete_stock/<ticker>', methods=['POST'])
def delete_stock_route(ticker):
    if 'user' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    user_id = session['user']['id']
    logger.info(f"User {user_id} attempting to delete stock: {ticker}")
    result = delete_user_stock(user_id, ticker)
    if result and 'message' in result:
        logger.info(f"Successfully deleted stock {ticker} for user {user_id}.")
        return jsonify(result), 200
    else:
        logger.error(f"Failed to delete stock {ticker} for user {user_id}. Reason: {result.get('error') if result else 'Unknown'}")
        return jsonify({'error': result.get('error', 'Failed to delete stock')}), 500

@app.route('/create_alert', methods=['POST'])
def create_alert_route():
    if 'user' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    data = request.get_json()
    ticker = data.get('ticker')
    user_id = session['user']['id']
    logger.info(f"User {user_id} attempting to create alert for stock: {ticker}")
    result = create_alert(user_id, ticker, data.get('target_price'))
    if result and 'message' in result:
        logger.info(f"Successfully created alert for {ticker} for user {user_id}.")
        return jsonify(result), 201
    else:
        logger.error(f"Failed to create alert for {ticker} for user {user_id}. Reason: {result.get('error') if result else 'Unknown'}")
        return jsonify({'error': result.get('error', 'Failed to create alert')}), 500

@app.route('/delete_alert/<int:alert_id>', methods=['POST'])
def delete_alert_route(alert_id):
    if 'user' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    user_id = session['user']['id']
    logger.info(f"User {user_id} attempting to delete alert ID: {alert_id}")
    result = delete_alert(alert_id)
    if result and 'message' in result:
        logger..info(f"Successfully deleted alert {alert_id} for user {user_id}.")
        return jsonify(result), 200
    else:
        logger.error(f"Failed to delete alert {alert_id} for user {user_id}. Reason: {result.get('error') if result else 'Unknown'}")
        return jsonify({'error': 'Failed to delete alert'}), 500

@app.route('/logout')
def logout():
    user_email = session.get('user', {}).get('email', 'Unknown')
    logger.info(f"User {user_email} logging out.")
    session.pop('user', None)
    return redirect(url_for('login_page'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
