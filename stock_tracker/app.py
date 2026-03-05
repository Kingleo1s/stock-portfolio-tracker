from flask import Flask, render_template, request, redirect
from models import db, Stock, Wallet, Transaction
import yfinance as yf
import requests

app = Flask(__name__)

# ----------------------------
# Database configuration
# ----------------------------
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


# ----------------------------
# Helper: Get wallet
# ----------------------------
def get_wallet():
    wallet = Wallet.query.first()

    if not wallet:
        wallet = Wallet(balance=0, currency="NGN")
        db.session.add(wallet)
        db.session.commit()

    return wallet


# ----------------------------
# Get stock price
# ----------------------------
def get_live_price(symbol):
    try:
        stock = yf.Ticker(symbol)
        return stock.info.get("regularMarketPrice", 0)
    except Exception:
        return 0


# ----------------------------
# Currency conversion
# ----------------------------
def convert_currency(amount, from_currency, to_currency):

    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{from_currency}"
        data = requests.get(url).json()

        rate = data["rates"].get(to_currency)

        return amount * rate if rate else 0
    except:
        return 0


# ----------------------------
# Nigerian Stocks
# ----------------------------
nigerian_stocks = [
    "MTNN.LG",
    "GTCO.LG",
    "DANGCEM.LG",
    "SEPLAT.LG",
    "ZENITHBANK.LG"
]


# ----------------------------
# Home Dashboard
# ----------------------------
@app.route("/")
def home():

    wallet = get_wallet()
    stocks = Stock.query.all()

    portfolio = []
    total_value = 0
    total_invested = 0

    best_stock = None
    worst_stock = None

    converted_usd = convert_currency(wallet.balance, wallet.currency, "USD")

    for stock in stocks:

        current_price = get_live_price(stock.symbol)

        invested = stock.buy_price * stock.shares
        value = current_price * stock.shares
        profit = value - invested

        total_value += value
        total_invested += invested

        if not best_stock or profit > best_stock["profit"]:
            best_stock = {"symbol": stock.symbol, "profit": profit}

        if not worst_stock or profit < worst_stock["profit"]:
            worst_stock = {"symbol": stock.symbol, "profit": profit}

        portfolio.append({
            "id": stock.id,
            "symbol": stock.symbol,
            "shares": stock.shares,
            "buy_price": stock.buy_price,
            "current_price": current_price,
            "profit": round(profit, 2)
        })

    total_profit = total_value - total_invested

    return render_template(
        "portfolio.html",
        portfolio=portfolio,
        wallet=wallet,
        converted_usd=round(converted_usd, 2),
        total_value=round(total_value, 2),
        total_invested=round(total_invested, 2),
        total_profit=round(total_profit, 2),
        best_stock=best_stock,
        worst_stock=worst_stock
    )


# ----------------------------
# Market Page
# ----------------------------
@app.route("/market")
def market():

    us_stocks = [
        "AAPL", "TSLA", "MSFT", "NVDA", "AMZN",
        "GOOGL", "META", "NFLX", "AMD", "INTC"
    ]

    symbols = us_stocks + nigerian_stocks

    market_data = []

    for symbol in symbols:

        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info

            price = info.get("regularMarketPrice", 0)
            change = info.get("regularMarketChangePercent", 0)

        except:
            price = 0
            change = 0

        market_data.append({
            "symbol": symbol,
            "price": price,
            "change": change
        })

    return render_template("market.html", stocks=market_data)


# ----------------------------
# Search stock
# ----------------------------
@app.route("/search", methods=["POST"])
def search():

    symbol = request.form.get("symbol")

    if not symbol:
        return redirect("/market")

    symbol = symbol.upper()

    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info

        stock = {
            "symbol": symbol,
            "price": info.get("regularMarketPrice", 0),
            "change": info.get("regularMarketChangePercent", 0)
        }

        return render_template("market.html", stocks=[stock])

    except:
        return redirect("/market")


# ----------------------------
# Buy stock
# ----------------------------
@app.route("/add", methods=["POST"])
def add_stock():

    symbol = request.form.get("symbol")
    shares = int(request.form.get("shares", 0))
    price = float(request.form.get("price", 0))

    wallet = get_wallet()

    cost = shares * price

    if wallet.balance < cost:
        return redirect("/")

    wallet.balance -= cost

    new_stock = Stock(
        symbol=symbol.upper(),
        shares=shares,
        buy_price=price
    )

    transaction = Transaction(
        symbol=symbol,
        shares=shares,
        price=price,
        type="buy"
    )

    db.session.add(new_stock)
    db.session.add(transaction)

    db.session.commit()

    return redirect("/")


# ----------------------------
# Delete stock
# ----------------------------
@app.route("/delete/<int:id>")
def delete_stock(id):

    stock = db.session.get(Stock, id)

    if stock:
        db.session.delete(stock)
        db.session.commit()

    return redirect("/")


# ----------------------------
# Sell stock
# ----------------------------
@app.route("/sell/<int:id>", methods=["POST"])
def sell_stock(id):

    stock = db.session.get(Stock, id)

    if not stock:
        return redirect("/")

    shares_to_sell = int(request.form.get("shares", 0))

    wallet = get_wallet()

    sell_value = shares_to_sell * stock.buy_price
    wallet.balance += sell_value

    if shares_to_sell >= stock.shares:
        db.session.delete(stock)
    else:
        stock.shares -= shares_to_sell

    transaction = Transaction(
        symbol=stock.symbol,
        shares=shares_to_sell,
        price=stock.buy_price,
        type="sell"
    )

    db.session.add(transaction)
    db.session.commit()

    return redirect("/")


# ----------------------------
# Deposit
# ----------------------------
@app.route("/deposit", methods=["POST"])
def deposit():

    amount = float(request.form.get("amount", 0))
    currency = request.form.get("currency")

    wallet = get_wallet()

    wallet.balance += amount
    wallet.currency = currency

    db.session.commit()

    return redirect("/")


# ----------------------------
# Withdraw
# ----------------------------
@app.route("/withdraw", methods=["POST"])
def withdraw():

    amount = float(request.form.get("amount", 0))

    wallet = get_wallet()

    if wallet.balance >= amount:
        wallet.balance -= amount
        db.session.commit()

    return redirect("/")


# ----------------------------
# Stock chart page
# ----------------------------
@app.route("/stock/<symbol>")
def stock_detail(symbol):

    ticker = yf.Ticker(symbol)

    periods = {
        "1d": "1d",
        "1wk": "5d",
        "1mo": "1mo",
        "6mo": "6mo",
        "1y": "1y"
    }

    period = request.args.get("period", "1mo")

    hist = ticker.history(period=periods.get(period, "1mo"))

    dates = []
    prices = []

    for index, row in hist.iterrows():
        dates.append(index.strftime("%Y-%m-%d"))
        prices.append(round(row["Close"], 2))

    return render_template(
        "stock.html",
        symbol=symbol,
        dates=dates,
        prices=prices,
        period=period
    )
# -----------------------------
# Transactions Route
# -----------------------------
@app.route("/transactions")
def transactions():

    transactions = Transaction.query.order_by(
        Transaction.date.desc()
    ).all()

    return render_template(
        "transactions.html",
        transactions=transactions
    )


# ----------------------------
# Run App
# ----------------------------
if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)