# 💧 LeakSeal — ML Expense Leak Detector

Detects **silent spending leaks** in your UPI/bank transactions using Machine Learning.

---

## ▶ HOW TO RUN (Windows)

### Option A — Double-click (easiest)
1. Extract the ZIP anywhere
2. Double-click **START.bat**
3. Browser opens at **http://localhost:5000**

### Option B — Command Prompt
```
cd LeakSeal
python -m pip install -r requirements.txt
python app.py
```
Then open **http://localhost:5000**

---

## ▶ HOW TO RUN (Mac / Linux)
```bash
cd LeakSeal
chmod +x start.sh
./start.sh
```

---

## 📁 Files

| File | Purpose |
|------|---------|
| `app.py` | Web server — run this |
| `leak_detector.py` | All ML models |
| `generate_data.py` | Sample data generator |
| `static/index.html` | Dashboard UI |
| `requirements.txt` | Python packages |
| `START.bat` | Windows one-click launcher |

---

## 🤖 ML Models Used

| Model | Detects |
|-------|---------|
| **Isolation Forest** | Anomalous / suspicious transactions |
| **K-Means Clustering** | High-spend category patterns |
| **Rule Engine** | Duplicate payments (same merchant, 48h window) |
| **Statistical** | Food delivery frequency threshold |
| **Temporal ML** | Impulse buying (late-night / weekend signals) |
| **Keyword NLP** | Subscription detection & categorisation |

---

## 📊 Dashboard Pages

- **Overview** — KPI cards, leak breakdown, drain list, spending timeline
- **Leak Detection** — All leaks with severity, details & fix recommendations
- **Subscriptions** — Table of recurring charges with cancel action
- **Patterns** — Day-of-week chart, category donut, impulse heatmap
- **Import Data** — Upload CSV/XLSX or paste raw transactions

---

## 📂 Supported CSV Format

```csv
Date,Description,Amount,Type
2025-01-01,Swiggy Order #1234,320,Debit
2025-01-01,Netflix Subscription,649,Debit
2025-01-02,Salary Credit,75000,Credit
```

Also supports HDFC / ICICI / SBI export formats automatically.

##Command to run
cd LeakSeal
pip install flask-cors
pip install flask
python app.py##