from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime, timedelta
import secrets
import random
import math
import yfinance as yf

# Helper function to map symbols (add .NS for Indian stocks)
def get_yahoo_symbol(symbol):
    indian_stocks = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK', 'WIPRO', 'BHARTIARTL', 'SBIN']
    if symbol in indian_stocks:
        return symbol + '.NS'
    return symbol

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# Database initialization
def init_db():
    conn = sqlite3.connect('stock_market.db')
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Wallet table
    c.execute('''CREATE TABLE IF NOT EXISTS wallet (
        user_id INTEGER PRIMARY KEY,
        virtual_balance REAL DEFAULT 100000.00,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )''')
    
    # Stocks table
    c.execute('''CREATE TABLE IF NOT EXISTS stocks (
        stock_id INTEGER PRIMARY KEY AUTOINCREMENT,
        stock_symbol TEXT UNIQUE NOT NULL,
        stock_name TEXT NOT NULL,
        current_price REAL NOT NULL,
        previous_price REAL DEFAULT 0,
        day_high REAL DEFAULT 0,
        day_low REAL DEFAULT 0,
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Transactions table
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
        transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        stock_symbol TEXT NOT NULL,
        transaction_type TEXT NOT NULL,
        order_type TEXT DEFAULT 'MARKET',
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        total_amount REAL NOT NULL,
        date_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )''')
    
    # Portfolio table
    c.execute('''CREATE TABLE IF NOT EXISTS portfolio (
        portfolio_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        stock_symbol TEXT NOT NULL,
        quantity INTEGER DEFAULT 0,
        invested_amount REAL DEFAULT 0,
        FOREIGN KEY (user_id) REFERENCES users(user_id),
        UNIQUE(user_id, stock_symbol)
    )''')

    # SIP Plans table
    c.execute('''CREATE TABLE IF NOT EXISTS sip_plans (
        sip_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        stock_symbol TEXT NOT NULL,
        sip_amount REAL NOT NULL,
        frequency TEXT NOT NULL DEFAULT 'MONTHLY',
        start_date TEXT NOT NULL,
        next_execution TEXT NOT NULL,
        status TEXT DEFAULT 'ACTIVE',
        total_invested REAL DEFAULT 0,
        total_units REAL DEFAULT 0,
        installments_done INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )''')

    # SIP Execution Log table
    c.execute('''CREATE TABLE IF NOT EXISTS sip_executions (
        execution_id INTEGER PRIMARY KEY AUTOINCREMENT,
        sip_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        stock_symbol TEXT NOT NULL,
        amount REAL NOT NULL,
        price REAL NOT NULL,
        units_bought REAL NOT NULL,
        executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (sip_id) REFERENCES sip_plans(sip_id),
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )''')

    # Limit Orders table
    c.execute('''CREATE TABLE IF NOT EXISTS limit_orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        stock_symbol TEXT NOT NULL,
        order_type TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        target_price REAL NOT NULL,
        status TEXT DEFAULT 'PENDING',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        executed_at TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )''')

    # Watchlist table
    c.execute('''CREATE TABLE IF NOT EXISTS watchlist (
        watchlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        stock_symbol TEXT NOT NULL,
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id),
        UNIQUE(user_id, stock_symbol)
    )''')
    
    # Initialize sample stocks if empty
    c.execute("SELECT COUNT(*) FROM stocks")
    if c.fetchone()[0] == 0:
        sample_stocks = [
            ('AAPL', 'Apple Inc.', 175.50),
            ('GOOGL', 'Alphabet Inc.', 142.30),
            ('MSFT', 'Microsoft Corp.', 410.20),
            ('AMZN', 'Amazon.com Inc.', 178.90),
            ('TSLA', 'Tesla Inc.', 195.40),
            ('META', 'Meta Platforms', 487.60),
            ('NVDA', 'NVIDIA Corp.', 722.15),
            ('NFLX', 'Netflix Inc.', 598.30),
            ('AMD', 'Advanced Micro Devices', 187.25),
            ('INTC', 'Intel Corp.', 42.80),
            ('ORCL', 'Oracle Corp.', 115.60),
            ('IBM', 'IBM Corp.', 198.45),
            ('RELIANCE', 'Reliance Industries', 2845.60),
            ('TCS', 'Tata Consultancy Services', 3567.80),
            ('INFY', 'Infosys Ltd.', 1432.90),
            ('HDFCBANK', 'HDFC Bank', 1687.45),
            ('ICICIBANK', 'ICICI Bank', 1089.30),
            ('WIPRO', 'Wipro Ltd.', 445.70),
            ('BHARTIARTL', 'Bharti Airtel', 1254.35),
            ('SBIN', 'State Bank of India', 623.80)
        ]
        for s in sample_stocks:
            c.execute("INSERT INTO stocks (stock_symbol, stock_name, current_price, previous_price, day_high, day_low) VALUES (?, ?, ?, ?, ?, ?)",
                     (s[0], s[1], s[2], s[2], s[2] * 1.02, s[2] * 0.98))
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

# Helper function to get database connection
def get_db():
    conn = sqlite3.connect('stock_market.db')
    conn.row_factory = sqlite3.Row
    return conn

# Update stock prices using yfinance (Real-time Data with Caching)
def update_stock_prices():
    conn = get_db()
    c = conn.cursor()
    
    # Check if update is needed (cache for 60 seconds)
    c.execute("SELECT last_updated FROM stocks ORDER BY last_updated ASC LIMIT 1")
    oldest = c.fetchone()
    
    should_update = False
    now = datetime.now()
    
    if oldest:
        last_up = oldest['last_updated']
        if not last_up: should_update = True
        else:
            try:
                dt = datetime.fromisoformat(last_up)
                if (now - dt).total_seconds() > 60: should_update = True
            except: should_update = True
    else: should_update = True
        
    if not should_update:
        conn.close()
        return

    # Fetch Real Data
    try:
        c.execute("SELECT stock_symbol FROM stocks")
        stocks = c.fetchall()
        symbols = [s['stock_symbol'] for s in stocks]
        yf_symbols = [get_yahoo_symbol(s) for s in symbols]
        
        sym_map = {get_yahoo_symbol(s): s for s in symbols}
        
        if yf_symbols:
            tickers = yf.Tickers(' '.join(yf_symbols))
            for ysym, ticker in tickers.tickers.items():
                try:
                    info = ticker.fast_info
                    current = info.last_price
                    if current:
                        high = info.day_high
                        low = info.day_low
                        prev = info.previous_close
                        orig = sym_map.get(ysym, sym_map.get(ysym.replace('.NS', ''), ysym))
                        
                        c.execute("""UPDATE stocks SET previous_price = ?, current_price = ?, 
                                     day_high = ?, day_low = ?, last_updated = ? WHERE stock_symbol = ?""",
                                  (prev, current, high, low, now.isoformat(), orig))
                except Exception as e:
                    print(f"Error updating {ysym}: {e}")
                    continue
            conn.commit()
    except Exception as e:
        print(f"YFinance Error: {e}")
    finally:
        conn.close()

# Update stock prices randomly (simulated market movement) - DEPRECATED
def _update_stock_prices_simulated():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT stock_symbol, current_price, day_high, day_low FROM stocks")
    stocks = c.fetchall()
    
    for stock in stocks:
        change_percent = random.uniform(-0.03, 0.03)
        new_price = round(stock['current_price'] * (1 + change_percent), 2)
        day_high = max(stock['day_high'], new_price)
        day_low = min(stock['day_low'], new_price) if stock['day_low'] > 0 else new_price
        c.execute("""UPDATE stocks SET previous_price = current_price, current_price = ?, 
                     day_high = ?, day_low = ?, last_updated = ? WHERE stock_symbol = ?""",
                 (new_price, day_high, day_low, datetime.now().isoformat(), stock['stock_symbol']))
    
    conn.commit()
    conn.close()

# Check and execute pending limit orders
def check_limit_orders():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM limit_orders WHERE status = 'PENDING'")
    orders = c.fetchall()

    for order in orders:
        c.execute("SELECT current_price FROM stocks WHERE stock_symbol = ?", (order['stock_symbol'],))
        stock = c.fetchone()
        if not stock:
            continue

        current_price = stock['current_price']
        should_execute = False

        if order['order_type'] == 'BUY_LIMIT' and current_price <= order['target_price']:
            should_execute = True
        elif order['order_type'] == 'SELL_LIMIT' and current_price >= order['target_price']:
            should_execute = True
        elif order['order_type'] == 'STOP_LOSS' and current_price <= order['target_price']:
            should_execute = True

        if should_execute:
            execute_limit_order(c, order, current_price)

    conn.commit()
    conn.close()

def execute_limit_order(cursor, order, price):
    total_amount = price * order['quantity']

    if order['order_type'] in ('BUY_LIMIT',):
        # Check wallet balance
        cursor.execute("SELECT virtual_balance FROM wallet WHERE user_id = ?", (order['user_id'],))
        wallet = cursor.fetchone()
        if not wallet or wallet['virtual_balance'] < total_amount:
            cursor.execute("UPDATE limit_orders SET status = 'FAILED' WHERE order_id = ?", (order['order_id'],))
            return

        # Deduct wallet
        cursor.execute("UPDATE wallet SET virtual_balance = virtual_balance - ? WHERE user_id = ?",
                       (total_amount, order['user_id']))

        # Record transaction
        cursor.execute("""INSERT INTO transactions 
                         (user_id, stock_symbol, transaction_type, order_type, quantity, price, total_amount) 
                         VALUES (?, ?, 'BUY', 'LIMIT', ?, ?, ?)""",
                      (order['user_id'], order['stock_symbol'], order['quantity'], price, total_amount))

        # Update portfolio
        cursor.execute("SELECT * FROM portfolio WHERE user_id = ? AND stock_symbol = ?",
                       (order['user_id'], order['stock_symbol']))
        portfolio = cursor.fetchone()
        if portfolio:
            cursor.execute("""UPDATE portfolio SET quantity = quantity + ?, invested_amount = invested_amount + ?
                             WHERE user_id = ? AND stock_symbol = ?""",
                          (order['quantity'], total_amount, order['user_id'], order['stock_symbol']))
        else:
            cursor.execute("""INSERT INTO portfolio (user_id, stock_symbol, quantity, invested_amount)
                             VALUES (?, ?, ?, ?)""",
                          (order['user_id'], order['stock_symbol'], order['quantity'], total_amount))

    elif order['order_type'] in ('SELL_LIMIT', 'STOP_LOSS'):
        # Check portfolio
        cursor.execute("SELECT * FROM portfolio WHERE user_id = ? AND stock_symbol = ?",
                       (order['user_id'], order['stock_symbol']))
        portfolio = cursor.fetchone()
        if not portfolio or portfolio['quantity'] < order['quantity']:
            cursor.execute("UPDATE limit_orders SET status = 'FAILED' WHERE order_id = ?", (order['order_id'],))
            return

        # Add to wallet
        cursor.execute("UPDATE wallet SET virtual_balance = virtual_balance + ? WHERE user_id = ?",
                       (total_amount, order['user_id']))

        # Record transaction
        cursor.execute("""INSERT INTO transactions 
                         (user_id, stock_symbol, transaction_type, order_type, quantity, price, total_amount) 
                         VALUES (?, ?, 'SELL', 'LIMIT', ?, ?, ?)""",
                      (order['user_id'], order['stock_symbol'], order['quantity'], price, total_amount))

        # Update portfolio
        new_qty = portfolio['quantity'] - order['quantity']
        if new_qty == 0:
            cursor.execute("DELETE FROM portfolio WHERE user_id = ? AND stock_symbol = ?",
                          (order['user_id'], order['stock_symbol']))
        else:
            invested_per_share = portfolio['invested_amount'] / portfolio['quantity']
            cursor.execute("""UPDATE portfolio SET quantity = ?, invested_amount = ?
                             WHERE user_id = ? AND stock_symbol = ?""",
                          (new_qty, invested_per_share * new_qty, order['user_id'], order['stock_symbol']))

    cursor.execute("UPDATE limit_orders SET status = 'EXECUTED', executed_at = ? WHERE order_id = ?",
                   (datetime.now().isoformat(), order['order_id']))

# Execute pending SIPs
def check_and_execute_sips():
    conn = get_db()
    c = conn.cursor()
    today = datetime.now().strftime('%Y-%m-%d')
    
    c.execute("SELECT * FROM sip_plans WHERE status = 'ACTIVE' AND next_execution <= ?", (today,))
    sips = c.fetchall()

    for sip in sips:
        c.execute("SELECT current_price FROM stocks WHERE stock_symbol = ?", (sip['stock_symbol'],))
        stock = c.fetchone()
        if not stock:
            continue

        price = stock['current_price']
        units = round(sip['sip_amount'] / price, 4)

        # Check wallet
        c.execute("SELECT virtual_balance FROM wallet WHERE user_id = ?", (sip['user_id'],))
        wallet = c.fetchone()
        if not wallet or wallet['virtual_balance'] < sip['sip_amount']:
            continue

        # Deduct wallet
        c.execute("UPDATE wallet SET virtual_balance = virtual_balance - ? WHERE user_id = ?",
                  (sip['sip_amount'], sip['user_id']))

        # Record SIP execution
        c.execute("""INSERT INTO sip_executions (sip_id, user_id, stock_symbol, amount, price, units_bought)
                     VALUES (?, ?, ?, ?, ?, ?)""",
                  (sip['sip_id'], sip['user_id'], sip['stock_symbol'], sip['sip_amount'], price, units))

        # Record as transaction
        quantity = max(1, int(units))
        actual_amount = price * quantity
        c.execute("""INSERT INTO transactions 
                     (user_id, stock_symbol, transaction_type, order_type, quantity, price, total_amount)
                     VALUES (?, ?, 'BUY', 'SIP', ?, ?, ?)""",
                  (sip['user_id'], sip['stock_symbol'], quantity, price, actual_amount))

        # Update portfolio
        c.execute("SELECT * FROM portfolio WHERE user_id = ? AND stock_symbol = ?",
                  (sip['user_id'], sip['stock_symbol']))
        portfolio = c.fetchone()
        if portfolio:
            c.execute("""UPDATE portfolio SET quantity = quantity + ?, invested_amount = invested_amount + ?
                         WHERE user_id = ? AND stock_symbol = ?""",
                      (quantity, actual_amount, sip['user_id'], sip['stock_symbol']))
        else:
            c.execute("""INSERT INTO portfolio (user_id, stock_symbol, quantity, invested_amount)
                         VALUES (?, ?, ?, ?)""",
                      (sip['user_id'], sip['stock_symbol'], quantity, actual_amount))

        # Calculate next execution date
        freq = sip['frequency']
        next_exec = datetime.strptime(sip['next_execution'], '%Y-%m-%d')
        if freq == 'DAILY':
            next_exec += timedelta(days=1)
        elif freq == 'WEEKLY':
            next_exec += timedelta(weeks=1)
        elif freq == 'MONTHLY':
            month = next_exec.month + 1
            year = next_exec.year
            if month > 12:
                month = 1
                year += 1
            day = min(next_exec.day, 28)
            next_exec = next_exec.replace(year=year, month=month, day=day)

        c.execute("""UPDATE sip_plans SET next_execution = ?, total_invested = total_invested + ?,
                     total_units = total_units + ?, installments_done = installments_done + 1
                     WHERE sip_id = ?""",
                  (next_exec.strftime('%Y-%m-%d'), sip['sip_amount'], units, sip['sip_id']))

    conn.commit()
    conn.close()


# ==================== Page Routes ====================
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.json
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({'success': False, 'message': 'Username and password required'}), 400
        
        hashed_password = generate_password_hash(password)
        
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", 
                     (username, hashed_password))
            user_id = c.lastrowid
            c.execute("INSERT INTO wallet (user_id, virtual_balance) VALUES (?, ?)", 
                     (user_id, 100000.00))
            conn.commit()
            conn.close()
            return jsonify({'success': True, 'message': 'Registration successful!'})
        except sqlite3.IntegrityError:
            return jsonify({'success': False, 'message': 'Username already exists'}), 400
    
    return render_template('auth.html', mode='register')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.json
        username = data.get('username')
        password = data.get('password')
        
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = c.fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            return jsonify({'success': True, 'message': 'Login successful!'})
        
        return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
    
    return render_template('auth.html', mode='login')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/portfolio')
def portfolio():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('portfolio.html')

@app.route('/transactions')
def transactions():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('transactions.html')

@app.route('/sip')
def sip_page():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('sip.html')

@app.route('/trading')
def trading_page():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('trading.html')


# ==================== Core API Routes ====================
@app.route('/api/wallet')
def get_wallet():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT virtual_balance FROM wallet WHERE user_id = ?", (session['user_id'],))
    wallet = c.fetchone()
    conn.close()
    return jsonify({'balance': wallet['virtual_balance'] if wallet else 0})

@app.route('/api/stocks')
def get_stocks():
    update_stock_prices()
    check_limit_orders()
    check_and_execute_sips()

    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM stocks ORDER BY stock_symbol")
    stocks = c.fetchall()
    conn.close()
    
    result = []
    for stock in stocks:
        d = dict(stock)
        prev = d.get('previous_price', d['current_price'])
        if prev and prev > 0:
            d['change_pct'] = round(((d['current_price'] - prev) / prev) * 100, 2)
        else:
            d['change_pct'] = 0
        result.append(d)
    
    return jsonify(result)

@app.route('/api/buy', methods=['POST'])
def buy_stock():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.json
    stock_symbol = data.get('stock_symbol')
    quantity = int(data.get('quantity', 0))
    
    if quantity <= 0:
        return jsonify({'success': False, 'message': 'Invalid quantity'}), 400
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute("SELECT current_price FROM stocks WHERE stock_symbol = ?", (stock_symbol,))
    stock = c.fetchone()
    if not stock:
        conn.close()
        return jsonify({'success': False, 'message': 'Stock not found'}), 404
    
    price = stock['current_price']
    total_cost = price * quantity
    
    c.execute("SELECT virtual_balance FROM wallet WHERE user_id = ?", (session['user_id'],))
    wallet = c.fetchone()
    
    if wallet['virtual_balance'] < total_cost:
        conn.close()
        return jsonify({'success': False, 'message': 'Insufficient balance'}), 400
    
    new_balance = wallet['virtual_balance'] - total_cost
    c.execute("UPDATE wallet SET virtual_balance = ? WHERE user_id = ?", 
             (new_balance, session['user_id']))
    
    c.execute("""INSERT INTO transactions 
                 (user_id, stock_symbol, transaction_type, order_type, quantity, price, total_amount) 
                 VALUES (?, ?, 'BUY', 'MARKET', ?, ?, ?)""",
             (session['user_id'], stock_symbol, quantity, price, total_cost))
    
    c.execute("SELECT * FROM portfolio WHERE user_id = ? AND stock_symbol = ?", 
             (session['user_id'], stock_symbol))
    portfolio = c.fetchone()
    
    if portfolio:
        new_quantity = portfolio['quantity'] + quantity
        new_invested = portfolio['invested_amount'] + total_cost
        c.execute("""UPDATE portfolio SET quantity = ?, invested_amount = ? 
                     WHERE user_id = ? AND stock_symbol = ?""",
                 (new_quantity, new_invested, session['user_id'], stock_symbol))
    else:
        c.execute("""INSERT INTO portfolio (user_id, stock_symbol, quantity, invested_amount) 
                     VALUES (?, ?, ?, ?)""",
                 (session['user_id'], stock_symbol, quantity, total_cost))
    
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': f'Successfully bought {quantity} shares of {stock_symbol}'})

@app.route('/api/sell', methods=['POST'])
def sell_stock():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.json
    stock_symbol = data.get('stock_symbol')
    quantity = int(data.get('quantity', 0))
    
    if quantity <= 0:
        return jsonify({'success': False, 'message': 'Invalid quantity'}), 400
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute("SELECT * FROM portfolio WHERE user_id = ? AND stock_symbol = ?", 
             (session['user_id'], stock_symbol))
    portfolio = c.fetchone()
    
    if not portfolio or portfolio['quantity'] < quantity:
        conn.close()
        return jsonify({'success': False, 'message': 'Insufficient stocks to sell'}), 400
    
    c.execute("SELECT current_price FROM stocks WHERE stock_symbol = ?", (stock_symbol,))
    stock = c.fetchone()
    price = stock['current_price']
    total_sale = price * quantity
    
    c.execute("SELECT virtual_balance FROM wallet WHERE user_id = ?", (session['user_id'],))
    wallet = c.fetchone()
    new_balance = wallet['virtual_balance'] + total_sale
    c.execute("UPDATE wallet SET virtual_balance = ? WHERE user_id = ?", 
             (new_balance, session['user_id']))
    
    c.execute("""INSERT INTO transactions 
                 (user_id, stock_symbol, transaction_type, order_type, quantity, price, total_amount) 
                 VALUES (?, ?, 'SELL', 'MARKET', ?, ?, ?)""",
             (session['user_id'], stock_symbol, quantity, price, total_sale))
    
    new_quantity = portfolio['quantity'] - quantity
    invested_per_share = portfolio['invested_amount'] / portfolio['quantity']
    new_invested = invested_per_share * new_quantity
    
    if new_quantity == 0:
        c.execute("DELETE FROM portfolio WHERE user_id = ? AND stock_symbol = ?", 
                 (session['user_id'], stock_symbol))
    else:
        c.execute("""UPDATE portfolio SET quantity = ?, invested_amount = ? 
                     WHERE user_id = ? AND stock_symbol = ?""",
                 (new_quantity, new_invested, session['user_id'], stock_symbol))
    
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': f'Successfully sold {quantity} shares of {stock_symbol}'})

@app.route('/api/portfolio')
def get_portfolio():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db()
    c = conn.cursor()
    c.execute("""SELECT p.*, s.stock_name, s.current_price 
                 FROM portfolio p 
                 JOIN stocks s ON p.stock_symbol = s.stock_symbol 
                 WHERE p.user_id = ?""", (session['user_id'],))
    portfolio = c.fetchall()
    conn.close()
    
    portfolio_data = []
    for item in portfolio:
        current_value = item['quantity'] * item['current_price']
        profit_loss = current_value - item['invested_amount']
        profit_loss_pct = (profit_loss / item['invested_amount']) * 100 if item['invested_amount'] > 0 else 0
        
        portfolio_data.append({
            'stock_symbol': item['stock_symbol'],
            'stock_name': item['stock_name'],
            'quantity': item['quantity'],
            'invested_amount': item['invested_amount'],
            'current_price': item['current_price'],
            'current_value': current_value,
            'profit_loss': profit_loss,
            'profit_loss_pct': profit_loss_pct
        })
    
    return jsonify(portfolio_data)

@app.route('/api/transactions')
def get_transactions():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db()
    c = conn.cursor()
    c.execute("""SELECT t.*, s.stock_name 
                 FROM transactions t 
                 JOIN stocks s ON t.stock_symbol = s.stock_symbol 
                 WHERE t.user_id = ? 
                 ORDER BY t.date_time DESC""", (session['user_id'],))
    transactions = c.fetchall()
    conn.close()
    return jsonify([dict(t) for t in transactions])


# ==================== SIP API Routes ====================
@app.route('/api/sip/create', methods=['POST'])
def create_sip():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json
    stock_symbol = data.get('stock_symbol')
    sip_amount = float(data.get('sip_amount', 0))
    frequency = data.get('frequency', 'MONTHLY')

    if sip_amount < 100:
        return jsonify({'success': False, 'message': 'Minimum SIP amount is Rs 100'}), 400

    if frequency not in ('DAILY', 'WEEKLY', 'MONTHLY'):
        return jsonify({'success': False, 'message': 'Invalid frequency'}), 400

    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM stocks WHERE stock_symbol = ?", (stock_symbol,))
    stock = c.fetchone()
    if not stock:
        conn.close()
        return jsonify({'success': False, 'message': 'Stock not found'}), 404

    today = datetime.now().strftime('%Y-%m-%d')
    # First execution is today
    c.execute("""INSERT INTO sip_plans (user_id, stock_symbol, sip_amount, frequency, start_date, next_execution)
                 VALUES (?, ?, ?, ?, ?, ?)""",
              (session['user_id'], stock_symbol, sip_amount, frequency, today, today))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': f'SIP created for {stock_symbol} - Rs {sip_amount} {frequency.lower()}'})

@app.route('/api/sip/list')
def list_sips():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn = get_db()
    c = conn.cursor()
    c.execute("""SELECT sp.*, s.stock_name, s.current_price
                 FROM sip_plans sp
                 JOIN stocks s ON sp.stock_symbol = s.stock_symbol
                 WHERE sp.user_id = ?
                 ORDER BY sp.created_at DESC""", (session['user_id'],))
    sips = c.fetchall()
    conn.close()

    result = []
    for sip in sips:
        d = dict(sip)
        if d['total_units'] > 0 and d['current_price']:
            d['current_value'] = round(d['total_units'] * d['current_price'], 2)
            d['returns'] = round(d['current_value'] - d['total_invested'], 2)
            d['returns_pct'] = round((d['returns'] / d['total_invested']) * 100, 2) if d['total_invested'] > 0 else 0
        else:
            d['current_value'] = 0
            d['returns'] = 0
            d['returns_pct'] = 0
        result.append(d)

    return jsonify(result)

@app.route('/api/sip/cancel', methods=['POST'])
def cancel_sip():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json
    sip_id = data.get('sip_id')

    conn = get_db()
    c = conn.cursor()
    c.execute("UPDATE sip_plans SET status = 'CANCELLED' WHERE sip_id = ? AND user_id = ?",
              (sip_id, session['user_id']))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': 'SIP cancelled successfully'})

@app.route('/api/sip/history')
def sip_history():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn = get_db()
    c = conn.cursor()
    c.execute("""SELECT se.*, s.stock_name
                 FROM sip_executions se
                 JOIN stocks s ON se.stock_symbol = s.stock_symbol
                 WHERE se.user_id = ?
                 ORDER BY se.executed_at DESC""", (session['user_id'],))
    history = c.fetchall()
    conn.close()

    return jsonify([dict(h) for h in history])


# ==================== Limit Order API Routes ====================
@app.route('/api/order/limit', methods=['POST'])
def create_limit_order():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json
    stock_symbol = data.get('stock_symbol')
    order_type = data.get('order_type')
    quantity = int(data.get('quantity', 0))
    target_price = float(data.get('target_price', 0))

    if quantity <= 0 or target_price <= 0:
        return jsonify({'success': False, 'message': 'Invalid quantity or price'}), 400

    if order_type not in ('BUY_LIMIT', 'SELL_LIMIT', 'STOP_LOSS'):
        return jsonify({'success': False, 'message': 'Invalid order type'}), 400

    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT * FROM stocks WHERE stock_symbol = ?", (stock_symbol,))
    stock = c.fetchone()
    if not stock:
        conn.close()
        return jsonify({'success': False, 'message': 'Stock not found'}), 404

    # Validate order logic
    current_price = stock['current_price']
    if order_type == 'BUY_LIMIT' and target_price >= current_price:
        conn.close()
        return jsonify({'success': False, 'message': 'Buy limit price must be below current price'}), 400
    elif order_type == 'SELL_LIMIT' and target_price <= current_price:
        conn.close()
        return jsonify({'success': False, 'message': 'Sell limit price must be above current price'}), 400
    elif order_type == 'STOP_LOSS' and target_price >= current_price:
        conn.close()
        return jsonify({'success': False, 'message': 'Stop-loss price must be below current price'}), 400

    # For sell orders, check portfolio
    if order_type in ('SELL_LIMIT', 'STOP_LOSS'):
        c.execute("SELECT quantity FROM portfolio WHERE user_id = ? AND stock_symbol = ?",
                  (session['user_id'], stock_symbol))
        port = c.fetchone()
        if not port or port['quantity'] < quantity:
            conn.close()
            return jsonify({'success': False, 'message': 'Insufficient stocks in portfolio'}), 400

    c.execute("""INSERT INTO limit_orders (user_id, stock_symbol, order_type, quantity, target_price)
                 VALUES (?, ?, ?, ?, ?)""",
              (session['user_id'], stock_symbol, order_type, quantity, target_price))
    conn.commit()
    conn.close()

    type_label = order_type.replace('_', ' ').title()
    return jsonify({'success': True, 'message': f'{type_label} order placed for {quantity} shares of {stock_symbol} at Rs {target_price}'})

@app.route('/api/order/list')
def list_orders():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn = get_db()
    c = conn.cursor()
    c.execute("""SELECT lo.*, s.stock_name, s.current_price
                 FROM limit_orders lo
                 JOIN stocks s ON lo.stock_symbol = s.stock_symbol
                 WHERE lo.user_id = ?
                 ORDER BY lo.created_at DESC""", (session['user_id'],))
    orders = c.fetchall()
    conn.close()

    return jsonify([dict(o) for o in orders])

@app.route('/api/order/cancel', methods=['POST'])
def cancel_order():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json
    order_id = data.get('order_id')

    conn = get_db()
    c = conn.cursor()
    c.execute("UPDATE limit_orders SET status = 'CANCELLED' WHERE order_id = ? AND user_id = ? AND status = 'PENDING'",
              (order_id, session['user_id']))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': 'Order cancelled successfully'})


# ==================== Watchlist API Routes ====================
@app.route('/api/watchlist/add', methods=['POST'])
def add_to_watchlist():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json
    stock_symbol = data.get('stock_symbol')

    conn = get_db()
    c = conn.cursor()
    try:
        c.execute("INSERT INTO watchlist (user_id, stock_symbol) VALUES (?, ?)",
                  (session['user_id'], stock_symbol))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': f'{stock_symbol} added to watchlist'})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'success': False, 'message': 'Already in watchlist'}), 400

@app.route('/api/watchlist/remove', methods=['POST'])
def remove_from_watchlist():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json
    stock_symbol = data.get('stock_symbol')

    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM watchlist WHERE user_id = ? AND stock_symbol = ?",
              (session['user_id'], stock_symbol))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': f'{stock_symbol} removed from watchlist'})

@app.route('/api/watchlist')
def get_watchlist():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn = get_db()
    c = conn.cursor()
    c.execute("""SELECT w.*, s.stock_name, s.current_price, s.previous_price, s.day_high, s.day_low
                 FROM watchlist w
                 JOIN stocks s ON w.stock_symbol = s.stock_symbol
                 WHERE w.user_id = ?
                 ORDER BY w.added_at DESC""", (session['user_id'],))
    watchlist = c.fetchall()
    conn.close()

    result = []
    for item in watchlist:
        d = dict(item)
        prev = d.get('previous_price', d['current_price'])
        if prev and prev > 0:
            d['change_pct'] = round(((d['current_price'] - prev) / prev) * 100, 2)
        else:
            d['change_pct'] = 0
        result.append(d)

    return jsonify(result)


@app.route('/api/stock_history/<symbol>')
def get_stock_history(symbol):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    ysym = get_yahoo_symbol(symbol)
    try:
        ticker = yf.Ticker(ysym)
        hist = ticker.history(period="1d", interval="5m")
        if hist.empty: raise Exception("No data")
        
        labels = [idx.strftime('%H:%M') for idx in hist.index]
        prices = [round(p, 2) for p in hist['Close'].tolist()]
        return jsonify({'symbol': symbol, 'labels': labels, 'prices': prices})
    except:
        return _get_stock_history_simulated(symbol)

def _get_stock_history_simulated(symbol):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT current_price FROM stocks WHERE stock_symbol = ?", (symbol,))
    stock = c.fetchone()
    conn.close()
    
    if not stock:
        return jsonify({'error': 'Stock not found'}), 404
        
    current_price = stock['current_price']
    
    # Generate 30 data points representing "Live" history
    prices = [current_price]
    labels = []
    
    now = datetime.now()
    
    for i in range(29):
        # random variance
        prev_price = prices[0] / (1 + random.uniform(-0.005, 0.005))
        prices.insert(0, round(prev_price, 2))
    
    for i in range(30):
        t = now - timedelta(minutes=(29-i))
        labels.append(t.strftime('%H:%M'))
        
    return jsonify({
        'symbol': symbol,
        'labels': labels,
        'prices': prices
    })

@app.route('/api/stock_performance/<symbol>')
def get_stock_performance(symbol):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    ysym = get_yahoo_symbol(symbol)
    try:
        ticker = yf.Ticker(ysym)
        hist = ticker.history(period="6mo", interval="1mo")
        if hist.empty: raise Exception("No data")
        
        labels = [idx.strftime('%b') for idx in hist.index]
        volumes = hist['Volume'].tolist()
        return jsonify({'symbol': symbol, 'labels': labels, 'volumes': volumes})
    except:
        return _get_stock_performance_simulated(symbol)

def _get_stock_performance_simulated(symbol):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Generate mock monthly performance
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
    volumes = [random.randint(1000, 5000) for _ in range(6)]
    
    return jsonify({
        'symbol': symbol,
        'labels': months,
        'volumes': volumes
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
