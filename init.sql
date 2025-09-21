-- Tworzenie tabeli użytkowników
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tworzenie tabeli akcji (tickery)
CREATE TABLE stocks (
    ticker VARCHAR(10) PRIMARY KEY,
    name VARCHAR(255),
    current_price DECIMAL(10, 2) NULL,  -- Changed from NOT NULL to NULL
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tworzenie tabeli łączącej użytkowników i akcje
CREATE TABLE user_stocks (
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    stock_ticker VARCHAR(10) REFERENCES stocks(ticker) ON DELETE CASCADE,
    PRIMARY KEY (user_id, stock_ticker)
);

-- Tworzenie tabeli alertów
CREATE TABLE alerts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    ticker VARCHAR(10) REFERENCES stocks(ticker) ON DELETE CASCADE,
    target_price DECIMAL(10, 2) NOT NULL,
    direction VARCHAR(10) CHECK (direction IN ('above', 'below')) NOT NULL,
    status VARCHAR(10) CHECK (status IN ('active', 'triggered')) NOT NULL DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indeksy
CREATE INDEX idx_alerts_user ON alerts(user_id);
CREATE INDEX idx_alerts_ticker ON alerts(ticker);
