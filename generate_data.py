import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

random.seed(42)
np.random.seed(42)

def generate():
    rows = []
    base = datetime(2025, 1, 1)

    # --- subscriptions (charged monthly, some duplicated) ---
    subs = [
        ("Netflix",          649),
        ("Spotify",          119),
        ("Amazon Prime",     299),
        ("Hotstar",          299),
        ("LinkedIn Premium", 2600),
    ]
    for name, amt in subs:
        for m in range(3):
            d = base + timedelta(days=30*m + random.randint(1,3))
            rows.append((d, f"{name} Subscription", amt, "Debit", "Auto-debit"))
            # duplicate Netflix in month 1
            if name == "Netflix" and m == 0:
                rows.append((d, f"{name} Subscription", amt, "Debit", "Auto-debit"))

    # --- food delivery (frequent) ---
    food_apps = [("Swiggy", 180, 420), ("Zomato", 160, 380), ("Dunzo", 80, 200)]
    for day in range(90):
        d = base + timedelta(days=day)
        count = 2 if d.weekday() >= 5 else random.choices([0,1,2], weights=[3,5,2])[0]
        for _ in range(count):
            name, lo, hi = random.choice(food_apps)
            rows.append((d + timedelta(hours=random.choice([12,13,19,20,21])),
                         f"{name} Order #{random.randint(1000,9999)}",
                         round(random.uniform(lo, hi), 2), "Debit", "UPI"))

    # --- impulse buys (late night & weekends) ---
    shops = [("Amazon", 199, 4999), ("Flipkart", 299, 5999),
             ("Myntra", 499, 2999), ("Nykaa", 250, 1500)]
    for day in range(90):
        d = base + timedelta(days=day)
        is_weekend = d.weekday() >= 5
        # late night
        if random.random() < (0.25 if is_weekend else 0.08):
            name, lo, hi = random.choice(shops)
            rows.append((d + timedelta(hours=random.randint(22, 23)),
                         f"{name} Purchase", round(random.uniform(lo, hi), 2),
                         "Debit", "UPI"))
        # daytime weekend shopping
        if is_weekend and random.random() < 0.3:
            name, lo, hi = random.choice(shops)
            rows.append((d + timedelta(hours=random.randint(10, 18)),
                         f"{name} Purchase", round(random.uniform(lo, hi), 2),
                         "Debit", "UPI"))

    # --- utilities ---
    utils = [("BESCOM Electricity", 1200), ("Airtel Broadband", 999), ("Jio Recharge", 239)]
    for m in range(3):
        for name, amt in utils:
            d = base + timedelta(days=30*m + random.randint(1,8))
            rows.append((d, f"{name} Bill", amt, "Debit", "NEFT"))

    # --- grocery ---
    for day in range(90):
        if random.random() < 0.35:
            d = base + timedelta(days=day, hours=random.randint(9,20))
            name = random.choice(["BigBasket","Blinkit","DMart"])
            rows.append((d, f"{name} Grocery", round(random.uniform(400,2500),2), "Debit","UPI"))

    # --- transport ---
    for day in range(90):
        if base + timedelta(days=day) <= datetime(2025, 3, 31) and random.random() < 0.45:
            d = base + timedelta(days=day, hours=random.choice([8,9,18,19]))
            name = random.choice(["Ola","Uber","Rapido"])
            rows.append((d, f"{name} Ride", round(random.uniform(60,350),2), "Debit","UPI"))

    # --- salary credits ---
    for m in range(3):
        d = base + timedelta(days=30*m+1)
        rows.append((d, "Salary Credit", 75000, "Credit", "NEFT"))

    df = pd.DataFrame(rows, columns=["date","description","amount","type","mode"])
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    df["txn_id"] = ["TXN" + str(1000+i) for i in range(len(df))]
    return df

if __name__ == "__main__":
    df = generate()
    df.to_csv("sample_transactions.csv", index=False)
    print(f"Generated {len(df)} transactions → sample_transactions.csv")
