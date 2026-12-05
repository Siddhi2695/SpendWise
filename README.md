# 💰 SpendWise – Personal Expense Tracker (v1.0)

![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python&logoColor=white)
![Version](https://img.shields.io/badge/Version-1.0-brightgreen)
![Dependencies](https://img.shields.io/badge/Dependencies-None%20(Standard%20Library)-success)
![Interface](https://img.shields.io/badge/Interface-CLI-lightgrey)

**SpendWise** is a clean, beginner-friendly Python console application designed to help individuals track monthly income and expenses, monitor savings percentage, and receive instant budget feedback directly in the terminal.

---

## 📖 Project Overview

SpendWise v1.0 is built entirely with Python's built-in standard features—no third-party packages or `requirements.txt` are needed. Users interactively enter their name, monthly income, and any number of expenses. SpendWise automatically normalizes and merges duplicate categories, validates every numeric input against typos or negative numbers, and generates a neatly formatted monthly financial report.

---

## ✨ Features

- **Personalized Session & Report:** Greets the user by name (defaulting to `User` if left blank) and prints a customized monthly summary.
- **Unlimited Expense Entries:** Add as many expenses as needed in a loop until typing `done` (case-insensitive).
- **Smart Category Normalization & Merging:** Automatically converts category names with `.title()` so `Food`, `food`, and `FOOD` merge into a single `Food` total.
- **Live Running Totals:** Displays updated category and overall running totals in real time after every expense entry.
- **Robust Input Validation:** Uses `try / except ValueError` to reject non-numeric inputs and negative values without crashing, and prevents blank category names.
- **Consistent Currency & Percentage Formatting:** Formats all rupee amounts with thousands commas (e.g., `₹40,000`, `₹3,000`, `-₹2,000`) and displays savings percentages rounded to 2 decimal places (`:.2f`).
- **Automated Budget Status Feedback:**
  - Handles zero-income and zero-expense sessions cleanly
  - Warns when expenses exceed income (overspent)
  - Detects break-even budgets (`₹0` remaining)
  - Rewards savings of `20%` or higher and encourages improvement when below `20%`
- **Graceful Exit:** Handles `Ctrl+C` (`KeyboardInterrupt`) cleanly without printing a traceback.

---

## 🛠️ Technologies Used

- **Language:** Python 3
- **Interface:** Command-Line Interface (CLI)
- **External Dependencies:** None — uses **Python Standard Library only** (no `requirements.txt` required)

---

## 🧠 Python Concepts Implemented

SpendWise v1.0 puts core Python programming fundamentals into practice:

- **Variables & Data Types:** `int`, `float`, `str`, `bool`
- **Operators:** Arithmetic (`+`, `-`, `*`, `/`), compound assignment (`+=`), comparison (`<`, `>`, `==`, `>=`), and logical (`and`)
- **Formatted Output:** f-strings with numeric formatting (`:,` and `:.2f`)
- **Control Flow & Loops:** `if / elif / else`, `while True` with `break` / `continue`, and `for` loops
- **Data Structures:** Dictionaries (`{}`) with `.items()`, `.values()`, and key membership checks (`in`)
- **String Methods & Built-ins:** `.strip()`, `.lower()`, `.title()`, `int()`, `len()`, `sum()`, `abs()`
- **Exception Handling:** `try / except ValueError` and `KeyboardInterrupt`
- **Modular Functions:** `format_currency()`, `show_banner()`, `get_valid_amount()`, `collect_expenses()`, `get_budget_status()`, `show_summary()`, and `main()` with `if __name__ == "__main__":`

---

## 📁 Project Structure

```text
SpendWise/
├── screenshots/
│   ├── 01_expense_summary.png          # Healthy savings & category merging demo
│   └── 02_validation_and_overspent.png # Input validation & overspent alert demo
├── .gitignore                          # Excludes Python cache, virtualenvs & IDE files
├── main.py                             # Main SpendWise v1.0 console application
└── README.md                           # Project documentation
```

---

## ⚙️ Installation Instructions

1. **Verify Python 3 is installed:**
   ```bash
   python --version
   ```
   *(On some Windows setups, use `py --version`.)*

2. **Clone the repository:**
   ```bash
   git clone https://github.com/Siddhi2695/SpendWise.git
   cd SpendWise
   ```

> **Note:** This project uses **only Python's built-in standard library**. No external dependencies or `pip install` steps are required.

---

## ▶️ Execution Instructions

Run the application from the `SpendWise` directory:

```bash
python main.py
```

*(Or `py main.py` on Windows if `python` is not on your PATH.)*

Follow the interactive prompts:
1. Enter your name.
2. Enter your monthly income (non-negative whole number).
3. Enter each expense category and amount one by one.
4. Type `done` when finished to display your full monthly summary and budget status.

---

## 💻 Sample Terminal Output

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
Enter your expenses one by one.
Type 'done' as the expense name when finished.
Expense name (or 'done'): Food
Enter amount for Food (₹): 1500
  -> Saved! Food: ₹1,500 | Running total: ₹1,500
Expense name (or 'done'): Shopping
Enter amount for Shopping (₹): 5000
  -> Saved! Shopping: ₹5,000 | Running total: ₹6,500
Expense name (or 'done'): food
Enter amount for Food (₹): 1000
  -> Saved! Food: ₹2,500 | Running total: ₹7,500
Expense name (or 'done'): FOOD
Enter amount for Food (₹): 500
  -> Saved! Food: ₹3,000 | Running total: ₹8,000
Expense name (or 'done'): Travel
Enter amount for Travel (₹): 2000
  -> Saved! Travel: ₹2,000 | Running total: ₹10,000
Expense name (or 'done'): Entertainment
Enter amount for Entertainment (₹): 1000
  -> Saved! Entertainment: ₹1,000 | Running total: ₹11,000
Expense name (or 'done'): done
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

## 📸 Screenshots

### 1. Monthly Expense Summary & Category Merging
![SpendWise Monthly Expense Summary](screenshots/01_expense_summary.png)

### 2. Input Validation & Overspent Alert
![SpendWise Input Validation and Overspent Alert](screenshots/02_validation_and_overspent.png)

---

## 🧪 Testing

SpendWise v1.0 has been verified across **5 end-to-end regression scenarios** (all passing with exit code `0`):

1. **Healthy Savings & Case-Insensitive Category Merging:** `Food`, `food`, and `FOOD` combine into `Food : ₹3,000` with `72.50%` savings.
2. **Input Validation & Repeating-Decimal Rounding:** Rejects non-numeric text (`abc`, `xyz`), negative numbers (`-500`), and blank expense names; formats repeating decimals cleanly (`66.67%`).
3. **Break-Even Budget:** `₹0` remaining balance (`0.00%` savings) triggers the break-even message.
4. **Overspent Budget:** Negative balance displays as `-₹2,000` (`-20.00%`) with the overspending warning.
5. **Zero Income & Zero Expenses:** Entering `0` income and `done` immediately avoids division by zero and reports `"No income or expenses recorded yet."`.

---

## 🗺️ Development Roadmap & Future Enhancements

- **v1.0 – Basic Expense Tracker** *(Completed)*: Interactive CLI expense tracker with validation, category normalization, formatted summary, and budget feedback.
- **v2.0 – JSON-based Data Storage**: Save and load monthly income and expense records persistently using JSON files.
- **v3.0 – Object-Oriented Programming**: Refactor transactions, budgets, and reports into structured Python classes (`Expense`, `BudgetTracker`).
- **v4.0 – Database Integration**: Store multi-month transaction history using SQLite (`sqlite3`) for filtering and trend comparisons.
- **v5.0 – GUI Application**: Build an interactive desktop interface (e.g., with `Tkinter`) featuring visual charts and category breakdowns.

---

## 👤 Author

**Siddhi Shendkar**
- GitHub: [@Siddhi2695](https://github.com/Siddhi2695)
- Repository: [https://github.com/Siddhi2695/SpendWise](https://github.com/Siddhi2695/SpendWise)
- Project: **SpendWise – Personal Expense Tracker**
