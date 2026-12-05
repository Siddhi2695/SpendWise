# 💰 SpendWise – Personal Expense Tracker & Finance Dashboard

![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![Database](https://img.shields.io/badge/Database-Supabase%20PostgreSQL%20%7C%20SQLite-3ECF8E)
![Deployment](https://img.shields.io/badge/Deploy-Render-46E3B7?logo=render&logoColor=white)
![Version](https://img.shields.io/badge/Version-2.0%20Web%20%2B%201.0%20CLI-brightgreen)

**SpendWise** is a personal finance application built with Python. It includes both a **modern Flask web dashboard** (ready for **Render + Supabase PostgreSQL** deployment) and the original **SpendWise v1.0 Python CLI application** (`main.py`), preserved completely intact.

---

## 📖 Project Overview

SpendWise helps users track monthly income and expenses, visualize spending by category, compare previous months, monitor savings percentage, and receive instant budget feedback:

- **Web Application (`app.py` + `templates/` + `static/`):** Responsive personal finance dashboard with interactive charts, month switching, full expense CRUD, CSV export, and isolated anonymous browser sessions.
- **CLI Application (`main.py`):** Zero-dependency terminal expense tracker preserved from v1.0 for learning and quick command-line use.

---

## ✨ Features

### Web Dashboard Features
- **Modern Responsive Dashboard:** Clean KPI cards (Income, Total Expenses, Remaining Balance, Savings Rate), dark/light theme toggle, and mobile-friendly layout.
- **Month Switching & Historical Records:** Switch between any months (`YYYY-MM`), keep separate income and expense records per month, and click any row in **Monthly History** to view or edit past months.
- **Interactive Charts (Chart.js):** Category Breakdown doughnut chart and multi-month Income vs. Expenses comparison bar chart.
- **Expense Management (CRUD):** Add, filter, edit, and delete individual expense entries with live dashboard updates.
- **Smart Category Merging:** Automatically normalizes category names (`.title()`), so `Food`, `food`, and `FOOD` merge under `Food` in the category breakdown.
- **Private Anonymous Browser Sessions:**
  - Each visitor receives a unique cryptographically random `HttpOnly` session cookie (stored as a SHA-256 hash in the database—no login or registration required).
  - Strict server-side ownership filtering ensures visitors can **never** view, edit, or delete another visitor's financial records.
  - Sessions stay active for **90 days** of inactivity (sliding window) and handle expiration or cleared browser data gracefully with clear user notices.
- **CSV Export:** One-click download of the selected month's summary and itemized entries.

### Preserved CLI Features (`main.py`)
- Interactive terminal expense tracking using only the Python Standard Library (`input()`, `try / except`, dictionaries, functions, and formatted rupee output).

---

## 🛠️ Technologies Used

- **Backend:** Python 3, Flask (`Flask==3.1.0`), Gunicorn (`gunicorn==23.0.0`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Chart.js
- **Production Database:** Supabase PostgreSQL (`psycopg[binary]>=3.2.10`)
- **Local Development Database:** SQLite (automatic fallback when `DATABASE_URL` is unset)
- **Hosting:** Render Web Service
- **Version Control:** Git & GitHub

---

## 🔒 Anonymous Session & Privacy Model

SpendWise uses **anonymous browser sessions** instead of traditional accounts:
1. On first visit, the server creates a unique visitor record and stores an `HttpOnly`, `SameSite=Lax` cookie (`spendwise_session`) containing a 256-bit random token.
2. Only the **SHA-256 hash** of the token is stored in PostgreSQL/SQLite.
3. Every database query and mutation checks `visitor_id` ownership strictly.
4. **Important:** Because there is no password-based account recovery, **clearing your browser cookies/site data** or letting the session expire after **90 days of inactivity** will disconnect you from your anonymous profile. Use **Export CSV** regularly to back up important records.

---

## 📁 Project Structure

```text
SpendWise/
├── api/
│   └── index.py                         # Vercel serverless WSGI entrypoint
├── static/
│   ├── css/
│   │   └── style.css                    # Responsive dashboard & dark/light theme styles
│   ├── js/
│   │   └── app.js                       # Dashboard API client, CRUD & Chart.js rendering
│   └── favicon.svg                      # SpendWise vector favicon
├── templates/
│   └── index.html                       # SpendWise web dashboard template
├── screenshots/
│   ├── 01_expense_summary.png           # CLI v1.0 monthly summary demo
│   └── 02_validation_and_overspent.png  # CLI v1.0 validation & overspent demo
├── app.py                               # Flask backend, validation & REST API
├── db.py                                # Dual DB layer (Supabase PostgreSQL / local SQLite)
├── main.py                              # Preserved SpendWise v1.0 CLI application
├── requirements.txt                     # Python dependencies for Flask & PostgreSQL
├── vercel.json                          # Vercel build & routing configuration
├── .env.example                         # Environment variable template
├── .gitignore                           # Excludes venv, cache, .env, .vercel & local *.db
└── README.md                            # Project documentation
```

---

## ⚙️ Local Installation & Execution

### 1. Clone the Repository
```bash
git clone https://github.com/Siddhi2695/SpendWise.git
cd SpendWise
```

### 2. Run the Web Dashboard Locally (SQLite Mode)
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python app.py
```
Open **http://127.0.0.1:5000** in your browser. When `DATABASE_URL` is not set, SpendWise automatically uses a local `spendwise_local.db` SQLite database.

### 3. Run the Preserved CLI Application
```bash
python main.py
```

---

## ☁️ Deploying to Render with Supabase PostgreSQL

1. **Create a Supabase Project & Copy Session Pooler URI:**
   - Sign in to [Supabase](https://supabase.com), open your project, and click **Connect**.
   - Select **Method → Session pooler** (port `5432`, IPv4-compatible) and copy the PostgreSQL URI.
   - Replace `[YOUR-PASSWORD]` with your URL-encoded database password and append `?sslmode=require`.
2. **Create a Render Web Service:**
   - Go to [Render](https://render.com), click **New → Web Service**, and connect `Siddhi2695/SpendWise`.
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --preload`
3. **Configure Environment Variables on Render:**
   - `DATABASE_URL` = your Supabase Session Pooler connection string
   - `FLASK_SECRET_KEY` = any long random string
4. **Deploy:**
   - Click **Create Web Service**. SpendWise automatically initializes `visitors`, `monthly_budgets`, and `expenses` tables on startup and verifies database connectivity via `/api/health`.

---

## 💻 CLI Sample Output (`main.py`)

```text
================================
       Welcome to SpendWise
================================
Smart Expense Tracker
Manage your money. Save better!
--------------------------------
Enter your name: Aarav
Enter your monthly income (₹): 40000
--------------------------------
   Monthly Summary for Aarav
--------------------------------
Monthly Income        : ₹40,000
Expense Categories    : 4
--------------------------------
Expenses Breakdown:
  1. Food : ₹3,000
  2. Shopping : ₹5,000
  3. Travel : ₹2,000
  4. Entertainment : ₹1,000
--------------------------------
Total Expenses        : ₹11,000
Remaining Balance     : ₹29,000
Savings Percentage    : 72.50%
--------------------------------
Budget Status: Great job! You saved 20% or more of your income.
================================
```

---

## 📸 CLI Screenshots

### 1. Monthly Expense Summary & Category Merging
![SpendWise Monthly Expense Summary](screenshots/01_expense_summary.png)

### 2. Input Validation & Overspent Alert
![SpendWise Input Validation and Overspent Alert](screenshots/02_validation_and_overspent.png)

---

## 🧪 Testing

- **Web Backend & Security Suite:** Verified Flask routes, category normalization, month switching & isolation, cross-visitor access blocking (`404` on foreign edit/delete), expired/invalid/missing session handling (`401`), CSV export, and input validation (`400`) across 10 automated test groups (all passing).
- **Live HTTP Server Check:** Verified `GET /`, `/static/css/style.css`, `/static/js/app.js`, and `/api/health` all return HTTP `200`.
- **CLI Regression Check:** Verified `python main.py` continues to run cleanly with exit code `0`.

---

## 🗺️ Development Roadmap

- **v1.0 – Basic Expense Tracker (CLI)** *(Completed)*: Interactive Python console tracker in `main.py`.
- **v2.0 – Flask Web Dashboard + Month Switching + Supabase PostgreSQL** *(Completed)*: Responsive web dashboard with Chart.js visualizations, anonymous session isolation, local SQLite fallback, and Render + Supabase deployment support.
- **v3.0 – User Accounts & Optional Cloud Sync**: Optional sign-in/registration so users can access their data across multiple devices.
- **v4.0 – Recurring Expenses & Category Budgets**: Set per-category spending caps and automatic monthly recurring bills.
- **v5.0 – Multi-Currency & Exportable PDF Reports**: Support multiple currencies and printable monthly PDF reports.

---

## 👤 Author

**Siddhi Shendkar**
- GitHub: [@Siddhi2695](https://github.com/Siddhi2695)
- Repository: [https://github.com/Siddhi2695/SpendWise](https://github.com/Siddhi2695/SpendWise)
- Project: **SpendWise – Personal Expense Tracker**
