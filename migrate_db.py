import sqlite3

def migrate():
    print("Migrating database...")
    conn = sqlite3.connect('stock_market.db')
    c = conn.cursor()

    # Get list of tables
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in c.fetchall()]

    # 1. Update stocks table
    if 'stocks' in tables:
        print("Checking stocks table...")
        c.execute("PRAGMA table_info(stocks)")
        columns = [row[1] for row in c.fetchall()]
        
        if 'previous_price' not in columns:
            print("Adding previous_price to stocks...")
            c.execute("ALTER TABLE stocks ADD COLUMN previous_price REAL DEFAULT 0")
            c.execute("UPDATE stocks SET previous_price = current_price")
            
        if 'day_high' not in columns:
            print("Adding day_high to stocks...")
            c.execute("ALTER TABLE stocks ADD COLUMN day_high REAL DEFAULT 0")
            c.execute("UPDATE stocks SET day_high = current_price * 1.02") # simulated
            
        if 'day_low' not in columns:
            print("Adding day_low to stocks...")
            c.execute("ALTER TABLE stocks ADD COLUMN day_low REAL DEFAULT 0")
            c.execute("UPDATE stocks SET day_low = current_price * 0.98") # simulated

    # 2. Update transactions table
    if 'transactions' in tables:
        print("Checking transactions table...")
        c.execute("PRAGMA table_info(transactions)")
        columns = [row[1] for row in c.fetchall()]
        
        if 'order_type' not in columns:
            print("Adding order_type to transactions...")
            c.execute("ALTER TABLE transactions ADD COLUMN order_type TEXT DEFAULT 'MARKET'")

    # 3. Create new tables if they don't exist (SIP, Limit Orders, Watchlist)
    # The app.py init_db() handles creation if not exists, but we can double check or trigger it.
    # Actually, app.py's init_db will handle new tables fine.
    
    conn.commit()
    conn.close()
    print("Migration completed successfully!")

if __name__ == "__main__":
    migrate()
