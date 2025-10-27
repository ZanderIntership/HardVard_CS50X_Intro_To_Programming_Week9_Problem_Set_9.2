from cs50 import SQL
from flask import Flask, redirect, render_template, request, session, flash
from helpers import apology, login_required, lookup, usd
from werkzeug.security import check_password_hash, generate_password_hash
import os

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.secret_key = os.urandom(24)

# Register usd as a Jinja filter
app.jinja_env.filters["usd"] = usd

db = SQL("sqlite:///finance.db")


# ===== REGISTER =====
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirm = request.form.get("confirmation")

        if not username or not password or password != confirm:
            return apology("invalid input")

        hash_pw = generate_password_hash(password)
        try:
            db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", username, hash_pw)
        except:
            return apology("username taken")
        flash("Registered!")
        return redirect("/login")
    return render_template("register.html")

# ===== LOGIN =====
@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        rows = db.execute("SELECT * FROM users WHERE username = ?", username)
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            return apology("invalid username/password")

        session["user_id"] = rows[0]["id"]
        flash("Logged in!")
        return redirect("/")
    return render_template("login.html")

# ===== LOGOUT =====
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ===== QUOTE =====
@app.route("/quote", methods=["GET", "POST"])
@login_required
def quote():
    if request.method == "POST":
        symbol = request.form.get("symbol")
        quote = lookup(symbol)
        if not quote:
            return apology("invalid symbol")
        return render_template("quoted.html", quote=quote)
    return render_template("quote.html")

# ===== BUY =====
@app.route("/buy", methods=["GET", "POST"])
@login_required
def buy():
    if request.method == "POST":
        symbol = request.form.get("symbol").upper()
        shares = request.form.get("shares")
        if not symbol or not shares.isdigit() or int(shares) <= 0:
            return apology("invalid input")

        quote = lookup(symbol)
        if not quote:
            return apology("invalid symbol")

        user_id = session["user_id"]
        price = quote["price"]
        shares = int(shares)
        cost = shares * price
        cash = db.execute("SELECT cash FROM users WHERE id = ?", user_id)[0]["cash"]

        if cost > cash:
            return apology("not enough cash")

        db.execute("INSERT INTO transactions (user_id, symbol, shares, price) VALUES (?, ?, ?, ?)",
                   user_id, symbol, shares, price)
        db.execute("UPDATE users SET cash = cash - ? WHERE id = ?", cost, user_id)
        flash("Bought!")
        return redirect("/")
    return render_template("buy.html")

# ===== SELL =====
@app.route("/sell", methods=["GET", "POST"])
@login_required
def sell():
    user_id = session["user_id"]
    symbols = db.execute("SELECT symbol FROM transactions WHERE user_id = ? GROUP BY symbol HAVING SUM(shares) > 0", user_id)

    if request.method == "POST":
        symbol = request.form.get("symbol")
        shares = int(request.form.get("shares"))
        owned = db.execute("SELECT SUM(shares) as total FROM transactions WHERE user_id = ? AND symbol = ?", user_id, symbol)[0]["total"]

        if shares <= 0 or shares > owned:
            return apology("invalid share quantity")

        quote = lookup(symbol)
        proceeds = shares * quote["price"]

        db.execute("INSERT INTO transactions (user_id, symbol, shares, price) VALUES (?, ?, ?, ?)",
                   user_id, symbol, -shares, quote["price"])
        db.execute("UPDATE users SET cash = cash + ? WHERE id = ?", proceeds, user_id)
        flash("Sold!")
        return redirect("/")
    return render_template("sell.html", symbols=symbols)

# ===== INDEX =====
@app.route("/")
@login_required
def index():
    user_id = session["user_id"]
    rows = db.execute("SELECT symbol, SUM(shares) as shares FROM transactions WHERE user_id = ? GROUP BY symbol HAVING SUM(shares) > 0", user_id)
    holdings = []
    total = 0

    for row in rows:
        quote = lookup(row["symbol"])
        value = row["shares"] * quote["price"]
        holdings.append({"symbol": row["symbol"], "shares": row["shares"], "price": quote["price"], "total": value})
        total += value

    cash = db.execute("SELECT cash FROM users WHERE id = ?", user_id)[0]["cash"]
    grand_total = total + cash
    return render_template("index.html", holdings=holdings, cash=cash, total=grand_total)

# ===== HISTORY =====
@app.route("/history")
@login_required
def history():
    user_id = session["user_id"]
    transactions = db.execute("SELECT symbol, shares, price, transacted FROM transactions WHERE user_id = ? ORDER BY transacted DESC", user_id)
    return render_template("history.html", transactions=transactions)
