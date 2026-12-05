import hashlib
import os
import secrets
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

RAW_DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
if RAW_DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + RAW_DATABASE_URL[len("postgres://") :]
else:
    DATABASE_URL = RAW_DATABASE_URL

IS_POSTGRES = bool(DATABASE_URL)
IS_VERCEL = os.environ.get("VERCEL") == "1"
IS_RENDER = bool(os.environ.get("RENDER"))

if IS_VERCEL and not IS_POSTGRES:
    SQLITE_PATH = "/tmp/spendwise_local.db"
else:
    SQLITE_PATH = os.path.join(BASE_DIR, "spendwise_local.db")

SESSION_LIFETIME_DAYS = 90
_schema_lock = threading.Lock()
_schema_ready = False
_request_conn_holder = ContextVar("_request_conn_holder", default=None)


def utc_now():
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_iso():
    """Return current UTC timestamp in ISO-8601 format."""
    return utc_now().isoformat()


def utc_future_iso(days):
    """Return UTC ISO-8601 timestamp N days in the future."""
    return (utc_now() + timedelta(days=days)).isoformat()


def hash_token(raw_token):
    """Hash a session token with SHA-256 so raw tokens are never stored in DB."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def get_storage_mode():
    """Describe active database backend for diagnostics/UI badge."""
    if IS_POSTGRES:
        return "postgres"
    if IS_VERCEL or IS_RENDER:
        return "ephemeral_tmp"
    return "sqlite"


def _adapt_sql(sql):
    """Convert SQLite '?' placeholders to PostgreSQL '%s' when needed."""
    if IS_POSTGRES:
        return sql.replace("?", "%s")
    return sql


def begin_request_scope():
    """Enable per-request connection reuse to avoid repeated TLS handshakes."""
    if _request_conn_holder.get() is None:
        _request_conn_holder.set({"conn": None})


def end_request_scope():
    """Close any connection opened during the current HTTP request."""
    holder = _request_conn_holder.get()
    if holder is not None:
        conn = holder.get("conn")
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
            holder["conn"] = None
        _request_conn_holder.set(None)


def _open_raw_connection():
    """Create a new database connection for PostgreSQL or SQLite."""
    if IS_POSTGRES:
        import psycopg
        from psycopg.rows import dict_row

        connect_kwargs = {
            "row_factory": dict_row,
            "prepare_threshold": None,
            "connect_timeout": 10,
        }
        if "sslmode=" not in DATABASE_URL.lower():
            connect_kwargs["sslmode"] = "require"

        return psycopg.connect(DATABASE_URL, **connect_kwargs)

    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _safe_rollback(conn):
    """Roll back safely even if the underlying socket already dropped."""
    try:
        if not getattr(conn, "closed", False):
            conn.rollback()
    except Exception:
        pass


@contextmanager
def get_connection():
    """Provide a database connection, reusing one per HTTP request when active."""
    if IS_RENDER and not IS_POSTGRES:
        raise RuntimeError(
            "DATABASE_URL must be configured when running on Render so data persists."
        )

    holder = _request_conn_holder.get()
    if holder is not None:
        conn = holder.get("conn")
        if conn is None or getattr(conn, "closed", False):
            conn = _open_raw_connection()
            holder["conn"] = conn
        try:
            yield conn
            conn.commit()
        except Exception:
            _safe_rollback(conn)
            try:
                conn.close()
            except Exception:
                pass
            holder["conn"] = None
            raise
        return

    conn = _open_raw_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        _safe_rollback(conn)
        raise
    finally:
        try:
            conn.close()
        except Exception:
            pass


def ensure_schema():
    """Create tables idempotently once per process (safe for serverless cold starts)."""
    global _schema_ready
    if _schema_ready:
        return

    with _schema_lock:
        if _schema_ready:
            return

        id_column = "SERIAL PRIMARY KEY" if IS_POSTGRES else "INTEGER PRIMARY KEY AUTOINCREMENT"

        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS visitors (
                    id TEXT PRIMARY KEY,
                    token_hash TEXT UNIQUE NOT NULL,
                    display_name TEXT NOT NULL DEFAULT 'User',
                    created_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                )
                """
            )
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS monthly_budgets (
                    id {id_column},
                    visitor_id TEXT NOT NULL REFERENCES visitors(id) ON DELETE CASCADE,
                    month_key TEXT NOT NULL,
                    monthly_income INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    UNIQUE(visitor_id, month_key)
                )
                """
            )
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS expenses (
                    id {id_column},
                    visitor_id TEXT NOT NULL REFERENCES visitors(id) ON DELETE CASCADE,
                    month_key TEXT NOT NULL,
                    category TEXT NOT NULL,
                    amount INTEGER NOT NULL,
                    note TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """
            )
            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_expenses_visitor_month
                ON expenses (visitor_id, month_key)
                """
            )
            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_budgets_visitor_month
                ON monthly_budgets (visitor_id, month_key)
                """
            )

        _schema_ready = True


def ping_database():
    """Check database connectivity safely without exposing credentials."""
    try:
        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.fetchone()
        return True, None
    except Exception as exc:
        return False, type(exc).__name__


def verify_database():
    """Ensure schema exists and inspect tables, constraints, and indexes safely."""
    ensure_schema()
    expected = {"visitors", "monthly_budgets", "expenses"}
    with get_connection() as conn:
        cur = conn.cursor()
        if IS_POSTGRES:
            cur.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                """
            )
            found = {row["table_name"] for row in cur.fetchall()}

            cur.execute(
                """
                SELECT table_name, constraint_type
                FROM information_schema.table_constraints
                WHERE table_schema = 'public'
                  AND table_name IN ('visitors', 'monthly_budgets', 'expenses')
                """
            )
            constraints = [
                f"{r['table_name']}:{r['constraint_type']}" for r in cur.fetchall()
            ]

            cur.execute(
                """
                SELECT indexname
                FROM pg_indexes
                WHERE schemaname = 'public'
                  AND tablename IN ('visitors', 'monthly_budgets', 'expenses')
                """
            )
            indexes = sorted(r["indexname"] for r in cur.fetchall())
        else:
            cur.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            found = {row["name"] for row in cur.fetchall()}
            constraints = []
            cur.execute("SELECT name FROM sqlite_master WHERE type = 'index'")
            indexes = sorted(
                r["name"]
                for r in cur.fetchall()
                if not r["name"].startswith("sqlite_autoindex_")
            )

    missing = sorted(expected - found)
    return {
        "storage_mode": get_storage_mode(),
        "tables_present": sorted(expected & found),
        "tables_missing": missing,
        "constraints": sorted(constraints),
        "indexes": indexes,
        "ok": len(missing) == 0,
    }


def _row_to_dict(row):
    if row is None:
        return None
    return dict(row)


def create_visitor(display_name="User"):
    """Create a new anonymous visitor profile and return (visitor_dict, raw_token)."""
    ensure_schema()
    visitor_id = str(uuid.uuid4())
    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_token(raw_token)
    now_iso = utc_now_iso()
    expires_iso = utc_future_iso(SESSION_LIFETIME_DAYS)

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                INSERT INTO visitors (id, token_hash, display_name, created_at, last_seen_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """
            ),
            (visitor_id, token_hash, display_name, now_iso, now_iso, expires_iso),
        )

    visitor = {
        "id": visitor_id,
        "display_name": display_name,
        "created_at": now_iso,
        "last_seen_at": now_iso,
        "expires_at": expires_iso,
    }
    return visitor, raw_token


def get_visitor_by_token(raw_token):
    """Look up an anonymous visitor by raw cookie token and verify expiration."""
    ensure_schema()
    if not raw_token:
        return None, "missing"

    token_hash = hash_token(raw_token)
    now_iso = utc_now_iso()

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                SELECT id, display_name, created_at, last_seen_at, expires_at
                FROM visitors
                WHERE token_hash = ?
                """
            ),
            (token_hash,),
        )
        row = _row_to_dict(cur.fetchone())
        if row is None:
            return None, "invalid"

        if row["expires_at"] <= now_iso:
            cur.execute(_adapt_sql("DELETE FROM visitors WHERE id = ?"), (row["id"],))
            return None, "expired"

        new_expires = utc_future_iso(SESSION_LIFETIME_DAYS)
        cur.execute(
            _adapt_sql(
                """
                UPDATE visitors
                SET last_seen_at = ?, expires_at = ?
                WHERE id = ?
                """
            ),
            (now_iso, new_expires, row["id"]),
        )
        row["last_seen_at"] = now_iso
        row["expires_at"] = new_expires
        return row, "active"


def update_visitor_name(visitor_id, display_name):
    """Update the display name for a specific visitor."""
    ensure_schema()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            _adapt_sql("UPDATE visitors SET display_name = ? WHERE id = ?"),
            (display_name, visitor_id),
        )


def delete_visitor(visitor_id):
    """Delete an anonymous visitor and cascade-delete all their records."""
    ensure_schema()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(_adapt_sql("DELETE FROM visitors WHERE id = ?"), (visitor_id,))


def get_monthly_income(visitor_id, month_key):
    """Fetch stored monthly income for a visitor and month (0 if not set yet)."""
    ensure_schema()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                SELECT monthly_income
                FROM monthly_budgets
                WHERE visitor_id = ? AND month_key = ?
                """
            ),
            (visitor_id, month_key),
        )
        row = _row_to_dict(cur.fetchone())
        return int(row["monthly_income"]) if row else 0


def upsert_monthly_income(visitor_id, month_key, monthly_income):
    """Create or update monthly income for a visitor and month."""
    ensure_schema()
    now_iso = utc_now_iso()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                INSERT INTO monthly_budgets (visitor_id, month_key, monthly_income, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT (visitor_id, month_key)
                DO UPDATE SET
                    monthly_income = EXCLUDED.monthly_income,
                    updated_at = EXCLUDED.updated_at
                """
            ),
            (visitor_id, month_key, monthly_income, now_iso),
        )


def list_expenses(visitor_id, month_key):
    """Return all expenses for a visitor and month, newest first."""
    ensure_schema()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                SELECT id, month_key, category, amount, note, created_at
                FROM expenses
                WHERE visitor_id = ? AND month_key = ?
                ORDER BY id DESC
                """
            ),
            (visitor_id, month_key),
        )
        return [_row_to_dict(r) for r in cur.fetchall()]


def add_expense(visitor_id, month_key, category, amount, note=""):
    """Insert a new expense scoped strictly to visitor_id and month_key."""
    ensure_schema()
    now_iso = utc_now_iso()
    with get_connection() as conn:
        cur = conn.cursor()
        if IS_POSTGRES:
            cur.execute(
                """
                INSERT INTO expenses (visitor_id, month_key, category, amount, note, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, month_key, category, amount, note, created_at
                """,
                (visitor_id, month_key, category, amount, note, now_iso),
            )
            return _row_to_dict(cur.fetchone())

        cur.execute(
            """
            INSERT INTO expenses (visitor_id, month_key, category, amount, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (visitor_id, month_key, category, amount, note, now_iso),
        )
        new_id = cur.lastrowid
        cur.execute(
            """
            SELECT id, month_key, category, amount, note, created_at
            FROM expenses
            WHERE id = ? AND visitor_id = ?
            """,
            (new_id, visitor_id),
        )
        return _row_to_dict(cur.fetchone())


def update_expense(visitor_id, expense_id, category, amount, note=""):
    """Update an expense only if it belongs to visitor_id."""
    ensure_schema()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                UPDATE expenses
                SET category = ?, amount = ?, note = ?
                WHERE id = ? AND visitor_id = ?
                """
            ),
            (category, amount, note, expense_id, visitor_id),
        )
        if cur.rowcount == 0:
            return None

        cur.execute(
            _adapt_sql(
                """
                SELECT id, month_key, category, amount, note, created_at
                FROM expenses
                WHERE id = ? AND visitor_id = ?
                """
            ),
            (expense_id, visitor_id),
        )
        return _row_to_dict(cur.fetchone())


def delete_expense(visitor_id, expense_id):
    """Delete an expense only if it belongs to visitor_id. Return True if deleted."""
    ensure_schema()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            _adapt_sql("DELETE FROM expenses WHERE id = ? AND visitor_id = ?"),
            (expense_id, visitor_id),
        )
        return cur.rowcount > 0


def list_visitor_months_raw(visitor_id):
    """Return raw monthly income and expense aggregates across all months for a visitor."""
    ensure_schema()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                SELECT month_key, monthly_income
                FROM monthly_budgets
                WHERE visitor_id = ?
                """
            ),
            (visitor_id,),
        )
        budgets = {row["month_key"]: int(row["monthly_income"]) for row in cur.fetchall()}

        cur.execute(
            _adapt_sql(
                """
                SELECT month_key, COALESCE(SUM(amount), 0) AS total_expenses, COUNT(*) AS entry_count
                FROM expenses
                WHERE visitor_id = ?
                GROUP BY month_key
                """
            ),
            (visitor_id,),
        )
        expense_totals = {
            row["month_key"]: {
                "total_expenses": int(row["total_expenses"]),
                "entry_count": int(row["entry_count"]),
            }
            for row in cur.fetchall()
        }

    all_months = sorted(set(budgets.keys()) | set(expense_totals.keys()), reverse=True)
    results = []
    for month_key in all_months:
        exp_info = expense_totals.get(month_key, {"total_expenses": 0, "entry_count": 0})
        results.append(
            {
                "month_key": month_key,
                "monthly_income": budgets.get(month_key, 0),
                "total_expenses": exp_info["total_expenses"],
                "entry_count": exp_info["entry_count"],
            }
        )
    return results

