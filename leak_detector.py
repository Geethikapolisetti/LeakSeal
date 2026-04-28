"""
leak_detector.py  —  ML engine for Expense Leak Detector
---------------------------------------------------------
Detectors
  1. DuplicatePaymentDetector   — rule-based (exact match within 48 h)
  2. SubscriptionDetector       — keyword + recurrence
  3. FoodDeliveryDetector       — frequency + spend threshold
  4. ImpulseBuyDetector         — temporal signals (late-night / weekend)
  5. AnomalyDetector            — Isolation Forest
  6. CategoryClusterer          — K-Means spend clustering
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import warnings
warnings.filterwarnings("ignore")

# ── keyword maps ──────────────────────────────────────────────────────────────
CATEGORY_MAP = {
    "food_delivery":  ["swiggy","zomato","dunzo","ubereats","foodpanda","order #"],
    "subscription":   ["netflix","spotify","amazon prime","hotstar","disney","youtube premium",
                       "linkedin premium","zee5","sonyliv","apple music","subscription","monthly plan"],
    "grocery":        ["bigbasket","blinkit","grofers","dmart","jiomart","grocery","supermarket"],
    "transport":      ["ola","uber","rapido","meru","irctc","makemytrip","redbus","cab","ride"],
    "impulse":        ["amazon","flipkart","myntra","ajio","nykaa","snapdeal","meesho","purchase"],
    "utilities":      ["electricity","bescom","airtel","jio","bsnl","broadband","gas","recharge","bill"],
    "entertainment":  ["bookmyshow","pvr","inox","lenskart","game","cinema"],
    "income":         ["salary","credit","refund","cashback","interest"],
}

def categorise(desc: str) -> str:
    d = desc.lower()
    for cat, kws in CATEGORY_MAP.items():
        if any(k in d for k in kws):
            return cat
    return "other"

def merchant_name(desc: str) -> str:
    for stop in [" Order", " Subscription", " Bill", " Purchase", " Ride",
                 " Grocery", " Credit", " -", " #"]:
        if stop in desc:
            return desc.split(stop)[0].strip()
    return desc.strip()[:25]

# ── feature engineering ───────────────────────────────────────────────────────
def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["hour"]        = df["date"].dt.hour
    df["weekday"]     = df["date"].dt.weekday
    df["is_weekend"]  = (df["weekday"] >= 5).astype(int)
    df["day_of_month"]= df["date"].dt.day
    df["month"]       = df["date"].dt.month
    df["amount_log"]  = np.log1p(df["amount"])
    if "category" not in df.columns:
        df["category"] = df["description"].apply(categorise)
    if "merchant" not in df.columns:
        df["merchant"] = df["description"].apply(merchant_name)
    return df

# ── detectors ─────────────────────────────────────────────────────────────────

class DuplicatePaymentDetector:
    def detect(self, df):
        debits = df[df["type"].str.lower()=="debit"].sort_values("date")
        leaks = []
        for (merch, amt), grp in debits.groupby(["merchant","amount"]):
            grp = grp.sort_values("date")
            dates = grp["date"].tolist()
            for i in range(len(dates)-1):
                hrs = (dates[i+1]-dates[i]).total_seconds()/3600
                if hrs <= 48:
                    leaks.append({
                        "type":           "Duplicate Payment",
                        "merchant":       merch,
                        "amount":         amt,
                        "occurrences":    2,
                        "waste":          amt,
                        "severity":       "HIGH",
                        "detail":         f"₹{amt:,.0f} charged twice to {merch} within {hrs:.0f}h",
                        "recommendation": f"Raise a dispute / request refund from {merch}",
                        "dates":          [str(dates[i].date()), str(dates[i+1].date())],
                    })
        return leaks


class SubscriptionDetector:
    def detect(self, df):
        subs = df[(df["type"].str.lower()=="debit") & (df["category"]=="subscription")]
        leaks = []
        for merch, grp in subs.groupby("merchant"):
            amt   = grp["amount"].mean()
            total = grp["amount"].sum()
            n     = len(grp)
            severity = "HIGH" if amt > 500 else "MEDIUM"
            leaks.append({
                "type":           "Subscription",
                "merchant":       merch,
                "amount":         round(amt, 2),
                "occurrences":    n,
                "waste":          round(total, 2),
                "severity":       severity,
                "detail":         f"{merch} × {n} month(s) = ₹{total:,.0f} total",
                "recommendation": f"Verify you actively use {merch}. Cancel if not.",
                "dates":          [str(d.date()) for d in grp["date"].tolist()],
            })
        return leaks


class FoodDeliveryDetector:
    def detect(self, df, threshold_per_week=5):
        food = df[(df["type"].str.lower()=="debit") & (df["category"]=="food_delivery")]
        if food.empty:
            return []
        n_days  = max((df["date"].max()-df["date"].min()).days, 1)
        n_weeks = max(n_days/7, 1)
        opw     = len(food)/n_weeks
        total   = food["amount"].sum()
        monthly = total / max(n_days/30, 1)
        if opw < threshold_per_week and monthly <= 1500:
            return []
        sev = "HIGH" if opw > 7 else "MEDIUM"
        return [{
            "type":           "Food Delivery Excess",
            "merchant":       "Food Delivery Apps",
            "amount":         round(food["amount"].mean(), 2),
            "occurrences":    len(food),
            "waste":          round(monthly*0.4, 2),
            "severity":       sev,
            "detail":         f"{len(food)} orders ({opw:.1f}/week) — ₹{monthly:,.0f}/month",
            "recommendation": f"Cooking 3×/week saves ~₹{monthly*0.35:,.0f}/month",
            "dates":          [],
        }]


class ImpulseBuyDetector:
    def detect(self, df):
        imp = df[(df["type"].str.lower()=="debit") & (df["category"]=="impulse")]
        if imp.empty:
            return []
        leaks = []
        late = imp[imp["hour"] >= 22]
        if len(late) >= 2:
            leaks.append({
                "type":           "Impulse Buy",
                "merchant":       "Late-Night Shopping",
                "amount":         round(late["amount"].mean(), 2),
                "occurrences":    len(late),
                "waste":          round(late["amount"].sum(), 2),
                "severity":       "MEDIUM",
                "detail":         f"{len(late)} purchases after 10 PM — ₹{late['amount'].sum():,.0f} total",
                "recommendation": "Set a purchase lock after 10 PM to curb impulse spending",
                "dates":          [str(d.date()) for d in late["date"].tolist()],
            })
        wknd = imp[imp["is_weekend"]==1]
        if len(wknd) >= 3:
            leaks.append({
                "type":           "Impulse Buy",
                "merchant":       "Weekend Shopping Spree",
                "amount":         round(wknd["amount"].mean(), 2),
                "occurrences":    len(wknd),
                "waste":          round(wknd["amount"].sum()*0.5, 2),
                "severity":       "MEDIUM",
                "detail":         f"{len(wknd)} weekend purchases — ₹{wknd['amount'].sum():,.0f} (boredom pattern)",
                "recommendation": "Wishlist items for 24 h before buying on weekends",
                "dates":          [str(d.date()) for d in wknd["date"].tolist()],
            })
        return leaks


class AnomalyDetector:
    def detect(self, df, contamination=0.05):
        debits = df[df["type"].str.lower()=="debit"].copy()
        if len(debits) < 15:
            return []
        feats = debits[["amount_log","hour","is_weekend","day_of_month"]].fillna(0)
        X = StandardScaler().fit_transform(feats)
        model = IsolationForest(n_estimators=100, contamination=contamination, random_state=42)
        debits = debits.copy()
        debits["_pred"] = model.fit_predict(X)
        anom = debits[debits["_pred"]==-1]
        leaks = []
        q90 = debits["amount"].quantile(0.9)
        for _, row in anom.iterrows():
            leaks.append({
                "type":           "Anomaly",
                "merchant":       row.get("merchant","Unknown"),
                "amount":         row["amount"],
                "occurrences":    1,
                "waste":          row["amount"],
                "severity":       "HIGH" if row["amount"]>q90 else "MEDIUM",
                "detail":         f"Unusual ₹{row['amount']:,.0f} at {row.get('merchant','?')} on {str(row['date'].date())}",
                "recommendation": "Verify this transaction — could be unauthorised",
                "dates":          [str(row["date"].date())],
            })
        return leaks


class CategoryClusterer:
    def analyse(self, df):
        debits = df[df["type"].str.lower()=="debit"]
        stats = (debits.groupby("category")["amount"]
                 .agg(total="sum", count="count", avg="mean")
                 .reset_index())
        stats = stats[~stats["category"].isin(["income","refund","other"])]
        if len(stats) < 3:
            return stats
        X = StandardScaler().fit_transform(stats[["total","count"]])
        k = min(3, len(stats))
        stats["cluster"] = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(X)
        return stats


# ── main analyser ─────────────────────────────────────────────────────────────

class LeakAnalyser:
    def __init__(self):
        self._detectors = [
            DuplicatePaymentDetector(),
            SubscriptionDetector(),
            FoodDeliveryDetector(),
            ImpulseBuyDetector(),
            AnomalyDetector(),
        ]
        self._clusterer = CategoryClusterer()

    def run(self, df: pd.DataFrame) -> dict:
        df = add_features(df)

        leaks = []
        for d in self._detectors:
            try:
                leaks.extend(d.detect(df))
            except Exception as e:
                print(f"  [warn] {d.__class__.__name__}: {e}")

        # deduplicate
        seen, unique = set(), []
        for l in leaks:
            key = (l["type"], l["merchant"])
            if key not in seen:
                seen.add(key); unique.append(l)

        debits     = df[df["type"].str.lower()=="debit"]
        total_spend= debits["amount"].sum()
        total_waste= sum(l["waste"] for l in unique)
        n_days     = max((df["date"].max()-df["date"].min()).days,1)

        cat_stats  = self._clusterer.analyse(df)

        dow = debits.groupby("weekday")["amount"].sum().reindex(range(7),fill_value=0)
        daily = (debits.assign(d=debits["date"].dt.date)
                       .groupby("d")["amount"].sum().reset_index())
        daily.columns = ["date","amount"]
        daily["date"] = daily["date"].astype(str)

        return {
            "summary": {
                "total_transactions": len(df),
                "debit_transactions": len(debits),
                "total_spend":        round(total_spend, 2),
                "total_waste":        round(total_waste, 2),
                "waste_pct":          round(total_waste/total_spend*100,1) if total_spend else 0,
                "n_leaks":            len(unique),
                "n_days":             n_days,
                "monthly_avg_spend":  round(total_spend/max(n_days/30,1),2),
            },
            "leaks":       unique,
            "category_stats": cat_stats.to_dict("records") if hasattr(cat_stats,"to_dict") else [],
            "dow_spend":   {"labels":["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],
                            "values":[round(v,2) for v in dow.values]},
            "daily":       daily.to_dict("records"),
        }
