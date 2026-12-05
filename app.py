import csv
import io
import os
import re
from datetime import datetime, timezone
from functools import wraps

from flask import Flask, Response, g, jsonify, make_response, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

# Secret key is only needed if Flask's signed cookie features are used;
# SpendWise uses opaque SHA-256-hashed random tokens stored in DB.
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY") or os.urandom(32)
app.config["JSON_SORT_KEYS"] = False

SESSION_COOKIE_NAME = "spendwise_session"
SESSION_MAX_AGE_SECONDS = db.SESSION_LIFETIME_DAYS * 24 * 60 * 60
MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
MAX_AMOUNT = 1_000_000_000


def current_month_key():
    """Return current YYYY-MM string."""
    return datetime.now(timezone.utc).strftime("%Y-%m")


def format_currency(amount):
    """Format a whole-number rupee amount with commas and clean negative sign."""
    if amount < 0:
        return f"-₹{abs(amount):,}"
    return f"₹{amount:,}"


def get_budget_status(monthly_income, total_expenses, remaining_balance, savings_percentage):
    """Return structured budget status matching SpendWise CLI rules."""
    if monthly_income == 0 and total_expenses == 0:
        return {
            "code": "empty",
            "label": "No Data Yet",
            "message": "Budget Status: No income or expenses recorded yet.",
            "tone": "neutral",
        }
    if remaining_balance < 0:
        return {
            "code": "overspent",
            "label": "Overspent",
            "message": "Budget Status: Overspent! Your expenses are higher than your income.",
            "tone": "danger",
        }
    if remaining_balance == 0:
        return {
            "code": "break_even",
            "label": "Break-Even",
            "message": "Budget Status: Break-even. You spent your entire income.",
            "tone": "warning",
        }
    if savings_percentage >= 20:
        return {
            "code": "healthy",
            "label": "On Track (20%+)",
            "message": "Budget Status: Great job! You saved 20% or more of your income.",
            "tone": "success",
        }
    return {
        "code": "low_savings",
        "label": "Needs Boost (<20%)",
        "message": "Budget Status: Good start! Try to save at least 20% next month.",
        "tone": "info",
    }


def validate_month_key(raw_month):
    """Validate YYYY-MM format and return (month_key, error_message)."""
    if raw_month is None:
        return current_month_key(), None
    if not isinstance(raw_month, str):
        return None, "Month must be in YYYY-MM format."
    cleaned = raw_month.strip()
    if not MONTH_PATTERN.match(cleaned):
        return None, "Invalid month format. Please use YYYY-MM (for example, 2026-12)."
    return cleaned, None


def parse_integer_amount(raw_value, field_label, min_value=0):
    """Parse and validate whole-number currency values safely."""
    if isinstance(raw_value, bool) or raw_value is None:
        return None, f"{field_label} must be a whole number."
    if isinstance(raw_value, int):
        value = raw_value
    elif isinstance(raw_value, float):
        if not raw_value.is_integer():
            return None, f"{field_label} must be a whole number (no decimals)."
        value = int(raw_value)
    elif isinstance(raw_value, str):
        cleaned = raw_value.strip().replace(",", "")
        if not cleaned or not re.fullmatch(r"-?\d+", cleaned):
            return None, f"{field_label} must contain whole numbers only."
        value = int(cleaned)
    else:
        return None, f"{field_label} must be a whole number."

    if value < min_value:
        if min_value == 0:
            return None, f"{field_label} cannot be negative."
        return None, f"{field_label} must be at least ₹{min_value:,}."
    if value > MAX_AMOUNT:
        return None, f"{field_label} cannot exceed ₹{MAX_AMOUNT:,}."
    return value, None


def normalize_category(raw_category):
    """Normalize category name (Food, food, FOOD -> Food) matching CLI rules."""
    if not isinstance(raw_category, str):
        return None, "Expense category must be text."
    cleaned = " ".join(raw_category.strip().split())
    if not cleaned:
        return None, "Expense category cannot be empty."
    if len(cleaned) > 40:
        return None, "Expense category must be 40 characters or fewer."
    return cleaned.title(), None


def normalize_display_name(raw_name):
    """Normalize visitor display name cleanly."""
    if not isinstance(raw_name, str):
        return "User"
    cleaned = " ".join(raw_name.strip().split())
    if not cleaned:
        return "User"
    return cleaned[:50]


def normalize_note(raw_note):
    """Clean optional short expense note."""
    if not isinstance(raw_note, str):
        return ""
    return " ".join(raw_note.strip().split())[:100]


def is_https_request():
    """Detect HTTPS locally or behind Render / Vercel reverse proxies."""
    if db.IS_VERCEL or db.IS_RENDER:
        return True
    proto_header = request.headers.get("X-Forwarded-Proto", "")
    first_proto = proto_header.split(",")[0].strip().lower()
    return request.is_secure or first_proto == "https"


def set_session_cookie(response, raw_token):
    """Attach secure HttpOnly anonymous session cookie."""
    response.set_cookie(
        SESSION_COOKIE_NAME,
        raw_token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        samesite="Lax",
        secure=is_https_request(),
        path="/",
    )
    return response


def build_dashboard_payload(visitor, month_key):
    """Assemble full scoped dashboard state for one visitor and one month."""
    monthly_income = db.get_monthly_income(visitor["id"], month_key)
    expense_entries = db.list_expenses(visitor["id"], month_key)

    category_totals = {}
    for entry in expense_entries:
        cat = entry["category"]
        category_totals[cat] = category_totals.get(cat, 0) + int(entry["amount"])

    sorted_categories = sorted(
        category_totals.items(),
        key=lambda item: (-item[1], item[0]),
    )

    total_expenses = sum(category_totals.values())
    remaining_balance = monthly_income - total_expenses
    savings_percentage = (
        round((remaining_balance / monthly_income) * 100, 2)
        if monthly_income > 0
        else 0.0
    )

    status = get_budget_status(
        monthly_income, total_expenses, remaining_balance, savings_percentage
    )

    category_breakdown = [
        {
            "category": cat,
            "amount": amt,
            "formatted_amount": format_currency(amt),
            "share_percentage": round((amt / total_expenses) * 100, 1)
            if total_expenses > 0
            else 0.0,
        }
        for cat, amt in sorted_categories
    ]

    formatted_entries = [
        {
            "id": entry["id"],
            "month_key": entry["month_key"],
            "category": entry["category"],
            "amount": int(entry["amount"]),
            "formatted_amount": format_currency(int(entry["amount"])),
            "note": entry["note"],
            "created_at": entry["created_at"],
        }
        for entry in expense_entries
    ]

    months_raw = db.list_visitor_months_raw(visitor["id"])
    months_history = []
    seen_months = set()
    for m in months_raw:
        seen_months.add(m["month_key"])
        m_inc = m["monthly_income"]
        m_exp = m["total_expenses"]
        m_bal = m_inc - m_exp
        m_pct = round((m_bal / m_inc) * 100, 2) if m_inc > 0 else 0.0
        m_status = get_budget_status(m_inc, m_exp, m_bal, m_pct)
        months_history.append(
            {
                "month_key": m["month_key"],
                "monthly_income": m_inc,
                "formatted_income": format_currency(m_inc),
                "total_expenses": m_exp,
                "formatted_expenses": format_currency(m_exp),
                "remaining_balance": m_bal,
                "formatted_balance": format_currency(m_bal),
                "savings_percentage": m_pct,
                "entry_count": m["entry_count"],
                "status": m_status,
            }
        )

    if month_key not in seen_months:
        months_history.insert(
            0,
            {
                "month_key": month_key,
                "monthly_income": 0,
                "formatted_income": format_currency(0),
                "total_expenses": 0,
                "formatted_expenses": format_currency(0),
                "remaining_balance": 0,
                "formatted_balance": format_currency(0),
                "savings_percentage": 0.0,
                "entry_count": 0,
                "status": get_budget_status(0, 0, 0, 0.0),
            },
        )
        months_history.sort(key=lambda item: item["month_key"], reverse=True)

    return {
        "session": {
            "visitor_id_prefix": visitor["id"][:8],
            "display_name": visitor["display_name"],
            "expires_at": visitor["expires_at"],
            "lifetime_days": db.SESSION_LIFETIME_DAYS,
            "storage_mode": db.get_storage_mode(),
        },
        "active_month": month_key,
        "summary": {
            "monthly_income": monthly_income,
            "formatted_income": format_currency(monthly_income),
            "total_expenses": total_expenses,
            "formatted_expenses": format_currency(total_expenses),
            "remaining_balance": remaining_balance,
            "formatted_balance": format_currency(remaining_balance),
            "savings_percentage": savings_percentage,
            "category_count": len(category_breakdown),
            "entry_count": len(formatted_entries),
            "status": status,
        },
        "categories": category_breakdown,
        "expenses": formatted_entries,
        "months_history": months_history,
    }


def require_visitor(fn):
    """Ensure API requests carry a valid, unexpired anonymous session cookie."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        raw_token = request.cookies.get(SESSION_COOKIE_NAME)
        visitor, state = db.get_visitor_by_token(raw_token)
        if visitor is None:
            if state == "expired":
                msg = (
                    "Your anonymous session has expired after inactivity. "
                    "Start a new anonymous session to continue."
                )
            elif state == "invalid":
                msg = (
                    "Your anonymous session is no longer recognized (browser data or "
                    "session may have been cleared). Start a new anonymous session."
                )
            else:
                msg = "No active anonymous session found. Start or refresh your session."
            return jsonify({"error": msg, "session_expired": True, "reason": state}), 401

        g.visitor = visitor
        g.raw_token = raw_token
        return fn(*args, **kwargs)

    return wrapper


@app.before_request
def open_db_request_scope():
    """Reuse a single DB connection across all queries in one HTTP request."""
    db.begin_request_scope()


@app.teardown_appcontext
def close_db_request_scope(_exc):
    """Ensure any request-scoped DB connection is closed cleanly."""
    db.end_request_scope()


@app.after_request
def add_security_headers(response):
    """Apply baseline security and anti-caching headers."""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/", methods=["GET"])
def index():
    """Render the SpendWise dashboard and establish/refresh anonymous session."""
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    visitor, state = db.get_visitor_by_token(raw_token)

    session_notice = None
    token_to_set = raw_token

    if visitor is None:
        visitor, token_to_set = db.create_visitor()
        if state == "expired":
            session_notice = "expired"
        elif state == "invalid":
            session_notice = "invalid"
        else:
            session_notice = "new"

    resp = make_response(
        render_template(
            "index.html",
            default_month=current_month_key(),
            session_notice=session_notice,
            storage_mode=db.get_storage_mode(),
            session_days=db.SESSION_LIFETIME_DAYS,
        )
    )
    set_session_cookie(resp, token_to_set)
    return resp


@app.route("/api/health", methods=["GET"])
def api_health():
    """Health check endpoint verifying active database connectivity."""
    db_ok, err_type = db.ping_database()
    status_code = 200 if db_ok else 503
    return (
        jsonify(
            {
                "status": "ok" if db_ok else "degraded",
                "storage_mode": db.get_storage_mode(),
                "database": "connected" if db_ok else f"unreachable ({err_type})",
            }
        ),
        status_code,
    )


@app.route("/api/session/start", methods=["POST"])
def api_session_start():
    """Issue a brand-new anonymous session (used for recovery or manual reset)."""
    old_token = request.cookies.get(SESSION_COOKIE_NAME)
    if old_token:
        old_visitor, _ = db.get_visitor_by_token(old_token)
        if old_visitor is not None:
            db.delete_visitor(old_visitor["id"])

    visitor, new_token = db.create_visitor()
    month_key, err = validate_month_key(request.args.get("month"))
    if err:
        month_key = current_month_key()

    payload = build_dashboard_payload(visitor, month_key)
    payload["message"] = "Started a fresh anonymous SpendWise session."
    resp = make_response(jsonify(payload), 201)
    set_session_cookie(resp, new_token)
    return resp


@app.route("/api/dashboard", methods=["GET"])
@require_visitor
def api_dashboard():
    """Return dashboard data for the active anonymous visitor and selected month."""
    month_key, err = validate_month_key(request.args.get("month"))
    if err:
        return jsonify({"error": err}), 400

    payload = build_dashboard_payload(g.visitor, month_key)
    resp = make_response(jsonify(payload))
    set_session_cookie(resp, g.raw_token)
    return resp


@app.route("/api/budget", methods=["POST", "PUT"])
@require_visitor
def api_update_budget():
    """Save or update visitor display name and monthly income for a month."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be valid JSON."}), 400

    month_key, err = validate_month_key(data.get("month"))
    if err:
        return jsonify({"error": err}), 400

    monthly_income, err = parse_integer_amount(
        data.get("monthly_income"), "Monthly income", min_value=0
    )
    if err:
        return jsonify({"error": err}), 400

    if "display_name" in data:
        display_name = normalize_display_name(data.get("display_name"))
        db.update_visitor_name(g.visitor["id"], display_name)
        g.visitor["display_name"] = display_name

    db.upsert_monthly_income(g.visitor["id"], month_key, monthly_income)
    payload = build_dashboard_payload(g.visitor, month_key)
    payload["message"] = f"Saved budget settings for {month_key}."
    resp = make_response(jsonify(payload))
    set_session_cookie(resp, g.raw_token)
    return resp


@app.route("/api/expenses", methods=["POST"])
@require_visitor
def api_add_expense():
    """Add a new expense entry for the active visitor and selected month."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be valid JSON."}), 400

    month_key, err = validate_month_key(data.get("month"))
    if err:
        return jsonify({"error": err}), 400

    category, err = normalize_category(data.get("category"))
    if err:
        return jsonify({"error": err}), 400

    amount, err = parse_integer_amount(data.get("amount"), "Expense amount", min_value=1)
    if err:
        return jsonify({"error": err}), 400

    note = normalize_note(data.get("note"))
    db.add_expense(g.visitor["id"], month_key, category, amount, note)

    payload = build_dashboard_payload(g.visitor, month_key)
    payload["message"] = f"Added {category} ({format_currency(amount)}) to {month_key}."
    resp = make_response(jsonify(payload), 201)
    set_session_cookie(resp, g.raw_token)
    return resp


@app.route("/api/expenses/<int:expense_id>", methods=["PUT"])
@require_visitor
def api_edit_expense(expense_id):
    """Update an existing expense belonging strictly to the active visitor."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be valid JSON."}), 400

    category, err = normalize_category(data.get("category"))
    if err:
        return jsonify({"error": err}), 400

    amount, err = parse_integer_amount(data.get("amount"), "Expense amount", min_value=1)
    if err:
        return jsonify({"error": err}), 400

    note = normalize_note(data.get("note"))
    updated = db.update_expense(g.visitor["id"], expense_id, category, amount, note)
    if updated is None:
        return jsonify({"error": "Expense entry not found."}), 404

    payload = build_dashboard_payload(g.visitor, updated["month_key"])
    payload["message"] = f"Updated {category} ({format_currency(amount)})."
    resp = make_response(jsonify(payload))
    set_session_cookie(resp, g.raw_token)
    return resp


@app.route("/api/expenses/<int:expense_id>", methods=["DELETE"])
@require_visitor
def api_delete_expense(expense_id):
    """Delete an expense belonging strictly to the active visitor."""
    month_key, err = validate_month_key(request.args.get("month"))
    if err:
        return jsonify({"error": err}), 400

    deleted = db.delete_expense(g.visitor["id"], expense_id)
    if not deleted:
        return jsonify({"error": "Expense entry not found."}), 404

    payload = build_dashboard_payload(g.visitor, month_key)
    payload["message"] = "Expense entry deleted."
    resp = make_response(jsonify(payload))
    set_session_cookie(resp, g.raw_token)
    return resp


def _csv_safe(value):
    """Neutralize spreadsheet formula prefixes (=, +, -, @) in CSV exports."""
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@"):
        return "'" + text
    return text


@app.route("/api/export", methods=["GET"])
@require_visitor
def api_export_csv():
    """Download the active visitor's selected month report as CSV."""
    month_key, err = validate_month_key(request.args.get("month"))
    if err:
        return jsonify({"error": err}), 400

    payload = build_dashboard_payload(g.visitor, month_key)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["SpendWise Monthly Report", _csv_safe(month_key)])
    writer.writerow(["Name", _csv_safe(g.visitor["display_name"])])
    writer.writerow(["Monthly Income (INR)", payload["summary"]["monthly_income"]])
    writer.writerow(["Total Expenses (INR)", payload["summary"]["total_expenses"]])
    writer.writerow(["Remaining Balance (INR)", payload["summary"]["remaining_balance"]])
    writer.writerow(["Savings Percentage (%)", payload["summary"]["savings_percentage"]])
    writer.writerow(["Budget Status", _csv_safe(payload["summary"]["status"]["message"])])
    writer.writerow([])
    writer.writerow(["Entry ID", "Month", "Category", "Amount (INR)", "Note", "Created At (UTC)"])

    for entry in payload["expenses"]:
        writer.writerow(
            [
                entry["id"],
                entry["month_key"],
                _csv_safe(entry["category"]),
                entry["amount"],
                _csv_safe(entry["note"]),
                entry["created_at"],
            ]
        )

    csv_bytes = output.getvalue().encode("utf-8-sig")
    resp = Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="spendwise_{month_key}.csv"',
            "Cache-Control": "no-store",
        },
    )
    return resp


@app.errorhandler(404)
def handle_not_found(_err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "API endpoint not found."}), 404
    return make_response(
        render_template(
            "index.html",
            default_month=current_month_key(),
            session_notice=None,
            storage_mode=db.get_storage_mode(),
            session_days=db.SESSION_LIFETIME_DAYS,
        ),
        404,
    )


@app.errorhandler(500)
def handle_server_error(_err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "An unexpected server error occurred."}), 500
    return "An unexpected server error occurred.", 500


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)

