def format_currency(amount):
    """Format a whole-number rupee amount with commas and clean negative sign."""
    if amount < 0:
        return f"-₹{abs(amount):,}"
    return f"₹{amount:,}"


def show_banner():
    """Display the SpendWise welcome banner."""
    print("================================")
    print("       Welcome to SpendWise")
    print("================================")
    print("Smart Expense Tracker")
    print("Manage your money. Save better!")


def get_valid_amount(prompt):
    """Ask for a non-negative whole number, retrying on invalid input."""
    while True:
        try:
            value = int(input(prompt))
            if value < 0:
                print("Please enter 0 or a positive number.")
            else:
                return value
        except ValueError:
            print("Invalid input! Please type whole numbers only (no letters or symbols).")


def collect_expenses():
    """Collect expense categories and amounts from the user into a dictionary."""
    expenses = {}
    total_expenses = 0

    print("--------------------------------")
    print("Enter your expenses one by one.")
    print("Type 'done' as the expense name when finished.")

    while True:
        expense_name = input("Expense name (or 'done'): ").strip()
        if expense_name.lower() == "done":
            break
        if expense_name == "":
            print("Expense name cannot be empty. Please try again.")
            continue

        # Normalize category casing so 'Food', 'food', and 'FOOD' match
        expense_name = expense_name.title()

        amount = get_valid_amount(f"Enter amount for {expense_name} (₹): ")

        if expense_name in expenses:
            expenses[expense_name] += amount
        else:
            expenses[expense_name] = amount

        total_expenses += amount
        print(
            f"  -> Saved! {expense_name}: {format_currency(expenses[expense_name])} "
            f"| Running total: {format_currency(total_expenses)}"
        )

    return expenses


def get_budget_status(monthly_income, total_expenses, remaining_balance, savings_percentage):
    """Return a budget feedback message based on income, expenses, balance, and savings."""
    if monthly_income == 0 and total_expenses == 0:
        return "Budget Status: No income or expenses recorded yet."
    elif remaining_balance < 0:
        return "Budget Status: Overspent! Your expenses are higher than your income."
    elif remaining_balance == 0:
        return "Budget Status: Break-even. You spent your entire income."
    elif savings_percentage >= 20:
        return "Budget Status: Great job! You saved 20% or more of your income."
    else:
        return "Budget Status: Good start! Try to save at least 20% next month."


def show_summary(user_name, monthly_income, expenses):
    """Calculate totals and print the full monthly financial summary."""
    total_expenses = sum(expenses.values())
    remaining_balance = monthly_income - total_expenses

    if monthly_income > 0:
        savings_percentage = (remaining_balance / monthly_income) * 100
    else:
        savings_percentage = 0

    print("--------------------------------")
    print(f"   Monthly Summary for {user_name}")
    print("--------------------------------")
    print(f"Monthly Income        : {format_currency(monthly_income)}")
    print(f"Expense Categories    : {len(expenses)}")
    print("--------------------------------")
    print("Expenses Breakdown:")

    if len(expenses) == 0:
        print("  No expenses entered.")
    else:
        item_number = 1
        for category, amount in expenses.items():
            print(f"  {item_number}. {category} : {format_currency(amount)}")
            item_number += 1

    print("--------------------------------")
    print(f"Total Expenses        : {format_currency(total_expenses)}")
    print(f"Remaining Balance     : {format_currency(remaining_balance)}")
    print(f"Savings Percentage    : {savings_percentage:.2f}%")
    print("--------------------------------")
    print(get_budget_status(monthly_income, total_expenses, remaining_balance, savings_percentage))
    print("================================")


def main():
    """Run the SpendWise expense tracker program."""
    show_banner()
    print("--------------------------------")
    user_name = input("Enter your name: ").strip()
    if user_name == "":
        user_name = "User"

    monthly_income = get_valid_amount("Enter your monthly income (₹): ")
    expenses = collect_expenses()
    show_summary(user_name, monthly_income, expenses)


# Start the program
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nProgram cancelled by user. Goodbye!")
