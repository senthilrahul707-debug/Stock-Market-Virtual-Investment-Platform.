# Stock Market Virtual Investment Platform

A comprehensive virtual stock trading platform that allows users to learn stock market trading using virtual money (₹1,00,000) with simulated real-time stock prices.

## 🎯 Project Overview

This platform provides a **risk-free learning environment** for beginners to understand stock market investment concepts. Users can practice trading strategies, track portfolios, and analyze performance without any financial risk.

## ✨ Features

### Core Functionality
- **User Authentication**: Secure registration and login system with password encryption
- **Virtual Wallet**: Each user starts with ₹1,00,000 virtual money
- **Stock Trading**: Buy and sell 20+ popular stocks (Indian & International)
- **Real-time Prices**: Simulated market movement with dynamic price updates
- **Portfolio Management**: Track holdings, quantities, and investments
- **Profit/Loss Calculation**: Real-time P/L tracking with percentage changes
- **Transaction History**: Complete record of all buy/sell orders
- **Dark/Light Mode**: Beautiful theme toggle for comfortable viewing

### User Interface
- Modern, responsive design with glassmorphism effects
- Smooth animations and micro-interactions
- Real-time data updates every 10 seconds
- Mobile-friendly responsive layout
- Color-coded profit/loss indicators
- Search and filter functionality

## 🛠️ Technology Stack

### Frontend
- **HTML5**: Semantic markup with SEO best practices
- **CSS3**: Modern design with custom properties, gradients, and animations
- **JavaScript**: Vanilla JS for dynamic interactions and API calls
- **Google Fonts**: Inter font family for premium typography

### Backend
- **Python 3**: Core programming language
- **Flask**: Lightweight web framework
- **SQLite**: Database for data storage
- **Werkzeug**: Password hashing and security

### Database Schema
1. **Users Table**: user_id, username, password, created_at
2. **Wallet Table**: user_id, virtual_balance
3. **Stocks Table**: stock_id, stock_symbol, stock_name, current_price, last_updated
4. **Transactions Table**: transaction_id, user_id, stock_symbol, transaction_type, quantity, price, total_amount, date_time
5. **Portfolio Table**: portfolio_id, user_id, stock_symbol, quantity, invested_amount

## 📦 Installation & Setup

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Installation Steps

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Application**
   ```bash
   python app.py
   ```

3. **Access the Platform**
   - Open your browser and navigate to: `http://localhost:5000`
   - Register a new account to get started

## 🎮 How to Use

### Getting Started
1. **Register**: Create a free account with username and password
2. **Login**: Access your trading dashboard
3. **Receive Virtual Money**: Get ₹1,00,000 automatically in your wallet

### Trading
1. **Dashboard**: Browse available stocks with live prices
2. **Search**: Use the search bar to find specific stocks
3. **Buy**: Click "Buy" button, enter quantity, and confirm
4. **Sell**: Click "Sell" button on owned stocks, enter quantity, and confirm

### Monitoring
1. **Portfolio**: View all holdings with current values and P/L
2. **Transactions**: Review complete trading history
3. **Balance**: Track wallet balance in real-time

## 📊 Available Stocks

### International Stocks
- AAPL (Apple Inc.)
- GOOGL (Alphabet Inc.)
- MSFT (Microsoft Corp.)
- AMZN (Amazon.com Inc.)
- TSLA (Tesla Inc.)
- META (Meta Platforms)
- NVDA (NVIDIA Corp.)
- NFLX (Netflix Inc.)
- AMD (Advanced Micro Devices)
- INTC (Intel Corp.)
- ORCL (Oracle Corp.)
- IBM (IBM Corp.)

### Indian Stocks
- RELIANCE (Reliance Industries)
- TCS (Tata Consultancy Services)
- INFY (Infosys Ltd.)
- HDFCBANK (HDFC Bank)
- ICICIBANK (ICICI Bank)
- WIPRO (Wipro Ltd.)
- BHARTIARTL (Bharti Airtel)
- SBIN (State Bank of India)

## 🔐 Security Features

- Password hashing using Werkzeug's security functions
- Session-based authentication
- Input validation on all forms
- SQL injection prevention with parameterized queries
- Secure session management with secret keys

## 🚀 Advanced Features (Implemented)

✅ Real-time price updates with simulated market movement  
✅ Comprehensive profit/loss tracking  
✅ Search and filter functionality  
✅ Dark/Light mode theme toggle  
✅ Responsive mobile design  
✅ Transaction history with timestamps  
✅ Portfolio performance analytics  

## 🎓 Educational Value

### Learning Outcomes
- Understand stock market mechanics
- Practice risk-free trading strategies
- Learn portfolio diversification
- Analyze profit/loss patterns
- Develop investment confidence

### Target Audience
- Students learning about finance
- Beginners exploring stock markets
- Anyone wanting to understand trading without risk

## 📱 Responsive Design

The platform is fully responsive and works seamlessly on:
- Desktop computers (1920px+)
- Laptops (1366px+)
- Tablets (768px+)
- Mobile phones (320px+)

## 🎨 Design Highlights

- **Glassmorphism**: Modern frosted glass effect on cards
- **Gradient Backgrounds**: Vibrant color schemes
- **Smooth Animations**: Fade-in, slide-in, and pulse effects
- **Dark Mode**: Eye-friendly dark theme option
- **Premium Typography**: Inter font for professional look

## 🤝 Project Expo Explanation

### English
This project is a **Stock Market Virtual Investment Platform** that allows users to practice stock trading using virtual money and simulated market data. It helps beginners learn investment strategies without financial risk. Users can buy and sell stocks, track their portfolio, monitor profit and loss, and view complete transaction history - all in a beautiful, user-friendly interface.

### Tamil (தமிழ்)
இந்த project ஒரு **Stock Market Virtual Investment Platform** ஆகும். இது beginners-க்கு stock market-ஐ practice செய்ய உதவுகிறது. Real stock prices-ஐ போன்ற simulated data-வை use பண்ணி fake money (₹1,00,000) மூலம் buy & sell செய்து learning செய்யலாம். எந்த financial risk-ம் இல்லாமல் trading-ஐ புரிந்துகொள்ள முடியும்.

## ✅ Project Highlights

✔ **Real-world Application**: Simulates actual stock trading  
✔ **Risk-free Learning**: No real money involved  
✔ **Beginner-friendly**: Easy to understand interface  
✔ **Comprehensive Features**: All essential trading functions  
✔ **Modern Design**: Premium UI/UX experience  
✔ **Scalable**: Can be extended with more features  
✔ **Secure**: Password encryption and session management  
✔ **Built with Antigravity AI**: Showcasing AI-powered development  

## 🔮 Future Enhancement Ideas

### Level 1 (Basic)
- Leaderboard of top virtual investors
- Profit/Loss charts and graphs
- Stock price history visualization
- Email notifications for transactions

### Level 2 (Intermediate)
- AI-based stock suggestions
- News integration for market simulation
- Risk analysis score for users
- Watchlist functionality
- Multiple portfolios support

### Level 3 (Advanced)
- Multiplayer trading competitions
- Mobile app version (React Native)
- Daily trading challenges with rewards
- Social features (follow traders, share strategies)
- Advanced analytics dashboard
- Real-time stock news integration
- Trading bots/automation

## 📄 License

This project is created for educational purposes. Feel free to use and modify for learning.

## 👨‍💻 Developer

Built with **Antigravity AI** - Demonstrating the power of AI-assisted development.

## 🙏 Acknowledgments

- Stock price data is simulated for educational purposes
- Design inspired by modern fintech applications
- Built with Flask framework and vanilla JavaScript

---

**Note**: This is a virtual trading platform for educational purposes only. No real money is involved, and stock prices are simulated.
