print("RUNNING LeakSeal Backend")

from flask import Flask, request, jsonify, session, redirect, send_from_directory
import sqlite3
import pandas as pd
from io import StringIO
from datetime import datetime

app = Flask(__name__)
app.secret_key = "leakseal_secret"


# =========================
# ✅ DATABASE INIT
# =========================
def init_db():
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            password TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()


# =========================
# ✅ ANALYSIS LOGIC
# =========================
def classify_category(desc):
    d = desc.lower()

    if any(x in d for x in ["netflix", "spotify", "prime", "hotstar"]):
        return "Subscription"
    if any(x in d for x in ["swiggy", "zomato", "ubereats"]):
        return "Food"
    if any(x in d for x in ["amazon", "flipkart", "myntra"]):
        return "Impulse"
    if any(x in d for x in ["petrol", "fuel", "gas"]):
        return "Transport"

    return "Other"


def detect_type(row, df):
    desc = str(row["description"]).lower()
    amt = row["amount"]

    duplicates = df[
        (df["description"] == row["description"]) &
        (df["amount"] == row["amount"])
    ]
    if len(duplicates) > 1:
        return "Duplicate Payment"

    if any(x in desc for x in ["swiggy", "zomato"]) and amt > 200:
        return "Food Delivery Excess"

    if any(x in desc for x in ["amazon", "flipkart", "myntra"]) and amt > 1000:
        return "Impulse Buy"

    if amt > 500:
        return "Anomaly"

    return None


def get_recommendation(t):
    return {
        "Duplicate Payment": "Check and request refund",
        "Food Delivery Excess": "Reduce ordering frequency",
        "Impulse Buy": "Wait 24 hours before buying",
        "Anomaly": "Review this transaction"
    }.get(t, "Review spending")


def analyze_dataframe(df):
    try:
        df.columns = [c.strip().lower() for c in df.columns]

        if not all(col in df.columns for col in ["date", "description", "amount"]):
            return None, "CSV must contain: date, description, amount"

        df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
        df = df.dropna(subset=["amount"])

        # Parse date
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"])

        leaks = []

        for _, row in df.iterrows():
            category = classify_category(str(row["description"]))
            leak_type = detect_type(row, df)

            if not leak_type:
                continue

            amt = float(row["amount"])

            leaks.append({
                "type": leak_type,
                "category": category,
                "merchant": str(row["description"]),
                "amount": amt,
                "occurrences": 1,
                "waste": amt,
                "severity": "HIGH" if amt > 2000 else "MEDIUM" if amt > 800 else "LOW",
                "detail": f"{leak_type} detected: ₹{amt}",
                "recommendation": get_recommendation(leak_type),
                "dates": [str(row["date"].date())],
            })

        # 📊 DAILY SPEND
        daily = df.groupby(df["date"].dt.date)["amount"].sum().reset_index()
        daily_data = [
            {"date": str(d[0]), "amount": float(d[1])}
            for d in daily.values
        ]

        # 📊 CATEGORY STATS
        df["category"] = df["description"].apply(classify_category)
        cat = df.groupby("category")["amount"].sum().reset_index()
        cat_data = [
            {"category": c[0], "total": float(c[1])}
            for c in cat.values
        ]

        data = {
            "summary": {
                "total_waste": sum(l["waste"] for l in leaks),
                "n_leaks": len(leaks),
                "waste_pct": 10,
            },
            "leaks": leaks,
            "daily": daily_data,
            "category_stats": cat_data,
            "dow_spend": {
                "labels": ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],
                "values": [1000,1200,900,1100,1500,2000,1800]
            },
        }

        return data, None

    except Exception as e:
        return None, str(e)


# =========================
# ✅ ROUTES
# =========================
@app.route("/health")
def health():
    return jsonify({"ok": True})


@app.route("/")
def home():
    if "user" in session:
        return send_from_directory("static", "index.html")
    return redirect("/login-page")


@app.route("/login-page")
def login_page():
    return send_from_directory("static", "login.html")


# =========================
# 🔐 AUTH
# =========================
@app.route("/check-email", methods=["POST"])
def check_email():
    data = request.get_json()
    email = data.get("email")

    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email=?", (email,))
    user = c.fetchone()

    if not user:
        c.execute("INSERT INTO users (email) VALUES (?)", (email,))
        conn.commit()
        conn.close()
        return jsonify({"newUser": True})

    conn.close()
    return jsonify({"newUser": False})


@app.route("/set-password", methods=["POST"])
def set_password():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")

    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("UPDATE users SET password=? WHERE email=?", (password, email))
    conn.commit()
    conn.close()

    session["user"] = email
    return jsonify({"success": True})


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")

    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("SELECT password FROM users WHERE email=?", (email,))
    user = c.fetchone()
    conn.close()

    if user and user[0] == password:
        session["user"] = email
        return jsonify({"success": True})

    return jsonify({"success": False})


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login-page")


@app.route("/get-user")
def get_user():
    if "user" in session:
        return jsonify({"email": session["user"]})
    return jsonify({"email": None})


# =========================
# 📂 UPLOAD / PASTE
# =========================
@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("file")

    if not file:
        return jsonify({"ok": False, "error": "No file uploaded"})

    if file.filename.endswith(".csv"):
        df = pd.read_csv(file)
    else:
        df = pd.read_excel(file)

    data, error = analyze_dataframe(df)

    if error:
        return jsonify({"ok": False, "error": error})

    return jsonify({"ok": True, "data": data})


@app.route("/paste", methods=["POST"])
def paste():
    data = request.get_json()
    csv_text = data.get("csv")

    df = pd.read_csv(StringIO(csv_text))
    parsed, error = analyze_dataframe(df)

    if error:
        return jsonify({"ok": False, "error": error})

    return jsonify({"ok": True, "data": parsed})


# =========================
# 🚀 RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)