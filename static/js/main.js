// ==================== Theme Toggle ====================
function initTheme() {
    const currentTheme = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', currentTheme);
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
}

// Initialize theme on page load
document.addEventListener('DOMContentLoaded', () => {
    initTheme();

    const themeToggle = document.querySelector('.theme-toggle');
    if (themeToggle) {
        themeToggle.addEventListener('click', toggleTheme);
    }
});

// ==================== Alert System ====================
function showAlert(message, type = 'success') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.innerHTML = `
        <span>${type === 'success' ? '✓' : '⚠'}</span>
        <span>${message}</span>
    `;

    const container = document.querySelector('.container');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);

        setTimeout(() => {
            alertDiv.style.animation = 'fadeOut 0.3s ease';
            setTimeout(() => alertDiv.remove(), 300);
        }, 5000);
    }
}

// ==================== Authentication ====================
async function handleAuth(event, isLogin) {
    event.preventDefault();

    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;

    if (!username || !password) {
        showAlert('Please fill in all fields', 'error');
        return;
    }

    const endpoint = isLogin ? '/login' : '/register';

    try {
        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ username, password })
        });

        const data = await response.json();

        if (data.success) {
            showAlert(data.message, 'success');
            if (isLogin) {
                setTimeout(() => {
                    window.location.href = '/dashboard';
                }, 1000);
            } else {
                setTimeout(() => {
                    window.location.href = '/login';
                }, 1500);
            }
        } else {
            showAlert(data.message, 'error');
        }
    } catch (error) {
        showAlert('An error occurred. Please try again.', 'error');
        console.error('Auth error:', error);
    }
}

// ==================== Dashboard Functions ====================
let stocksData = [];
let walletBalance = 0;

async function loadWalletBalance() {
    try {
        const response = await fetch('/api/wallet');
        const data = await response.json();
        walletBalance = data.balance;

        const balanceElement = document.getElementById('walletBalance');
        if (balanceElement) {
            balanceElement.textContent = `₹${formatNumber(walletBalance)}`;
        }
    } catch (error) {
        console.error('Error loading wallet:', error);
    }
}

async function loadStocks() {
    try {
        const response = await fetch('/api/stocks');
        stocksData = await response.json();
        displayStocks(stocksData);
        populateStockDropdowns();
    } catch (error) {
        console.error('Error loading stocks:', error);
    }
}

function displayStocks(stocks) {
    const tbody = document.getElementById('stocksTableBody');
    if (!tbody) return;

    tbody.innerHTML = stocks.map(stock => {
        const changePct = stock.change_pct || 0;
        const changeClass = changePct >= 0 ? 'price-positive' : 'price-negative';
        const changeSign = changePct >= 0 ? '+' : '';

        return `
        <tr>
            <td>
                <div class="stock-symbol">${stock.stock_symbol}</div>
                <div class="stock-name">${stock.stock_name}</div>
            </td>
            <td class="price-positive">₹${formatNumber(stock.current_price)}</td>
            <td class="${changeClass}" style="font-weight: 600;">${changeSign}${changePct.toFixed(2)}%</td>
            <td>
                <button class="btn btn-success btn-sm" onclick="openBuyModal('${stock.stock_symbol}', ${stock.current_price})">
                    Buy
                </button>
                <button class="btn btn-danger btn-sm" onclick="openSellModal('${stock.stock_symbol}', ${stock.current_price})">
                    Sell
                </button>
            </td>
        </tr>
    `}).join('');
}

function populateStockDropdowns() {
    const dropdowns = ['sipStock', 'limitStock', 'watchlistStock', 'activeStockSelect'];
    dropdowns.forEach(id => {
        const select = document.getElementById(id);
        if (select && stocksData.length > 0) {
            select.innerHTML = '<option value="">Select stock...</option>' +
                stocksData.map(s => `<option value="${s.stock_symbol}" data-price="${s.current_price}" data-high="${s.day_high || 0}" data-low="${s.day_low || 0}">${s.stock_symbol} - ${s.stock_name} (₹${formatNumber(s.current_price)})</option>`).join('');
        }
    });
}

function searchStocks() {
    const searchTerm = document.getElementById('stockSearch').value.toLowerCase();
    const filteredStocks = stocksData.filter(stock =>
        stock.stock_symbol.toLowerCase().includes(searchTerm) ||
        stock.stock_name.toLowerCase().includes(searchTerm)
    );
    displayStocks(filteredStocks);
}

// ==================== Modal Functions ====================
let currentModal = null;

function openBuyModal(symbol, price) {
    const modal = createTradingModal('Buy', symbol, price);
    document.body.appendChild(modal);
    currentModal = modal;
}

function openSellModal(symbol, price) {
    const modal = createTradingModal('Sell', symbol, price);
    document.body.appendChild(modal);
    currentModal = modal;
}

function createTradingModal(type, symbol, price) {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.innerHTML = `
        <div class="modal">
            <div class="modal-header">
                <h2 class="modal-title">${type} ${symbol}</h2>
                <button class="modal-close" onclick="closeModal()">×</button>
            </div>
            <div class="modal-body">
                <div class="form-group">
                    <label class="form-label">Current Price</label>
                    <div class="price-positive" style="font-size: 1.5rem; font-weight: 700;">
                        ₹${formatNumber(price)}
                    </div>
                </div>
                <div class="form-group">
                    <label class="form-label" for="quantity">Quantity</label>
                    <input 
                        type="number" 
                        class="form-input" 
                        id="tradeQuantity" 
                        min="1" 
                        value="1"
                        onchange="updateTotal('${type}', ${price})"
                        oninput="updateTotal('${type}', ${price})"
                    >
                </div>
                <div class="form-group">
                    <label class="form-label">Total Amount</label>
                    <div id="totalAmount" class="price-positive" style="font-size: 1.5rem; font-weight: 700;">
                        ₹${formatNumber(price)}
                    </div>
                </div>
                <div class="form-group">
                    <label class="form-label">Wallet Balance</label>
                    <div style="font-size: 1.2rem; font-weight: 600; color: var(--text-secondary);">
                        ₹${formatNumber(walletBalance)}
                    </div>
                </div>
                <div style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 1rem; padding: 0.5rem; background: var(--bg-glass); border-radius: 8px;">
                    Order Type: <strong>Market Order</strong> • Executes immediately at current price
                </div>
                <button 
                    class="btn ${type === 'Buy' ? 'btn-success' : 'btn-danger'}" 
                    style="width: 100%;"
                    onclick="executeTrade('${type}', '${symbol}', ${price})"
                >
                    Confirm ${type}
                </button>
            </div>
        </div>
    `;

    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) closeModal();
    });

    return overlay;
}

function updateTotal(type, price) {
    const quantity = document.getElementById('tradeQuantity').value;
    const total = price * quantity;
    document.getElementById('totalAmount').textContent = `₹${formatNumber(total)}`;
}

function closeModal() {
    if (currentModal) {
        currentModal.remove();
        currentModal = null;
    }
}

async function executeTrade(type, symbol, price) {
    const quantity = document.getElementById('tradeQuantity').value;

    if (quantity <= 0) {
        showAlert('Please enter a valid quantity', 'error');
        return;
    }

    const endpoint = type === 'Buy' ? '/api/buy' : '/api/sell';

    try {
        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                stock_symbol: symbol,
                quantity: parseInt(quantity)
            })
        });

        const data = await response.json();

        if (data.success) {
            showAlert(data.message, 'success');
            closeModal();
            loadWalletBalance();
            loadStocks();
        } else {
            showAlert(data.message, 'error');
        }
    } catch (error) {
        showAlert('Transaction failed. Please try again.', 'error');
        console.error('Trade error:', error);
    }
}

// ==================== Portfolio Functions ====================
async function loadPortfolio() {
    try {
        const response = await fetch('/api/portfolio');
        const portfolio = await response.json();
        displayPortfolio(portfolio);
        updatePortfolioStats(portfolio);
        populatePortfolioDropdown(portfolio);
    } catch (error) {
        console.error('Error loading portfolio:', error);
    }
}

function populatePortfolioDropdown(portfolio) {
    const select = document.getElementById('slStock');
    if (select) {
        select.innerHTML = '<option value="">Select from portfolio...</option>' +
            portfolio.map(p => `<option value="${p.stock_symbol}" data-qty="${p.quantity}" data-price="${p.current_price}">${p.stock_symbol} - ${p.stock_name} (${p.quantity} shares @ ₹${formatNumber(p.current_price)})</option>`).join('');
    }
}

function displayPortfolio(portfolio) {
    const tbody = document.getElementById('portfolioTableBody');
    if (!tbody) return;

    if (portfolio.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="text-center" style="padding: 3rem;">
                    <div style="font-size: 1.2rem; color: var(--text-muted);">
                        No stocks in portfolio yet. Start trading to build your portfolio!
                    </div>
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = portfolio.map(item => {
        const profitLossClass = item.profit_loss >= 0 ? 'price-positive' : 'price-negative';
        const profitLossSign = item.profit_loss >= 0 ? '+' : '';

        return `
            <tr>
                <td>
                    <div class="stock-symbol">${item.stock_symbol}</div>
                    <div class="stock-name">${item.stock_name}</div>
                </td>
                <td>${item.quantity}</td>
                <td>₹${formatNumber(item.invested_amount)}</td>
                <td class="price-positive">₹${formatNumber(item.current_price)}</td>
                <td>₹${formatNumber(item.current_value)}</td>
                <td class="${profitLossClass}">
                    ${profitLossSign}₹${formatNumber(Math.abs(item.profit_loss))}
                    <div style="font-size: 0.875rem;">
                        (${profitLossSign}${item.profit_loss_pct.toFixed(2)}%)
                    </div>
                </td>
                <td>
                    <button class="btn btn-danger btn-sm" onclick="openSellModal('${item.stock_symbol}', ${item.current_price})">
                        Sell
                    </button>
                </td>
            </tr>
        `;
    }).join('');
}

function updatePortfolioStats(portfolio) {
    let totalInvested = 0;
    let totalCurrent = 0;

    portfolio.forEach(item => {
        totalInvested += item.invested_amount;
        totalCurrent += item.current_value;
    });

    const totalProfitLoss = totalCurrent - totalInvested;
    const totalProfitLossPct = totalInvested > 0 ? ((totalProfitLoss / totalInvested) * 100) : 0;

    const totalInvestedEl = document.getElementById('totalInvested');
    const totalCurrentEl = document.getElementById('totalCurrentValue');
    const totalProfitLossEl = document.getElementById('totalProfitLoss');

    if (totalInvestedEl) totalInvestedEl.textContent = `₹${formatNumber(totalInvested)}`;
    if (totalCurrentEl) totalCurrentEl.textContent = `₹${formatNumber(totalCurrent)}`;

    if (totalProfitLossEl) {
        const sign = totalProfitLoss >= 0 ? '+' : '';
        const className = totalProfitLoss >= 0 ? 'price-positive' : 'price-negative';
        totalProfitLossEl.className = `stat-value ${className}`;
        totalProfitLossEl.innerHTML = `
            ${sign}₹${formatNumber(Math.abs(totalProfitLoss))}
            <div style="font-size: 1rem;">(${sign}${totalProfitLossPct.toFixed(2)}%)</div>
        `;
    }
}

// ==================== Transactions Functions ====================
async function loadTransactions() {
    try {
        const response = await fetch('/api/transactions');
        const transactions = await response.json();
        displayTransactions(transactions);
    } catch (error) {
        console.error('Error loading transactions:', error);
    }
}

function displayTransactions(transactions) {
    const tbody = document.getElementById('transactionsTableBody');
    if (!tbody) return;

    if (transactions.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="text-center" style="padding: 3rem;">
                    <div style="font-size: 1.2rem; color: var(--text-muted);">
                        No transactions yet. Start trading to see your history!
                    </div>
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = transactions.map(txn => {
        const typeClass = txn.transaction_type === 'BUY' ? 'price-positive' : 'price-negative';
        const date = new Date(txn.date_time);
        const orderType = txn.order_type || 'MARKET';

        return `
            <tr>
                <td>${formatDate(date)}</td>
                <td>
                    <div class="stock-symbol">${txn.stock_symbol}</div>
                    <div class="stock-name">${txn.stock_name}</div>
                </td>
                <td>
                    <span class="${typeClass}" style="font-weight: 600;">
                        ${txn.transaction_type}
                    </span>
                </td>
                <td>
                    <span style="font-size: 0.7rem; padding: 0.15rem 0.5rem; border-radius: 50px; background: var(--bg-tertiary); color: var(--text-muted); font-weight: 600;">
                        ${orderType}
                    </span>
                </td>
                <td>${txn.quantity}</td>
                <td>₹${formatNumber(txn.price)}</td>
                <td class="${typeClass}">₹${formatNumber(txn.total_amount)}</td>
            </tr>
        `;
    }).join('');
}


// ==================== SIP Functions ====================
async function createSIP(event) {
    event.preventDefault();

    const stock_symbol = document.getElementById('sipStock').value;
    const sip_amount = document.getElementById('sipAmount').value;
    const frequency = document.getElementById('sipFrequency').value;

    if (!stock_symbol) {
        showAlert('Please select a stock', 'error');
        return;
    }

    try {
        const response = await fetch('/api/sip/create', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ stock_symbol, sip_amount: parseFloat(sip_amount), frequency })
        });
        const data = await response.json();
        if (data.success) {
            showAlert(data.message, 'success');
            loadSIPs();
            loadWalletBalance();
        } else {
            showAlert(data.message, 'error');
        }
    } catch (error) {
        showAlert('Failed to create SIP', 'error');
    }
}

async function loadSIPs() {
    try {
        const response = await fetch('/api/sip/list');
        const sips = await response.json();
        displaySIPs(sips);
        updateSIPStats(sips);
    } catch (error) {
        console.error('Error loading SIPs:', error);
    }
}

function displaySIPs(sips) {
    const tbody = document.getElementById('sipTableBody');
    if (!tbody) return;

    if (sips.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="9" class="text-center" style="padding: 3rem;">
                    <div style="font-size: 1.2rem; color: var(--text-muted);">
                        No SIP plans yet. Create your first SIP to start investing automatically!
                    </div>
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = sips.map(sip => {
        const returnsClass = sip.returns >= 0 ? 'price-positive' : 'price-negative';
        const returnsSign = sip.returns >= 0 ? '+' : '';
        const statusClass = sip.status === 'ACTIVE' ? 'badge-executed' : 'badge-cancelled';

        return `
            <tr>
                <td>
                    <div class="stock-symbol">${sip.stock_symbol}</div>
                    <div class="stock-name">${sip.stock_name}</div>
                </td>
                <td>₹${formatNumber(sip.sip_amount)}</td>
                <td>${sip.frequency}</td>
                <td>${sip.installments_done}</td>
                <td>₹${formatNumber(sip.total_invested)}</td>
                <td>₹${formatNumber(sip.current_value)}</td>
                <td class="${returnsClass}">
                    ${returnsSign}₹${formatNumber(Math.abs(sip.returns))}
                    <div style="font-size: 0.75rem;">(${returnsSign}${sip.returns_pct.toFixed(2)}%)</div>
                </td>
                <td><span class="badge ${statusClass}">${sip.status}</span></td>
                <td>
                    ${sip.status === 'ACTIVE' ? `
                        <button class="btn btn-danger btn-sm" onclick="cancelSIP(${sip.sip_id})">
                            Cancel
                        </button>
                    ` : '-'}
                </td>
            </tr>
        `;
    }).join('');
}

function updateSIPStats(sips) {
    const activeSips = sips.filter(s => s.status === 'ACTIVE');
    const totalInvested = sips.reduce((sum, s) => sum + s.total_invested, 0);
    const totalValue = sips.reduce((sum, s) => sum + s.current_value, 0);
    const totalReturns = totalValue - totalInvested;

    const countEl = document.getElementById('activeSipCount');
    const investedEl = document.getElementById('totalSipInvested');
    const valueEl = document.getElementById('totalSipValue');
    const returnsEl = document.getElementById('totalSipReturns');

    if (countEl) countEl.textContent = activeSips.length;
    if (investedEl) investedEl.textContent = `₹${formatNumber(totalInvested)}`;
    if (valueEl) valueEl.textContent = `₹${formatNumber(totalValue)}`;
    if (returnsEl) {
        const sign = totalReturns >= 0 ? '+' : '';
        const cls = totalReturns >= 0 ? 'price-positive' : 'price-negative';
        returnsEl.className = `stat-value ${cls}`;
        returnsEl.textContent = `${sign}₹${formatNumber(Math.abs(totalReturns))}`;
    }
}

async function cancelSIP(sipId) {
    if (!confirm('Are you sure you want to cancel this SIP?')) return;

    try {
        const response = await fetch('/api/sip/cancel', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ sip_id: sipId })
        });
        const data = await response.json();
        if (data.success) {
            showAlert(data.message, 'success');
            loadSIPs();
        } else {
            showAlert(data.message, 'error');
        }
    } catch (error) {
        showAlert('Failed to cancel SIP', 'error');
    }
}


// ==================== Trading / Limit Orders ====================
function switchTab(tabName) {
    // Hide all panels
    document.querySelectorAll('.tab-panel').forEach(p => p.style.display = 'none');
    // Show selected
    const panel = document.getElementById(`panel-${tabName}`);
    if (panel) panel.style.display = 'block';

    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.className = 'btn btn-outline tab-btn';
    });
    const activeBtn = document.getElementById(`tab-${tabName}`);
    if (activeBtn) activeBtn.className = 'btn btn-primary tab-btn active-tab';

    // Load data for the tab
    if (tabName === 'watchlist') loadWatchlist();
}

function updateLimitPrice() {
    const select = document.getElementById('limitStock');
    const option = select.options[select.selectedIndex];
    const infoDiv = document.getElementById('limitPriceInfo');

    if (option && option.value) {
        const price = option.getAttribute('data-price');
        const high = option.getAttribute('data-high');
        const low = option.getAttribute('data-low');

        document.getElementById('currentPriceDisplay').textContent = `₹${formatNumber(parseFloat(price))}`;
        document.getElementById('dayHighDisplay').textContent = `₹${formatNumber(parseFloat(high))}`;
        document.getElementById('dayLowDisplay').textContent = `₹${formatNumber(parseFloat(low))}`;
        infoDiv.style.display = 'block';
    } else {
        infoDiv.style.display = 'none';
    }
}

async function placeLimitOrder(event) {
    event.preventDefault();

    const stock_symbol = document.getElementById('limitStock').value;
    const order_type = document.getElementById('limitType').value;
    const quantity = document.getElementById('limitQty').value;
    const target_price = document.getElementById('limitPrice').value;

    if (!stock_symbol) {
        showAlert('Please select a stock', 'error');
        return;
    }

    try {
        const response = await fetch('/api/order/limit', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ stock_symbol, order_type, quantity: parseInt(quantity), target_price: parseFloat(target_price) })
        });
        const data = await response.json();
        if (data.success) {
            showAlert(data.message, 'success');
            loadOrders();
            document.getElementById('limitOrderForm').reset();
        } else {
            showAlert(data.message, 'error');
        }
    } catch (error) {
        showAlert('Failed to place order', 'error');
    }
}

async function placeStopLoss(event) {
    event.preventDefault();

    const stock_symbol = document.getElementById('slStock').value;
    const quantity = document.getElementById('slQty').value;
    const target_price = document.getElementById('slPrice').value;

    if (!stock_symbol) {
        showAlert('Please select a stock from your portfolio', 'error');
        return;
    }

    try {
        const response = await fetch('/api/order/limit', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ stock_symbol, order_type: 'STOP_LOSS', quantity: parseInt(quantity), target_price: parseFloat(target_price) })
        });
        const data = await response.json();
        if (data.success) {
            showAlert(data.message, 'success');
            loadOrders();
            document.getElementById('stopLossForm').reset();
        } else {
            showAlert(data.message, 'error');
        }
    } catch (error) {
        showAlert('Failed to set stop-loss', 'error');
    }
}

async function loadOrders() {
    try {
        const response = await fetch('/api/order/list');
        const orders = await response.json();
        displayOrders(orders);
    } catch (error) {
        console.error('Error loading orders:', error);
    }
}

function displayOrders(orders) {
    const tbody = document.getElementById('ordersTableBody');
    if (!tbody) return;

    if (orders.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="8" class="text-center" style="padding: 3rem;">
                    <div style="font-size: 1.2rem; color: var(--text-muted);">
                        No orders placed yet. Use the forms above to place limit orders or stop-losses.
                    </div>
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = orders.map(order => {
        const typeLabel = order.order_type.replace('_', ' ');
        const typeClass = order.order_type === 'BUY_LIMIT' ? 'price-positive' : 'price-negative';
        const statusClass = `badge-${order.status.toLowerCase()}`;
        const date = new Date(order.created_at);

        return `
            <tr>
                <td>
                    <div class="stock-symbol">${order.stock_symbol}</div>
                    <div class="stock-name">${order.stock_name}</div>
                </td>
                <td><span class="${typeClass}" style="font-weight: 600;">${typeLabel}</span></td>
                <td>${order.quantity}</td>
                <td>₹${formatNumber(order.target_price)}</td>
                <td>₹${formatNumber(order.current_price)}</td>
                <td><span class="badge ${statusClass}">${order.status}</span></td>
                <td style="font-size: 0.875rem; color: var(--text-muted);">${formatDate(date)}</td>
                <td>
                    ${order.status === 'PENDING' ? `
                        <button class="btn btn-danger btn-sm" onclick="cancelOrder(${order.order_id})">
                            Cancel
                        </button>
                    ` : '-'}
                </td>
            </tr>
        `;
    }).join('');
}

async function cancelOrder(orderId) {
    if (!confirm('Cancel this order?')) return;

    try {
        const response = await fetch('/api/order/cancel', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ order_id: orderId })
        });
        const data = await response.json();
        if (data.success) {
            showAlert(data.message, 'success');
            loadOrders();
        } else {
            showAlert(data.message, 'error');
        }
    } catch (error) {
        showAlert('Failed to cancel order', 'error');
    }
}


// ==================== Watchlist Functions ====================
async function addToWatchlist() {
    const stock_symbol = document.getElementById('watchlistStock').value;
    if (!stock_symbol) {
        showAlert('Please select a stock', 'error');
        return;
    }

    try {
        const response = await fetch('/api/watchlist/add', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ stock_symbol })
        });
        const data = await response.json();
        if (data.success) {
            showAlert(data.message, 'success');
            loadWatchlist();
        } else {
            showAlert(data.message, 'error');
        }
    } catch (error) {
        showAlert('Failed to add to watchlist', 'error');
    }
}

async function loadWatchlist() {
    try {
        const response = await fetch('/api/watchlist');
        const watchlist = await response.json();
        displayWatchlist(watchlist);
    } catch (error) {
        console.error('Error loading watchlist:', error);
    }
}

function displayWatchlist(watchlist) {
    const tbody = document.getElementById('watchlistTableBody');
    if (!tbody) return;

    if (watchlist.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="6" class="text-center" style="padding: 2rem; color: var(--text-muted);">
                    Your watchlist is empty. Add stocks to track them here.
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = watchlist.map(item => {
        const changePct = item.change_pct || 0;
        const changeClass = changePct >= 0 ? 'price-positive' : 'price-negative';
        const changeSign = changePct >= 0 ? '+' : '';

        return `
            <tr>
                <td>
                    <div class="stock-symbol">${item.stock_symbol}</div>
                    <div class="stock-name">${item.stock_name}</div>
                </td>
                <td style="font-weight: 700;">₹${formatNumber(item.current_price)}</td>
                <td class="${changeClass}" style="font-weight: 600;">${changeSign}${changePct.toFixed(2)}%</td>
                <td class="price-positive">₹${formatNumber(item.day_high || 0)}</td>
                <td class="price-negative">₹${formatNumber(item.day_low || 0)}</td>
                <td>
                    <button class="btn btn-success btn-sm" onclick="openBuyModal('${item.stock_symbol}', ${item.current_price})">Buy</button>
                    <button class="btn btn-danger btn-sm" style="margin-left: 0.25rem;" onclick="removeFromWatchlist('${item.stock_symbol}')">✕</button>
                </td>
            </tr>
        `;
    }).join('');
}

async function removeFromWatchlist(symbol) {
    try {
        const response = await fetch('/api/watchlist/remove', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ stock_symbol: symbol })
        });
        const data = await response.json();
        if (data.success) {
            showAlert(data.message, 'success');
            loadWatchlist();
        }
    } catch (error) {
        showAlert('Failed to remove from watchlist', 'error');
    }
}


// ==================== Utility Functions ====================
function formatNumber(num) {
    return new Intl.NumberFormat('en-IN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(num);
}

function formatDate(date) {
    return new Intl.DateTimeFormat('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    }).format(date);
}

// ==================== Auto Refresh ====================
function startAutoRefresh() {
    setInterval(() => {
        if (document.getElementById('stocksTableBody')) {
            loadStocks();
        }
        if (document.getElementById('portfolioTableBody')) {
            loadPortfolio();
        }
        if (document.getElementById('ordersTableBody')) {
            loadOrders();
        }
    }, 10000);
}

// ==================== Page-specific Initializations ====================
document.addEventListener('DOMContentLoaded', () => {
    // Dashboard page
    if (document.getElementById('stocksTableBody')) {
        loadWalletBalance();
        loadStocks();
        startAutoRefresh();

        const searchInput = document.getElementById('stockSearch');
        if (searchInput) {
            searchInput.addEventListener('input', searchStocks);
        }
    }

    // Portfolio page
    if (document.getElementById('portfolioTableBody')) {
        loadWalletBalance();
        loadPortfolio();
        startAutoRefresh();
    }

    // Transactions page
    if (document.getElementById('transactionsTableBody')) {
        loadTransactions();
    }

    // SIP page
    if (document.getElementById('sipTableBody')) {
        loadWalletBalance();
        loadStocks();
        loadSIPs();
    }

    // Trading page
    if (document.getElementById('ordersTableBody')) {
        loadWalletBalance();
        loadStocks();
        loadOrders();
        loadPortfolio();
        startAutoRefresh();
    }
});

// ==================== Add smooth scroll ====================
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// ==================== Trading Dashboard & Charts ====================
let lineChartInstance = null;
let barChartInstance = null;

async function initDashboardCharts() {
    // 1. Initial Load
    await loadWalletBalance();

    // 2. Load Stocks for dropdown
    await loadStocks();

    // 3. Load Order History (reusing displayOrders from Limit Order section but targeting new table)
    await loadOrders();

    // 4. Initialize empty charts or placeholder
    const lineCtx = document.getElementById('lineChart');
    if (lineCtx) {
        lineChartInstance = new Chart(lineCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Price (₹)',
                    data: [],
                    borderColor: '#00c851',
                    backgroundColor: 'rgba(0, 200, 81, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: { grid: { display: false } },
                    y: { grid: { color: 'rgba(0,0,0,0.05)' } }
                }
            }
        });
    }

    const barCtx = document.getElementById('barChart');
    if (barCtx) {
        barChartInstance = new Chart(barCtx, {
            type: 'bar',
            data: {
                labels: [],
                datasets: [{
                    label: 'Volume',
                    data: [],
                    backgroundColor: '#33b5e5',
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: { grid: { display: false } },
                    y: { grid: { display: false } }
                }
            }
        });
    }

    // Auto-select first stock if available
    const select = document.getElementById('activeStockSelect');
    if (select && select.options.length > 1) {
        select.selectedIndex = 1; // Skip "Select stock..."
        updateDashboard();
    }
}

async function updateDashboard() {
    const select = document.getElementById('activeStockSelect');
    const symbol = select.value;

    if (!symbol) return;

    // Update Info Card
    const option = select.options[select.selectedIndex];
    const price = parseFloat(option.getAttribute('data-price'));
    const high = parseFloat(option.getAttribute('data-high'));
    const low = parseFloat(option.getAttribute('data-low'));

    document.getElementById('infoSymbol').textContent = symbol;
    document.getElementById('infoPrice').textContent = `₹${formatNumber(price)}`;
    document.getElementById('infoHigh').textContent = `₹${formatNumber(high)}`;
    document.getElementById('infoLow').textContent = `₹${formatNumber(low)}`;

    // Sync Limit Order Stock Select
    const limitSelect = document.getElementById('limitStock');
    if (limitSelect) {
        limitSelect.value = symbol;
        updateLimitPrice(); // Update limit tab info
    }

    // Fetch Chart Data
    fetchLineChartData(symbol);
    fetchBarChartData(symbol);
}

async function fetchLineChartData(symbol) {
    try {
        const response = await fetch(`/api/stock_history/${symbol}`);
        const data = await response.json();

        if (lineChartInstance) {
            lineChartInstance.data.labels = data.labels;
            lineChartInstance.data.datasets[0].data = data.prices;
            lineChartInstance.update();
        }
    } catch (e) { console.error(e); }
}

async function fetchBarChartData(symbol) {
    try {
        const response = await fetch(`/api/stock_performance/${symbol}`);
        const data = await response.json();

        if (barChartInstance) {
            barChartInstance.data.labels = data.labels;
            barChartInstance.data.datasets[0].data = data.volumes;
            barChartInstance.update();
        }
    } catch (e) { console.error(e); }
}
