import sqlite3
from werkzeug.security import generate_password_hash

# Create user account
conn = sqlite3.connect('stock_market.db')
c = conn.cursor()

# Insert user
c.execute('INSERT INTO users (username, password) VALUES (?, ?)', 
          ('rahul', generate_password_hash('rahul123')))
user_id = c.lastrowid

# Initialize wallet with 1 lakh rupees
c.execute('INSERT INTO wallet (user_id, virtual_balance) VALUES (?, ?)', 
          (user_id, 100000.00))

conn.commit()
conn.close()

print('Account created successfully!')
print('Username: rahul')
print('Password: rahul123')
print('Virtual Balance: Rs 1,00,000')
