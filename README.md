# 💰 SpendWise – Smart Expense Tracker (v1.0)

**SpendWise** is a beginner-friendly Python console application that helps users track monthly income and expenses, calculate savings automatically, and receive instant budget feedback directly in the terminal.

---

## 📖 Project Overview

SpendWise v1.0 is built as a pure Python command-line application using only Python's built-in features (no external libraries required). Users enter their name, monthly income, and any number of expense categories interactively. SpendWise aggregates expenses by category, computes total spending, remaining balance, and savings percentage, and displays a formatted monthly financial summary.

---

## ✨ Features

- **Personalized Welcome & Summary:** Greets the user and generates a customized monthly report.
- **Unlimited Expense Entries:** Add as many expense entries as needed in a loop until typing `done`.
- **Smart Category Merging:** Automatically normalizes category names (for example, `Food`, `food`, and `FOOD` all become `Food`) and combines amounts under the same category.
- **Live Running Total:** Displays the updated category total and overall running expense total after each entry.
- **Input Validation & Error Handling:** Safely handles non-numeric input, negative numbers, and empty expense names without crashing.
- **Detailed Financial Summary:**
  - Monthly income and number of expense categories
  - Numbered breakdown of every expense category
  - Total expenses, formatted remaining balance (including clean negative balances like `-₹2,000`), and savings percentage rounded to 2 decimal places (`:.2f`)
- **Automated Budget Status Feedback:**
  - Alerts when expenses exceed income (overspent)
  - Identifies break-even budgets (`₹0` remaining)
  - Highlights healthy savings (`20%` or higher) and encourages improvement when below `20%`
  - Handles zero-income and zero-expense sessions gracefully

---

## 🛠️ Technologies Used

- **Language:** Python 3
- **Interface:** Command-Line Interface (CLI) / Terminal
- **Dependencies:** Python Standard Library only (no third-party packages required)

---

## 🧠 Python Concepts Implemented

SpendWise v1.0 demonstrates core Python fundamentals in a practical project:

- **Variables & Data Types:** `int`, `float`, `str`, and `bool`
- **Operators:**
  - Arithmetic (`+`, `-`, `*`, `/`)
  - Compound assignment (`+=`)
  - Comparison (`<`, `>`, `==`, `>=`)
  - Logical (`and`)
- **User Input & Output:** `input()`, `print()`, and formatted f-strings (`:.2f`, `:,`)
- **Control Flow:** `if / elif / else` conditional statements
- **Loops:** `while True` with `break` / `continue`, and `for` loops
- **Data Structures:** Dictionaries (`{}`) with `.items()` and key lookup
- **String Methods & Built-in Functions:** `.strip()`, `.lower()`, `.title()`, `int()`, `len()`, `sum()`, `abs()`
- **Error Handling:** `try / except ValueError`
- **Functions:** Modular design with `show_banner()`, `get_valid_amount()`, `collect_expenses()`, `get_budget_status()`, `show_summary()`, and `main()`

---

## 📁 Project Structure

```text
SpendWise/
├── main.py      # Main Python application containing all SpendWise v1.0 logic
└── README.md    # Project documentation
```

---

## ⚙️ Installation Instructions

1. **Ensure Python 3 is installed** on your system. Check by running:
   ```bash
   python --version
   ```
   *(On some Windows setups, you may use `py --version`.)*

2. **Clone or download the repository:**
   ```bash
   git clone <your-repository-url>
   cd SpendWise
   ```

No `pip install` steps or virtual environment dependencies are needed because the application uses only built-in Python features.

---

## ▶️ How to Run the Application

From inside the `SpendWise` project directory, run:

```bash
python main.py
```

*(Or `py main.py` on Windows if `python` is not mapped.)*

Follow the on-screen prompts:
1. Enter your name.
2. Enter your monthly income (non-negative whole number).
3. Enter each expense category name and amount one by one.
4. Type `done` when you have finished entering expenses to view your summary.

---

## 💻 Sample Output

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
  -> Saved! Food: ₹1500 | Running total: ₹1500
Expense name (or 'done'): Shopping
Enter amount for Shopping (₹): 5000
  -> Saved! Shopping: ₹5000 | Running total: ₹6500
Expense name (or 'done'): food
Enter amount for Food (₹): 1000
  -> Saved! Food: ₹2500 | Running total: ₹7500
Expense name (or 'done'): FOOD
Enter amount for Food (₹): 500
  -> Saved! Food: ₹3000 | Running total: ₹8000
Expense name (or 'done'): Travel
Enter amount for Travel (₹): 2000
  -> Saved! Travel: ₹2000 | Running total: ₹10000
Expense name (or 'done'): Entertainment
Enter amount for Entertainment (₹): 1000
  -> Saved! Entertainment: ₹1000 | Running total: ₹11000
Expense name (or 'done'): done
--------------------------------
   Monthly Summary for Aarav
--------------------------------
Monthly Income        : ₹40000
Expense Categories    : 4
--------------------------------
Expenses Breakdown:
  1. Food : ₹3000
  2. Shopping : ₹5000
  3. Travel : ₹2000
  4. Entertainment : ₹1000
--------------------------------
Total Expenses        : ₹11000
Remaining Balance     : ₹29,000
Savings Percentage    : 72.50%
--------------------------------
Budget Status: Great job! You saved 20% or more of your income.
================================
```

---

## 🧪 Testing Information

SpendWise v1.0 has been verified across **5 end-to-end regression test scenarios** (all passing with exit code `0`):

1. **Healthy Savings & Mixed-Case Category Merging:** Verified `Food`, `food`, and `FOOD` combine into a single `Food` total and display savings ≥ `20%` (`72.50%`).
2. **Input Validation & Decimal Rounding:** Verified empty name fallback (`User`), invalid text (`abc`, `xyz`), negative numbers (`-500`, `-100`), empty expense names, and repeating-decimal rounding (`66.67%`).
3. **Break-Even Budget:** Verified `₹0` remaining balance (`0.00%` savings) triggers the break-even status message.
4. **Overspent Budget:** Verified negative balance formatting (`-₹2,000`, `-20.00%`) and the overspending warning message.
5. **Zero Income & Zero Expenses:** Verified `0` income with `done` entered immediately avoids division by zero and reports `"No income or expenses recorded yet."`.

---

## 🚀 Future Enhancements

Planned ideas for future versions of SpendWise:

- **Persistent Storage:** Save monthly summaries and expense history to `.txt`, `.csv`, or `.json` files.
- **Category Insights:** Highlight the highest spending category and percentage share per category.
- **Decimal Currency Support:** Support paise/decimal amounts using `float`.
- **Interactive Menu:** Add menu options to view, edit, or delete expenses during a session.

---

## 👤 Author

**[Your Name]**
- GitHub: [@your-username](https://github.com/your-username)
- Project: **SpendWise – Smart Expense Tracker**

