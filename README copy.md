# StockAlert: A Real-Time Stock Monitoring and Alert System

StockAlert is a full-featured web application that allows users to monitor stock prices in real-time and set up custom price alerts. When a stock in a user's portfolio reaches a specified target price, the system triggers an alert, providing timely notifications.

The application is built with a microservices architecture, using Python, Flask, and PostgreSQL, all orchestrated with Docker Compose.

## Features

*   **User Authentication:** Secure user registration and login functionality.
*   **Portfolio Management:** Users can add stocks to their personal portfolio.
*   **Real-Time Price Updates:** A background service periodically fetches the latest stock prices.
*   **Custom Price Alerts:** Create alerts for stocks to be notified when the price goes above or below a certain target.
*   **Alert Status Tracking:** Alerts are marked as `active` or `triggered`, with a clear visual distinction in the UI.
*   **Safe Deletion:** Users can delete stocks and alerts, with safeguards to prevent deleting a stock that has active alerts tied to it.
*   **Intuitive Dashboard:** A clean and simple user interface for monitoring stocks and managing alerts.

## Architecture

StockAlert is composed of several independent microservices that work together:

*   **`frontend` (main.py):** A Flask-based web application that serves the user interface, handles user registration and login, and communicates with the backend API.
*   **`test_db` (test_db.py):** The core backend API, also built with Flask. It provides endpoints for managing users, stocks, and alerts, and it interacts directly with the database.
*   **`price_service` (price.py):** A dedicated service that fetches the latest stock prices from the Finnhub API and updates the database.
*   **`alert_checker` (alert_checker.py):** A background microservice that periodically checks for active alerts, compares the current stock price with the target price, and updates the alert status to "triggered" if the condition is met.
*   **`db` (PostgreSQL):** A PostgreSQL database used to store all application data, including user credentials, portfolio stocks, and price alerts.

All services are containerized with Docker and managed with `docker-compose.yml`.

## Getting Started

To run the StockAlert application on your local machine, please follow these steps.

### Prerequisites

*   **Docker:** You must have Docker installed and running on your system.
*   **Docker Compose:** This is included with most modern Docker installations.

### Installation

1.  **Clone the Repository:**
    ```bash
    git clone <repository-url>
    cd <repository-directory>
    ```

2.  **Configure API Key:**
    Before running the application, you need to add your free Finnhub API key to the project. Open the `docker-compose.yml` file and replace the placeholder API key with your own:
    ```yaml
    # In docker-compose.yml
    services:
      # ... other services
      price_service:
        # ...
        environment:
          # ...
          - FINNHUB_API_KEY=your_finnhub_api_key_here # <-- ADD YOUR KEY HERE
    ```

3.  **Build and Run the Application:**
    Use Docker Compose to build the images and start all the services in the correct order.
    ```bash
    docker-compose up --build
    ```

4.  **Access the Application:**
    Once all the containers are running, you can access the StockAlert web interface by navigating to:
    [http://localhost:5000](http://localhost:5000)

## Usage

1.  **Register:** Create a new user account with your email and a password.
2.  **Log In:** Log in to access your personal dashboard.
3.  **Add Stocks:** In the "Add New Stock" section, enter the stock's ticker symbol (e.g., `AAPL`) and its name (e.g., `Apple Inc.`).
4.  **Create Alerts:** Use the "Create New Alert" form to select a stock from your portfolio and set a target price. The system will automatically determine if the alert should trigger when the price is `above` or `below` the target.
5.  **Monitor:** Your dashboard will display your portfolio, the latest stock prices, and the status of your alerts. `active` alerts are shown with a green background, and `triggered` alerts are grey.
6.  **Manage:** You can delete stocks or alerts at any time using the "Delete" buttons. Note that you cannot delete a stock if it still has alerts associated with it.

## Technology Stack

*   **Backend:** Python, Flask
*   **Database:** PostgreSQL
*   **Containerization:** Docker, Docker Compose
*   **Frontend:** HTML, CSS, JavaScript (served via Flask templates)
*   **Libraries:**
    *   `requests` (for making API calls)
    *   `psycopg2` (for database interaction)
