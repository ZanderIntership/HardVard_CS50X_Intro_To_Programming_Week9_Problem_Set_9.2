import os
import requests
from flask import redirect, render_template, session
from functools import wraps

def apology(message, code=400):
    """Render message as an apology to user."""
    return render_template("apology.html", top=code, bottom=message), code

def login_required(f):
    """Decorator to require login for routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function

def lookup(symbol):
    """Look up real-time stock quote using IEX Cloud API."""
    try:
        api_key = os.environ.get("API_KEY")
        url = f"https://cloud.iexapis.com/stable/stock/{symbol}/quote?token={api_key}"
        response = requests.get(url)
        response.raise_for_status()
        quote = response.json()
        return {"name": quote["companyName"], "price": float(quote["latestPrice"]), "symbol": quote["symbol"]}
    except:
        return None

def usd(value):
    """Format value as USD."""
    return f"${value:,.2f}"
