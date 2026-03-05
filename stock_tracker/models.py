from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


# -----------------------------
# Portfolio Stock Model
# -----------------------------
class Stock(db.Model):
    __tablename__ = "stocks"

    id = db.Column(db.Integer, primary_key=True)

    symbol = db.Column(db.String(10), nullable=False, index=True)

    shares = db.Column(db.Integer, nullable=False)

    buy_price = db.Column(db.Float, nullable=False)

    def __repr__(self):
        return f"<Stock {self.symbol} ({self.shares})>"


# -----------------------------
# Transaction History
# -----------------------------
class Transaction(db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)

    symbol = db.Column(db.String(10), nullable=False)

    shares = db.Column(db.Integer, default=0)

    price = db.Column(db.Float, nullable=False)

    type = db.Column(
        db.String(10),
        nullable=False
    )  # buy / sell / deposit / withdraw

    date = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    def __repr__(self):
        return f"<Transaction {self.type} {self.symbol}>"


# -----------------------------
# Wallet Model
# -----------------------------
class Wallet(db.Model):
    __tablename__ = "wallet"

    id = db.Column(db.Integer, primary_key=True)

    balance = db.Column(
        db.Float,
        default=0,
        nullable=False
    )

    currency = db.Column(
        db.String(5),
        default="NGN",
        nullable=False
    )

    def __repr__(self):
        return f"<Wallet {self.balance} {self.currency}>"


# -----------------------------
# Watchlist Model
# -----------------------------
class Watchlist(db.Model):
    __tablename__ = "watchlist"

    id = db.Column(db.Integer, primary_key=True)

    symbol = db.Column(
        db.String(10),
        nullable=False,
        index=True
    )

    def __repr__(self):
        return f"<Watchlist {self.symbol}>"