from functools import wraps
from datetime import date, datetime, time, timezone, timedelta
from email.message import EmailMessage
import base64
import hashlib
import json
import logging
import os
import re
import secrets
import shutil
import smtplib
import struct
import subprocess
import tempfile
from pathlib import Path
from secrets import token_hex
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from xml.etree import ElementTree
import zipfile
from zoneinfo import ZoneInfo

from flask import Flask, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("crmpro")

try:
      from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

try:
    from supabase import create_client
except ImportError:
    create_client = None

try:
    import psycopg
    from psycopg.rows import dict_row
    from psycopg.types.json import Jsonb
except ImportError:
    psycopg = None
    dict_row = None
    Jsonb = None

# Agreement persistence (JSON-backed store shared with the admin module)
from agreements_proposals import (
    load_agreements,
    save_agreements,
    load_agreement_documents,
    save_agreement_documents,
    load_credit_packs,
    save_credit_packs,
    load_customer_credit_packs,
    save_customer_credit_packs,
    get_packs_for_customer,
    load_upload_history,
    save_upload_history,
)


if load_dotenv:
    load_dotenv(Path(__file__).with_name(".env"))

app = Flask(__name__)

# Trust X-Forwarded headers from Cloudflare Tunnel
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

# ----------------------------------------
# -----------------------------------
# Production configuration
# ---------------------------------------------------------------------------
_secret = os.getenv("FLASK_SECRET_KEY", "").strip()
if not _secret:
    _secret = token_hex(32)
    logger.warning(
        "FLASK_SECRET_KEY not set! Using a random key. "
        "Sessions will be lost on restart. Set it in .env for production."
    )
app.secret_key = _secret

# Session & cookie security
app.config["SESSION_COOKIE_HTTPONLY"] = True
# Secure cookies are only stored/sent by the browser over HTTPS. In production
# (behind Cloudflare HTTPS) this must stay True. For LOCAL development over plain
# http://127.0.0.1, set SESSION_COOKIE_SECURE=false in .env, otherwise the session
# cookie is silently dropped and login appears to "just refresh" back to /signin.
app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("SESSION_COOKIE_SECURE", "true").strip().lower() in ("1", "true", "yes")
)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=12)

# Upload size limit: 50 MB
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024


@app.before_request
def csrf_protection():
    # Seed CSRF token for logged-in sessions if not present
    if session.get("email") and not session.get("csrf_token"):
        session["csrf_token"] = token_hex(32)

    # Validate CSRF on mutative POST/PUT/DELETE requests
    if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
        exempt_paths = [
            "/signin",
            "/signup",
            "/logout",
            "/admin-signin",
            "/employee-signin",
            "/admin-login",
            "/forgot-password",
            "/reset-password",
            "/admin-forgot-password",
            "/admin-reset-password",
        ]
        path = request.path.lower()
        if any(exempt in path for exempt in exempt_paths):
            return

        token = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
        session_token = session.get("csrf_token")

        if not session_token or not token or token != session_token:
            return jsonify({"ok": False, "error": "Invalid or missing CSRF token. Please refresh the page and try again."}), 403


@app.after_request
def add_security_headers(response):
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.context_processor
def inject_navbar_variables():
    if not session or not session.get("email"):
        return {}
    try:
        email = session.get("email", "")
        recalculate_user_credits_balance(email)
        user = REGISTERED_USERS.get(email, {})
        username = user.get("username") or session.get("user") or "User"
        company = user.get("company") or session.get("company") or "Company"
        credit_balance = int(user.get("credit_balance") or 0)
        initial = (username or company or "U").strip()[:1].upper()
        
        return {
            "user_email": email,
            "user_name": username,
            "user_company": company,
            "user_initial": initial,
            "credit_balance": credit_balance,
            "user_phone": user.get("phone", ""),
            "user_gstin": user.get("gstin", ""),
            "csrf_token": session.get("csrf_token") or token_hex(32)
        }
    except Exception:
        return {}

APP_RUN_ID = token_hex(16)
DATA_DIR = Path(__file__).parent / "data"
USERS_FILE = DATA_DIR / "users.json"
REQUEST_STATUS_FILE = DATA_DIR / "request_statuses.json"
CREDIT_TRANSACTIONS_FILE = DATA_DIR / "credit_transactions.json"
AUDIT_LOG_FILE = DATA_DIR / "audit_log.json"
REPORTS_DIR = DATA_DIR / "reports"
BULK_UPLOADS_DIR = DATA_DIR / "bulk_uploads"
AGREEMENT_DOCS_DIR = DATA_DIR / "agreement_docs"
AGREEMENT_PROTECTED_DOCX_CACHE_DIR = AGREEMENT_DOCS_DIR / "_readonly_cache"
ALLOWED_BULK_EXTENSIONS = {".xlsx"}
ALLOWED_AGREEMENT_DOC_EXTENSIONS = {".docx", ".doc"}
MAX_BULK_PREVIEW_ROWS = 250
PRIORITY_VALUES = {"High", "Medium", "Low"}
REQUEST_ID_START = 1283
EMPLOYEE_REQUEST_FIELDS = (
    "company_report",
    "risk_score",
    "industry_sector",
    "sector",
    "state",
    "business_age",
    "report_year",
)
INDIA_STATE_OPTIONS = (
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chandigarh",
    "Chhattisgarh",
    "Delhi",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jammu and Kashmir",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Ladakh",
    "Lakshadweep",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Puducherry",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
)
# (Duplicate block removed — constants already defined above)

# ---------------------------------------------------------------------------
# Ensure data directories exist at startup
# ---------------------------------------------------------------------------
for _dir in (DATA_DIR, REPORTS_DIR, BULK_UPLOADS_DIR, AGREEMENT_DOCS_DIR, AGREEMENT_PROTECTED_DOCX_CACHE_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

SECTOR_OPTIONS = (
    "Agriculture",
    "Automotive",
    "Aviation",
    "Banking and Financial Services",
    "Chemicals",
    "Construction and Infrastructure",
    "Consumer Goods",
    "Education",
    "Energy and Power",
    "Food and Beverages",
    "Healthcare and Pharmaceuticals",
    "Hospitality",
    "Information Technology",
    "Logistics and Transportation",
    "Manufacturing",
    "Media and Entertainment",
    "Metals and Mining",
    "Oil and Gas",
    "Real Estate",
    "Retail and E-commerce",
    "Telecom",
    "Textiles",
    "Trading and Distribution",
    "Utilities",
    "Other",
)

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()
SUPABASE_DB_KEY = SUPABASE_SERVICE_ROLE_KEY or SUPABASE_KEY
try:
    SUPABASE_CLIENT = (
        create_client(SUPABASE_URL, SUPABASE_DB_KEY)
        if create_client and SUPABASE_URL and SUPABASE_DB_KEY
        else None
    )
except Exception as e:
    SUPABASE_CLIENT = None
    logger.warning("Failed to initialize Supabase client: %s", e)
APP_TIMEZONE = ZoneInfo(os.getenv("APP_TIMEZONE", "Asia/Kolkata"))

if not (bool(DATABASE_URL and psycopg) or SUPABASE_CLIENT is not None):
    raise RuntimeError("Neither Supabase HTTP Client nor PostgreSQL database is enabled/configured. Application is forced to run purely through Supabase.")


def utc_now():
    return datetime.now(timezone.utc)


def local_now():
    return utc_now().astimezone(APP_TIMEZONE)


def iso_utc_now():
    return utc_now().isoformat()


def parse_datetime_value(value):
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime.combine(value, time.min, tzinfo=APP_TIMEZONE)
    else:
        text = str(value or "").strip()
        if not text:
            return None

        if text.endswith("Z"):
            text = f"{text[:-1]}+00:00"

        parsed = None
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            for pattern in ("%Y-%m-%d %H:%M", "%Y-%m-%d", "%d-%m-%Y %H:%M", "%d-%m-%Y"):
                try:
                    parsed = datetime.strptime(text, pattern)
                    break
                except ValueError:
                    continue

        if parsed is None:
            return None

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=APP_TIMEZONE)

    return parsed.astimezone(APP_TIMEZONE)


def local_date_to_utc_iso(date_text):
    parsed_date = datetime.strptime(date_text, "%Y-%m-%d").date()
    current_time = local_now().time().replace(microsecond=0)
    local_value = datetime.combine(parsed_date, current_time, tzinfo=APP_TIMEZONE)
    return local_value.astimezone(timezone.utc).isoformat()


def enrich_datetime_fields(item, source_field="created_at"):
    parsed = parse_datetime_value(item.get(source_field))
    if not parsed:
        item[f"{source_field}_display"] = ""
        item[f"{source_field}_date"] = ""
        item[f"{source_field}_time"] = ""
        return item

    item[source_field] = parsed.astimezone(timezone.utc).isoformat()
    item[f"{source_field}_display"] = parsed.strftime("%Y-%m-%d %I:%M %p")
    item[f"{source_field}_date"] = parsed.strftime("%Y-%m-%d")
    item[f"{source_field}_time"] = parsed.strftime("%I:%M %p")
    return item


def request_status_bucket(status):
    normalized = str(status or "").strip().lower()
    if normalized == "delivered":
        return "delivered"
    if normalized in {"completed", "fulfilled", "report generated"}:
        return "completed"
    return "pending"


def get_state_zone(state):
    state = str(state or "").strip().lower()
    if not state:
        return "N/A"
    north = {"jammu and kashmir", "himachal pradesh", "punjab", "haryana", "rajasthan", "delhi", "ladakh", "chandigarh", "uttar pradesh", "uttarakhand"}
    south = {"tamil nadu", "kerala", "karnataka", "andhra pradesh", "telangana", "puducherry", "lakshadweep"}
    east = {"bihar", "jharkhand", "odisha", "west bengal"}
    west = {"maharashtra", "gujarat", "goa"}
    central = {"madhya pradesh", "chhattisgarh"}
    northeast = {"assam", "sikkim", "nagaland", "meghalaya", "manipur", "mizoram", "tripura", "arunachal pradesh"}
    
    if state in north:
        return "North"
    elif state in south:
        return "South"
    elif state in east:
        return "East"
    elif state in west:
        return "West"
    elif state in central:
        return "Central"
    elif state in northeast:
        return "North-East"
    return "Other"


def enrich_request_record(record):
    record.setdefault("created_at", iso_utc_now())
    record.setdefault("updated_at", record.get("created_at"))
    record.setdefault("company_report", "")
    record.setdefault("risk_score", "")
    record.setdefault("industry_sector", "")
    record.setdefault("state", "")
    record.setdefault("city", "")
    record.setdefault("business_age", "")
    record.setdefault("report_year", "")
    record.setdefault("agency", "")
    record.setdefault("agency_secondary", "")
    record.setdefault("agency_name", "")
    record.setdefault("agency_activity", "")
    record.setdefault("priority", "Medium")
    record.setdefault("address", "")
    
    enrich_datetime_fields(record, "created_at")
    enrich_datetime_fields(record, "updated_at")

    # Calculate Due To (3 days / 72 hours logic set)
    created_at_dt = parse_datetime_value(record.get("created_at"))
    is_overdue = False
    if created_at_dt:
        due_to_dt = created_at_dt + timedelta(days=3)
        record["due_to"] = due_to_dt.isoformat()
        enrich_datetime_fields(record, "due_to")
        
        status_lower = (record.get("status") or "").strip().lower()
        is_completed = status_lower in ("delivered", "completed", "resolved")
        if not is_completed:
            now_dt = local_now()
            if due_to_dt.tzinfo is None:
                due_to_dt = due_to_dt.replace(tzinfo=APP_TIMEZONE)
            if now_dt > due_to_dt:
                is_overdue = True

    record["is_expired"] = is_overdue

    record["status_bucket"] = request_status_bucket(record.get("status"))
    record["zone"] = get_state_zone(record.get("state"))
    
    # Map agent name and activity name cleanly
    record["agent_name_display"] = record.get("agency") or record.get("agency_name") or "Internal"
    record["agent_activity_display"] = record.get("agency_secondary") or record.get("agency_activity") or "N/A"
    
    return record


def request_status_counts(records):
    counts = {"pending": 0, "completed": 0, "delivered": 0}
    for record in records:
        bucket = record.get("status_bucket") or request_status_bucket(record.get("status"))
        if bucket == "delivered":
            counts["delivered"] += 1
            counts["completed"] += 1
        elif bucket == "completed":
            counts["completed"] += 1
        else:
            counts["pending"] += 1
    return counts


def enrich_credit_transaction(transaction):
    transaction.setdefault("created_at", iso_utc_now())
    transaction.setdefault("transaction_type", "addition")
    transaction.setdefault("credits_added", 0)
    transaction.setdefault("credits_deducted", 0)
    transaction.setdefault("amount_received", 0)
    transaction.setdefault("credits_valid_till", "")
    enrich_datetime_fields(transaction, "created_at")
    return transaction


def without_derived_datetime_fields(item):
    derived_suffixes = ("_display", "_date", "_time")
    return {
        key: value
        for key, value in item.items()
        if key != "status_bucket" and not any(key.endswith(suffix) for suffix in derived_suffixes)
    }


def supabase_enabled():
    return SUPABASE_CLIENT is not None


def postgres_enabled():
    return bool(DATABASE_URL and psycopg)


def postgres_database_url():
    parts = urlsplit(DATABASE_URL)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.setdefault("sslmode", "require")
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def get_postgres_connection():
    return psycopg.connect(postgres_database_url(), row_factory=dict_row)


EXCEL_COLUMN_ALIASES = {
    "company_name":   {"company", "company name", "corporate name", "legal business name", "business name", "name"},
    "company_code":   {"company code", "target company code", "code", "vendor code", "customer code"},
    "service_type":   {"services", "service", "service type", "entity type", "legal entity", "legal entity type"},
    "address":        {"address", "registered address", "company address", "business address"},
    "state":          {"state", "company state", "state / ut"},
    "city":           {"city", "company city", "city & pincode", "city and pincode", "city pincode", "city & pincode"},
    "pincode":        {"pincode", "pin code", "postal code", "zip"},
    "gst_number":     {"gst", "gst number", "gstin", "gst no", "gst no."},
    "photo_option":   {"photos required for facility", "photos required", "photos", "facility photos", "photo"},
    "priority":       {"priority", "request priority", "urgency", "level"},
    "contact_person": {"contact", "contact person", "person", "contact name"},
    "email":          {"email", "email address", "mail"},
    "phone":          {"phone", "phone number", "mobile", "mobile number", "contact number"},
}
PUBLIC_EMAIL_DOMAINS = {
    "aol.com",
    "gmail.com",
    "hotmail.com",
    "icloud.com",
    "live.com",
    "mail.com",
    "outlook.com",
    "proton.me",
    "protonmail.com",
    "rediffmail.com",
    "yahoo.com",
    "ymail.com",
}
COMPANY_SUFFIXES = {
    "co",
    "company",
    "corp",
    "corporation",
    "inc",
    "incorporated",
    "india",
    "llc",
    "llp",
    "ltd",
    "limited",
    "pvt",
    "private",
    "solutions",
    "technologies",
    "technology",
}
EMAIL_PATTERN = re.compile(r"^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$", re.IGNORECASE)
PASSWORD_PATTERN = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$"
)


# Self-contained cache class to prevent duplicate sequential calls to Supabase on page load
class SimpleCache:
    def __init__(self, ttl=3):
        self.ttl = ttl
        self.cache = {}

    def get(self, key):
        import time as python_time
        if key in self.cache:
            val, expiry = self.cache[key]
            if python_time.time() < expiry:
                return val
        return None

    def set(self, key, value):
        import time as python_time
        self.cache[key] = (value, python_time.time() + self.ttl)

    def invalidate(self, key=None):
        if key:
            self.cache.pop(key, None)
        else:
            self.cache.clear()

GLOBAL_CACHE = SimpleCache(ttl=30)


def load_registered_users():
    cached = GLOBAL_CACHE.get("registered_users")
    if cached is not None:
        return cached

    if postgres_enabled():
        with get_postgres_connection() as connection:
            rows = connection.execute(
                """
                select username, email, company_name, password_hash, phone, gstin, credit_balance, is_active
                from public.crm_users
                where role = 'user'
                order by username asc
                """
            ).fetchall()
        result = {
            row["email"]: {
                "username": row.get("username", ""),
                "email": row.get("email", ""),
                "company": row.get("company_name", ""),
                "password_hash": row.get("password_hash", ""),
                "phone": row.get("phone", "") or "",
                "gstin": row.get("gstin", "") or "",
                "credit_balance": int(row.get("credit_balance") or 0),
                "is_active": row.get("is_active", True),
            }
            for row in rows
        }
        GLOBAL_CACHE.set("registered_users", result)
        return result

    if supabase_enabled():
        result_data = (
            SUPABASE_CLIENT.table("crm_users")
            .select("username, email, company_name, password_hash, phone, gstin, credit_balance, is_active")
            .eq("role", "user")
            .order("username", desc=False)
            .execute()
        )
        rows = result_data.data or []
        result = {
            row["email"]: {
                "username": row.get("username", ""),
                "email": row.get("email", ""),
                "company": row.get("company_name", ""),
                "password_hash": row.get("password_hash", ""),
                "phone": row.get("phone", "") or "",
                "gstin": row.get("gstin", "") or "",
                "credit_balance": int(row.get("credit_balance") or 0),
                "is_active": row.get("is_active", True),
            }
            for row in rows
        }
        GLOBAL_CACHE.set("registered_users", result)
        return result

    raise RuntimeError("Supabase database is not configured/enabled! Cannot load registered users.")


def save_registered_users():
    GLOBAL_CACHE.invalidate("registered_users")
    if postgres_enabled():
        upsert_sql = """
            insert into public.crm_users (
                username, email, company_name, password_hash, phone, gstin,
                credit_balance, role, is_active, updated_at
            )
            values (
                %(username)s, %(email)s, %(company_name)s, %(password_hash)s,
                %(phone)s, %(gstin)s, %(credit_balance)s, 'user', %(is_active)s, %(updated_at)s
            )
            on conflict (email) do update set
                username = excluded.username,
                company_name = excluded.company_name,
                password_hash = excluded.password_hash,
                phone = excluded.phone,
                gstin = excluded.gstin,
                credit_balance = excluded.credit_balance,
                role = 'user',
                is_active = excluded.is_active,
                updated_at = excluded.updated_at
        """
        now = utc_now()
        with get_postgres_connection() as connection:
            with connection.transaction():
                for email, user in REGISTERED_USERS.items():
                    connection.execute(
                        upsert_sql,
                        {
                            "username": user.get("username", ""),
                            "email": email,
                            "company_name": user.get("company", ""),
                            "password_hash": user.get("password_hash", ""),
                            "phone": user.get("phone", ""),
                            "gstin": user.get("gstin", ""),
                            "credit_balance": int(user.get("credit_balance") or 0),
                            "is_active": user.get("is_active", True),
                            "updated_at": now,
                        },
                    )
        return

    if supabase_enabled():
        for email, user in REGISTERED_USERS.items():
            SUPABASE_CLIENT.table("crm_users").upsert(
                {
                    "username": user.get("username", ""),
                    "email": email,
                    "company_name": user.get("company", ""),
                    "password_hash": user.get("password_hash", ""),
                    "phone": user.get("phone", ""),
                    "gstin": user.get("gstin", ""),
                    "credit_balance": int(user.get("credit_balance") or 0),
                    "role": "user",
                    "is_active": user.get("is_active", True),
                    "updated_at": iso_utc_now(),
                },
                on_conflict="email",
            ).execute()
        return

    raise RuntimeError("Supabase database is not configured/enabled! Cannot save registered users.")


def save_single_user(email):
    """Upsert a single user record - much faster than re-saving the whole list."""
    user = REGISTERED_USERS.get(email)
    if not user:
        return

    now = iso_utc_now()
    if postgres_enabled():
        upsert_sql = """
            insert into public.crm_users (
                username, email, company_name, password_hash,
                phone, gstin, credit_balance, role, is_active, updated_at
            )
            values (
                %(username)s, %(email)s, %(company_name)s, %(password_hash)s,
                %(phone)s, %(gstin)s, %(credit_balance)s, 'user', %(is_active)s, %(updated_at)s
            )
            on conflict (email) do update set
                username = excluded.username,
                company_name = excluded.company_name,
                password_hash = excluded.password_hash,
                phone = excluded.phone,
                gstin = excluded.gstin,
                credit_balance = excluded.credit_balance,
                role = 'user',
                is_active = excluded.is_active,
                updated_at = excluded.updated_at
        """
        with get_postgres_connection() as connection:
            connection.execute(
                upsert_sql,
                {
                    "username": user.get("username", ""),
                    "email": email,
                    "company_name": user.get("company", ""),
                    "password_hash": user.get("password_hash", ""),
                    "phone": user.get("phone", ""),
                    "gstin": user.get("gstin", ""),
                    "credit_balance": int(user.get("credit_balance") or 0),
                    "is_active": user.get("is_active", True),
                    "updated_at": utc_now(),
                },
            )
        return

    if supabase_enabled():
        SUPABASE_CLIENT.table("crm_users").upsert(
            {
                "username": user.get("username", ""),
                "email": email,
                "company_name": user.get("company", ""),
                "password_hash": user.get("password_hash", ""),
                "phone": user.get("phone", ""),
                "gstin": user.get("gstin", ""),
                "credit_balance": int(user.get("credit_balance") or 0),
                "role": "user",
                "is_active": user.get("is_active", True),
                "updated_at": now,
            },
            on_conflict="email",
        ).execute()
        return

    raise RuntimeError("Supabase database is not configured/enabled! Cannot save single user.")



REGISTERED_USERS = load_registered_users()


def reload_registered_users():
    global REGISTERED_USERS
    REGISTERED_USERS = load_registered_users()


def normalize_company(name):
    """Normalize a company name for comparison."""
    return re.sub(r'[^a-z0-9]', '', name.strip().lower())


def is_credit_expired(valid_till_str):
    if not valid_till_str:
        return False
    try:
        if "T" in valid_till_str:
            valid_till_dt = datetime.fromisoformat(valid_till_str)
            if valid_till_dt.tzinfo is None:
                valid_till_dt = valid_till_dt.replace(tzinfo=APP_TIMEZONE)
            else:
                valid_till_dt = valid_till_dt.astimezone(APP_TIMEZONE)
            return local_now() > valid_till_dt
        else:
            valid_till_date = date.fromisoformat(valid_till_str)
            return local_now().date() > valid_till_date
    except Exception:
        return False


def recalculate_user_credits_balance(email):
    reload_registered_users()
    email = str(email or "").strip().lower()
    if not email:
        return 0
    user = REGISTERED_USERS.get(email)
    if not user:
        return 0

    transactions = load_credit_transactions()
    user_txs = [
        item for item in transactions
        if (item.get("user_email") or "").strip().lower() == email
    ]

    # Every user has an implicit starting grant of 1000 credits unless it is already explicitly in the transactions
    has_init_grant = any("INIT-GRANT" in str(tx.get("transaction_id", "")) for tx in user_txs)
    grants = []
    if not has_init_grant:
        grants.append({
            "amount": 1000,
            "expires_at": None,
            "created_at": "1970-01-01T00:00:00+00:00"
        })

    deductions = []

    for tx in user_txs:
        tx_type = (tx.get("transaction_type") or "").strip().lower()
        created_str = tx.get("created_at") or iso_utc_now()
        
        if tx_type == "deduction":
            credits_deducted = int(tx.get("credits_deducted") or tx.get("credits") or 0)
            deductions.append({
                "amount": credits_deducted,
                "created_at": created_str
            })
        else:
            credits_added = int(tx.get("credits_added") or tx.get("credits") or 0)
            valid_till = tx.get("credits_valid_till") or ""
            grants.append({
                "amount": credits_added,
                "expires_at": valid_till if valid_till else None,
                "created_at": created_str
            })

    # Sort grants and deductions by created_at ascending
    grants.sort(key=lambda x: x["created_at"])
    deductions.sort(key=lambda x: x["created_at"])

    # Apply deductions in FIFO order
    for d in deductions:
        amt_to_deduct = d["amount"]
        for g in grants:
            if amt_to_deduct <= 0:
                break
            if g["amount"] > 0:
                take = min(g["amount"], amt_to_deduct)
                g["amount"] -= take
                amt_to_deduct -= take

    # Calculate active balance
    active_balance = 0
    for g in grants:
        if g["amount"] > 0:
            if g["expires_at"] and is_credit_expired(g["expires_at"]):
                continue
            active_balance += g["amount"]

    # Update global state and save single user
    user["credit_balance"] = active_balance
    save_single_user(email)
    return active_balance


def load_credit_transactions():
    cached = GLOBAL_CACHE.get("credit_transactions")
    if cached is not None:
        return cached

    if postgres_enabled():
        with get_postgres_connection() as connection:
            rows = connection.execute(
                """
                select
                    ct.created_at,
                    ct.credits,
                    ct.previous_balance,
                    ct.new_balance,
                    ct.amount_received,
                    ct.payment_transaction_id,
                    ct.credits_valid_till,
                    ct.note,
                    ct.transaction_type,
                    coalesce(u.email, '') as user_email,
                    coalesce(u.username, '') as username,
                    coalesce(u.company_name, '') as company
                from public.credit_transactions ct
                left join public.crm_users u on u.id = ct.user_id
                order by ct.created_at asc
                """
            ).fetchall()

        result = [
            enrich_credit_transaction({
                "created_at": row["created_at"].isoformat() if row.get("created_at") else "",
                "admin": row.get("note") or "Admin",
                "user_email": row.get("user_email", ""),
                "username": row.get("username", ""),
                "company": row.get("company", ""),
                "transaction_type": "deduction" if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else "addition",
                "credits_added": 0 if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else int(row.get("credits") or 0),
                "credits_deducted": int(row.get("credits") or 0) if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else 0,
                "previous_balance": int(row.get("previous_balance") or 0),
                "available_balance": int(row.get("new_balance") or 0),
                "amount_received": float(row.get("amount_received") or 0),
                "transaction_id": row.get("payment_transaction_id", ""),
                "credits_valid_till": row["credits_valid_till"].isoformat()
                if row.get("credits_valid_till")
                else "",
            })
            for row in rows
        ]
        GLOBAL_CACHE.set("credit_transactions", result)
        return result

    if supabase_enabled():
        result_data = (
            SUPABASE_CLIENT.table("credit_transactions")
            .select("*, crm_users(email, username, company_name)")
            .order("created_at", desc=False)
            .execute()
        )
        rows = result_data.data or []
        transactions = []
        for row in rows:
            user_info = row.get("crm_users") or {}
            transactions.append(enrich_credit_transaction({
                "created_at": row.get("created_at") or "",
                "admin": row.get("note") or "Admin",
                "user_email": user_info.get("email", ""),
                "username": user_info.get("username", ""),
                "company": user_info.get("company_name", ""),
                "transaction_type": "deduction" if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else "addition",
                "credits_added": 0 if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else int(row.get("credits") or 0),
                "credits_deducted": int(row.get("credits") or 0) if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else 0,
                "previous_balance": int(row.get("previous_balance") or 0),
                "available_balance": int(row.get("new_balance") or 0),
                "amount_received": float(row.get("amount_received") or 0),
                "transaction_id": row.get("payment_transaction_id", ""),
                "credits_valid_till": row.get("credits_valid_till") or "",
            }))
        GLOBAL_CACHE.set("credit_transactions", transactions)
        return transactions

    raise RuntimeError("Supabase database is not configured/enabled! Cannot load credit transactions.")


def load_recent_credit_transactions(n=8):
    """Fetch only the last N credit transactions using DB-level LIMIT — never loads the full table."""
    cache_key = f"recent_credit_transactions_{n}"
    cached = GLOBAL_CACHE.get(cache_key)
    if cached is not None:
        return cached

    if postgres_enabled():
        with get_postgres_connection() as connection:
            rows = connection.execute(
                """
                select ct.created_at, ct.credits, ct.previous_balance, ct.new_balance,
                       ct.amount_received, ct.payment_transaction_id, ct.credits_valid_till,
                       ct.note, ct.transaction_type,
                       coalesce(u.email, '') as user_email,
                       coalesce(u.username, '') as username,
                       coalesce(u.company_name, '') as company
                from public.credit_transactions ct
                left join public.crm_users u on u.id = ct.user_id
                order by ct.created_at desc
                limit %s
                """,
                (n,),
            ).fetchall()
        result = [
            enrich_credit_transaction({
                "created_at": row["created_at"].isoformat() if row.get("created_at") else "",
                "admin": row.get("note") or "Admin",
                "user_email": row.get("user_email", ""),
                "username": row.get("username", ""),
                "company": row.get("company", ""),
                "transaction_type": "deduction" if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else "addition",
                "credits_added": 0 if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else int(row.get("credits") or 0),
                "credits_deducted": int(row.get("credits") or 0) if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else 0,
                "previous_balance": int(row.get("previous_balance") or 0),
                "available_balance": int(row.get("new_balance") or 0),
                "amount_received": float(row.get("amount_received") or 0),
                "transaction_id": row.get("payment_transaction_id", ""),
                "credits_valid_till": row["credits_valid_till"].isoformat() if row.get("credits_valid_till") else "",
            })
            for row in rows
        ]
        GLOBAL_CACHE.set(cache_key, result)
        return result

    if supabase_enabled():
        result_data = (
            SUPABASE_CLIENT.table("credit_transactions")
            .select("*, crm_users(email, username, company_name)")
            .order("created_at", desc=True)
            .limit(n)
            .execute()
        )
        rows = result_data.data or []
        transactions = []
        for row in rows:
            user_info = row.get("crm_users") or {}
            transactions.append(enrich_credit_transaction({
                "created_at": row.get("created_at", ""),
                "admin": row.get("note") or "Admin",
                "user_email": user_info.get("email", row.get("user_email", "")),
                "username": user_info.get("username", row.get("username", "")),
                "company": user_info.get("company_name", row.get("company", "")),
                "transaction_type": "deduction" if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else "addition",
                "credits_added": 0 if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else int(row.get("credits") or 0),
                "credits_deducted": int(row.get("credits") or 0) if (row.get("transaction_type") or "").strip().upper() in ("USE", "DEDUCT", "DEDUCTION") else 0,
                "previous_balance": int(row.get("previous_balance") or 0),
                "available_balance": int(row.get("new_balance") or 0),
                "amount_received": float(row.get("amount_received") or 0),
                "transaction_id": row.get("payment_transaction_id", ""),
                "credits_valid_till": row.get("credits_valid_till") or "",
            }))
        GLOBAL_CACHE.set(cache_key, transactions)
        return transactions

    # JSON fallback — file is small, safe to load in full
    return load_credit_transactions()[-n:][::-1]


def save_credit_transactions(transactions):
    GLOBAL_CACHE.invalidate("credit_transactions")
    GLOBAL_CACHE.invalidate("registered_users")
    GLOBAL_CACHE.invalidate("recent_credit_transactions_8")
    if postgres_enabled():
        user_lookup = {
            email: user
            for email, user in REGISTERED_USERS.items()
        }
        with get_postgres_connection() as connection:
            with connection.transaction():
                for item in transactions:
                    user_email = item.get("user_email", "").strip().lower()
                    if user_email not in user_lookup:
                        continue

                    user_row = connection.execute(
                        "select id from public.crm_users where email = %s",
                        (user_email,),
                    ).fetchone()
                    if not user_row:
                        continue

                    tx_type = item.get("transaction_type", "addition")
                    tx_type_db = "USE" if tx_type == "deduction" else "ADD"
                    credits_val = int(item.get("credits_added") or 0) if tx_type != "deduction" else int(item.get("credits_deducted") or 0)

                    connection.execute(
                        """
                        insert into public.credit_transactions (
                            user_id, transaction_type, credits, previous_balance,
                            new_balance, amount_received, payment_transaction_id,
                            credits_valid_till, note, created_at
                        )
                        values (
                            %(user_id)s, %(transaction_type)s, %(credits)s, %(previous_balance)s,
                            %(new_balance)s, %(amount_received)s, %(payment_transaction_id)s,
                            %(credits_valid_till)s, %(note)s, %(created_at)s
                        )
                        on conflict (payment_transaction_id) do update set
                            transaction_type = excluded.transaction_type,
                            credits = excluded.credits,
                            previous_balance = excluded.previous_balance,
                            new_balance = excluded.new_balance,
                            amount_received = excluded.amount_received,
                            credits_valid_till = excluded.credits_valid_till,
                            note = excluded.note
                        """,
                        {
                            "user_id": user_row["id"],
                            "transaction_type": tx_type_db,
                            "credits": credits_val,
                            "previous_balance": int(item.get("previous_balance") or 0),
                            "new_balance": int(item.get("available_balance") or 0),
                            "amount_received": float(item.get("amount_received") or 0),
                            "payment_transaction_id": item.get("transaction_id", ""),
                            "credits_valid_till": item.get("credits_valid_till") or None,
                            "note": item.get("admin") or "Admin",
                            "created_at": item.get("created_at")
                            or iso_utc_now(),
                        },
                    )
        return

    if supabase_enabled():
        user_lookup = {
            email: user
            for email, user in REGISTERED_USERS.items()
        }
        for item in transactions:
            user_email = item.get("user_email", "").strip().lower()
            if user_email not in user_lookup:
                continue

            user_result = (
                SUPABASE_CLIENT.table("crm_users")
                .select("id")
                .eq("email", user_email)
                .execute()
            )
            user_rows = user_result.data or []
            if not user_rows:
                continue
            user_id = user_rows[0]["id"]

            tx_type = item.get("transaction_type", "addition")
            tx_type_db = "USE" if tx_type == "deduction" else "ADD"
            credits_val = int(item.get("credits_added") or 0) if tx_type != "deduction" else int(item.get("credits_deducted") or 0)

            SUPABASE_CLIENT.table("credit_transactions").upsert(
                {
                    "user_id": user_id,
                    "transaction_type": tx_type_db,
                    "credits": credits_val,
                    "previous_balance": int(item.get("previous_balance") or 0),
                    "new_balance": int(item.get("available_balance") or 0),
                    "amount_received": float(item.get("amount_received") or 0),
                    "payment_transaction_id": item.get("transaction_id", ""),
                    "credits_valid_till": item.get("credits_valid_till") or None,
                    "note": item.get("admin") or "Admin",
                    "created_at": item.get("created_at") or iso_utc_now(),
                },
                on_conflict="payment_transaction_id",
            ).execute()
        return

    raise RuntimeError("Supabase database is not configured/enabled! Cannot save credit transactions.")


def save_single_credit_transaction(item):
    """Upsert a single credit transaction record - much faster than re-saving the whole list."""
    GLOBAL_CACHE.invalidate("credit_transactions")
    GLOBAL_CACHE.invalidate("registered_users")

    user_email = (item.get("user_email") or "").strip().lower()
    if not user_email:
        return

    tx_type = item.get("transaction_type", "addition")
    tx_type_db = "USE" if tx_type == "deduction" else "ADD"
    credits_val = (
        int(item.get("credits_deducted") or 0)
        if tx_type == "deduction"
        else int(item.get("credits_added") or 0)
    )
    transaction_id = item.get("transaction_id", "") or ""

    if postgres_enabled():
        with get_postgres_connection() as connection:
            user_row = connection.execute(
                "select id from public.crm_users where email = %s", (user_email,)
            ).fetchone()
            if not user_row:
                return
            connection.execute(
                """
                insert into public.credit_transactions (
                    user_id, transaction_type, credits, previous_balance,
                    new_balance, amount_received, payment_transaction_id,
                    credits_valid_till, note, created_at
                ) values (
                    %(user_id)s, %(transaction_type)s, %(credits)s, %(previous_balance)s,
                    %(new_balance)s, %(amount_received)s, %(payment_transaction_id)s,
                    %(credits_valid_till)s, %(note)s, %(created_at)s
                )
                on conflict (payment_transaction_id) do update set
                    transaction_type = excluded.transaction_type,
                    credits = excluded.credits,
                    previous_balance = excluded.previous_balance,
                    new_balance = excluded.new_balance,
                    amount_received = excluded.amount_received,
                    credits_valid_till = excluded.credits_valid_till,
                    note = excluded.note
                """,
                {
                    "user_id": user_row["id"],
                    "transaction_type": tx_type_db,
                    "credits": credits_val,
                    "previous_balance": int(item.get("previous_balance") or 0),
                    "new_balance": int(item.get("available_balance") or 0),
                    "amount_received": float(item.get("amount_received") or 0),
                    "payment_transaction_id": transaction_id,
                    "credits_valid_till": item.get("credits_valid_till") or None,
                    "note": item.get("admin") or "System",
                    "created_at": item.get("created_at") or iso_utc_now(),
                },
            )
        return

    if supabase_enabled():
        user_result = (
            SUPABASE_CLIENT.table("crm_users")
            .select("id")
            .eq("email", user_email)
            .execute()
        )
        user_rows = user_result.data or []
        if not user_rows:
            return
        user_id = user_rows[0]["id"]
        SUPABASE_CLIENT.table("credit_transactions").upsert(
            {
                "user_id": user_id,
                "transaction_type": tx_type_db,
                "credits": credits_val,
                "previous_balance": int(item.get("previous_balance") or 0),
                "new_balance": int(item.get("available_balance") or 0),
                "amount_received": float(item.get("amount_received") or 0),
                "payment_transaction_id": transaction_id,
                "credits_valid_till": item.get("credits_valid_till") or None,
                "note": item.get("admin") or "System",
                "created_at": item.get("created_at") or iso_utc_now(),
            },
            on_conflict="payment_transaction_id",
        ).execute()
        return

    raise RuntimeError("Supabase/PostgreSQL not configured! Cannot save credit transaction.")



def load_audit_log():
    if AUDIT_LOG_FILE.exists():
        with open(AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_audit_log(entries):
    AUDIT_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(AUDIT_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)


def log_audit_entry(action, employee_email, details, employee_name=None):
    """Log an employee action to the audit log"""
    try:
        entries = load_audit_log()
        
        if not employee_name:
            name = REGISTERED_USERS.get(employee_email, {}).get("username")
            if not name:
                staff = load_staff_accounts()
                for s in staff:
                    if s.get("email") == employee_email:
                        name = s.get("name")
                        break
            if not name:
                name = "Unknown"
        else:
            name = employee_name
            
        entry = {
            "timestamp": iso_utc_now(),
            "action": action,
            "employee_email": employee_email,
            "employee_name": name,
            "details": details
        }
        entries.append(entry)
        save_audit_log(entries)
    except Exception as e:
        logger.error("Error logging audit entry: %s", e)


def _calc_balance_from_txns(user_txs):
    """Pure balance calculation from a pre-filtered transaction list — no I/O."""
    has_init = any("INIT-GRANT" in str(tx.get("transaction_id", "")) for tx in user_txs)
    grants = [] if has_init else [{"amount": 1000, "expires_at": None, "created_at": "1970-01-01T00:00:00+00:00"}]
    deductions = []
    for tx in user_txs:
        tx_type = (tx.get("transaction_type") or "").strip().lower()
        ts = tx.get("created_at") or "1970-01-01T00:00:00+00:00"
        if tx_type == "deduction":
            deductions.append({"amount": int(tx.get("credits_deducted") or tx.get("credits") or 0), "created_at": ts})
        else:
            grants.append({"amount": int(tx.get("credits_added") or tx.get("credits") or 0),
                           "expires_at": tx.get("credits_valid_till") or None, "created_at": ts})
    grants.sort(key=lambda x: x["created_at"])
    deductions.sort(key=lambda x: x["created_at"])
    for d in deductions:
        left = d["amount"]
        for g in grants:
            if left <= 0:
                break
            if g["amount"] > 0:
                take = min(g["amount"], left)
                g["amount"] -= take
                left -= take
    return sum(g["amount"] for g in grants
               if g["amount"] > 0 and not (g["expires_at"] and is_credit_expired(g["expires_at"])))


def admin_user_options():
    """Return all users with fresh balances — single DB read, at most one write."""
    reload_registered_users()
    transactions = load_credit_transactions()          # one load; cached after first call

    # Group all transactions by email in one O(T) pass
    txns_by_email = {}
    for tx in transactions:
        e = (tx.get("user_email") or "").strip().lower()
        if e:
            txns_by_email.setdefault(e, []).append(tx)

    users = []
    dirty = False
    for email, user in REGISTERED_USERS.items():
        balance = _calc_balance_from_txns(txns_by_email.get(email, []))
        if int(user.get("credit_balance") or 0) != balance:
            user["credit_balance"] = balance
            dirty = True
        users.append({
            "email": email,
            "username": user.get("username", ""),
            "company": user.get("company", ""),
            "credit_balance": balance,
            "is_active": user.get("is_active", True),
        })

    if dirty:
        save_registered_users()                        # single write only when something changed

    return sorted(users, key=lambda item: item["username"].lower())


DEFAULT_REQUEST_STATUSES = {}


DEFAULT_STAFF_ACCOUNTS = [
    {
        "admin_id": "ADM-2048",
        "name": "Admin",
        "email": "admin@crmpro.local",
        "password": "Admin@1234",
        "role": "admin",
    },
    {
        "admin_id": "EMP-1001",
        "name": "Priya Shah",
        "email": "priya@crmpro.local",
        "password": "Employee@1234",
        "role": "employee",
    },
    {
        "admin_id": "EMP-1002",
        "name": "Anish",
        "email": "anish@crmpro.local",
        "password": "Employee@1234",
        "role": "employee",
    },
]


def supabase_request_to_record(row, bulk_companies=None):
    request_type = row.get("request_type") or "Single"
    
    # Start with base record mapping for fields that exist in the database schema
    record = {
        "request_id": row.get("request_id", ""),
        "created_at": row.get("created_at") or "",
        "updated_at": row.get("updated_at") or row.get("created_at") or "",
        "client": row.get("client", ""),
        "target": row.get("target", ""),
        "assigned_to": row.get("assigned_to") or "Unassigned",
        "report": row.get("report") or "Awaiting upload",
        "status": row.get("status") or "Pending",
        "request_type": request_type,
        "service": row.get("service") or "",
        "address": row.get("address") or "",
        "gst": row.get("gst") or "",
        "company_count": row.get("company_count") or "",
        "parsed_company_count": row.get("parsed_company_count") or 0,
        "bulk_file": row.get("bulk_file") or "",
        "bulk_file_url": row.get("bulk_file_url") or "",
        "report_file": row.get("report_file") or "",
        "report_url": row.get("report_url") or "",
        "company_report": row.get("company_report") or "",
        "risk_score": row.get("risk_score") or "",
        "industry_sector": row.get("industry_sector") or "",
        "state": row.get("state") or "",
        "business_age": row.get("business_age") or "",
    }

    # Extract all serialized metadata from priority_summary back to root
    priority_summary = row.get("priority_summary") or {}
    if isinstance(priority_summary, dict):
        for k, v in priority_summary.items():
            record[k] = v

    # Fill defaults for fields if not present
    defaults = {
        "target_company_code": "",
        "photo_option": "without_photos",
        "priority": "Medium",
        "city": "",
        "pincode": "",
        "report_year": "",
        "quantity": "1",
        "value": "0",
        "agency": "Internal",
        "agency_secondary": "",
        "agency_cost": "0",
        "remark": "",
        "sector": "",
    }
    for k, v in defaults.items():
        if k not in record:
            record[k] = v

    # Map aliases for agency fields
    record["agency_name"] = record.get("agency", "Internal")
    record["agency_activity"] = record.get("agency_secondary", "")

    if request_type == "Bulk":
        record["bulk_companies"] = bulk_companies or []

    return enrich_request_record(record)


def record_to_supabase_request(record):
    raw_dict = {
        "request_id": record.get("request_id", "").strip(),
        "client": record.get("client", "").strip(),
        "target": record.get("target", "").strip(),
        "target_company_code": record.get("target_company_code", "").strip(),
        "assigned_to": record.get("assigned_to", "").strip() or "Unassigned",
        "report": record.get("report", "").strip() or "Awaiting upload",
        "status": record.get("status", "").strip() or "Pending",
        "request_type": record.get("request_type", "Single"),
        "service": record.get("service", ""),
        "photo_option": record.get("photo_option") or "without_photos",
        "priority": record.get("priority") or "Medium",
        "address": record.get("address", ""),
        "city": record.get("city") or "",
        "pincode": record.get("pincode") or "",
        "gst": record.get("gst", ""),
        "company_count": str(record.get("company_count") or ""),
        "parsed_company_count": int(record.get("parsed_company_count") or 0),
        "priority_summary": record.get("priority_summary") or {},
        "bulk_file": record.get("bulk_file") or "",
        "bulk_file_url": record.get("bulk_file_url") or "",
        "report_file": record.get("report_file") or "",
        "report_url": record.get("report_url") or "",
        "company_report": record.get("company_report") or "",
        "risk_score": str(record.get("risk_score") or ""),
        "industry_sector": record.get("industry_sector") or "",
        "state": record.get("state") or "",
        "business_age": record.get("business_age") or "",
        "report_year": record.get("report_year") or "",
        "photo_status": record.get("photo_status") or "Absent",
        "quantity": str(record.get("quantity") or "1"),
        "value": str(record.get("value") or "0"),
        "agency": record.get("agency") or record.get("agency_name") or "Internal",
        "agency_secondary": record.get("agency_secondary") or record.get("agency_activity") or "",
        "agency_cost": str(record.get("agency_cost") or "0"),
        "remark": record.get("remark") or "",
        "sector": record.get("sector") or "",
        "created_at": record.get("created_at") or iso_utc_now(),
        "updated_at": iso_utc_now(),
    }

    # Define fields that physically exist as columns in the crm_requests Supabase table
    supabase_fields = {
        "request_id", "user_id", "client", "target", "assigned_to", "report",
        "status", "request_type", "service", "address", "gst", "company_count",
        "parsed_company_count", "priority_summary", "bulk_file", "bulk_file_url",
        "report_file", "report_url", "credits_used", "created_at", "updated_at",
        "company_report", "risk_score", "industry_sector", "state", "business_age"
    }

    # Serialize all extra fields into the priority_summary JSON column
    meta = {}
    for k, v in raw_dict.items():
        if k not in supabase_fields:
            meta[k] = v

    # Construct the final row containing only valid table columns
    final_dict = {}
    for k in supabase_fields:
        if k in raw_dict:
            final_dict[k] = raw_dict[k]
        elif k == "credits_used":
            final_dict[k] = int(record.get("credits_used") or 0)

    final_dict["priority_summary"] = meta
    return final_dict


def load_supabase_request_statuses():
    requests_result = (
        SUPABASE_CLIENT.table("crm_requests")
        .select("*")
        .order("created_at", desc=False)
        .execute()
    )
    request_rows = requests_result.data or []

    companies_by_request = {}
    bulk_ids = [row["request_id"] for row in request_rows if row.get("request_type") == "Bulk"]
    if bulk_ids:
        companies_result = (
            SUPABASE_CLIENT.table("bulk_request_companies")
            .select("*")
            .in_("request_id", bulk_ids)
            .order("row_number", desc=False)
            .execute()
        )
        for company in companies_result.data or []:
            request_id = company.get("request_id")
            companies_by_request.setdefault(request_id, []).append(
                {
                    "row_number": company.get("row_number"),
                    "company_name": company.get("company_name", ""),
                    "company_code": company.get("company_code", ""),
                    "legal_entity": company.get("legal_entity", ""),
                    "address": company.get("address", ""),
                    "state": company.get("state", ""),
                    "city": company.get("city", ""),
                    "pincode": company.get("pincode", ""),
                    "gst_number": company.get("gst_number", ""),
                    "photo_option": company.get("photo_option", ""),
                    "contact_person": company.get("contact_person", ""),
                    "email": company.get("email", ""),
                    "phone": company.get("phone", ""),
                    "priority": company.get("priority", "Medium"),
                    "raw": company.get("raw") or {},
                }
            )

    return {
        row["request_id"]: supabase_request_to_record(row, companies_by_request.get(row["request_id"]))
        for row in request_rows
        if row.get("request_id")
    }


def save_supabase_request_statuses(statuses):
    for record in statuses.values():
        request_id = record.get("request_id", "").strip()
        if not request_id:
            continue

        SUPABASE_CLIENT.table("crm_requests").upsert(
            record_to_supabase_request(record),
            on_conflict="request_id",
        ).execute()

        if record.get("request_type") == "Bulk":
            SUPABASE_CLIENT.table("bulk_request_companies").delete().eq(
                "request_id",
                request_id,
            ).execute()
            companies = []
            for company in record.get("bulk_companies") or []:
                companies.append(
                    {
                        "request_id": request_id,
                        "row_number": int(company.get("row_number") or 0),
                        "company_name": company.get("company_name", ""),
                        "company_code": company.get("company_code", ""),
                        "address": company.get("address", ""),
                        "gst_number": company.get("gst_number", ""),
                        "contact_person": company.get("contact_person", ""),
                        "email": company.get("email", ""),
                        "phone": company.get("phone", ""),
                        "priority": company.get("priority", "Medium"),
                        "raw": company.get("raw") or {},
                    }
                )

            if companies:
                SUPABASE_CLIENT.table("bulk_request_companies").insert(companies).execute()


def load_postgres_request_statuses():
    with get_postgres_connection() as connection:
        request_rows = connection.execute(
            "select * from public.crm_requests order by created_at asc"
        ).fetchall()

        companies_by_request = {}
        bulk_ids = [row["request_id"] for row in request_rows if row.get("request_type") == "Bulk"]
        if bulk_ids:
            company_rows = connection.execute(
                """
                select *
                from public.bulk_request_companies
                where request_id = any(%s)
                order by row_number asc
                """,
                (bulk_ids,),
            ).fetchall()
            for company in company_rows:
                request_id = company.get("request_id")
                companies_by_request.setdefault(request_id, []).append(
                    {
                        "row_number": company.get("row_number"),
                        "company_name": company.get("company_name", ""),
                        "company_code": company.get("company_code", ""),
                        "legal_entity": company.get("legal_entity", ""),
                        "address": company.get("address", ""),
                        "state": company.get("state", ""),
                        "city": company.get("city", ""),
                        "pincode": company.get("pincode", ""),
                        "gst_number": company.get("gst_number", ""),
                        "photo_option": company.get("photo_option", ""),
                        "contact_person": company.get("contact_person", ""),
                        "email": company.get("email", ""),
                        "phone": company.get("phone", ""),
                        "priority": company.get("priority", "Medium"),
                        "raw": company.get("raw") or {},
                    }
                )

    return {
        row["request_id"]: supabase_request_to_record(row, companies_by_request.get(row["request_id"]))
        for row in request_rows
        if row.get("request_id")
    }


def save_postgres_request_statuses(statuses):
    for record in statuses.values():
        if "photo_status" not in record:
            record["photo_status"] = "Absent"
    request_sql = """
        insert into public.crm_requests (
            request_id, client, target, target_company_code, assigned_to, report, status, request_type,
            service, photo_option, priority, address, city, pincode, gst, company_count, parsed_company_count, priority_summary,
            bulk_file, bulk_file_url, report_file, report_url, company_report,
            risk_score, industry_sector, state, business_age, report_year, photo_status,
            quantity, value, agency, agency_secondary, agency_cost, remark,
            created_at, updated_at
        )
        values (
            %(request_id)s, %(client)s, %(target)s, %(target_company_code)s, %(assigned_to)s, %(report)s, %(status)s,
            %(request_type)s, %(service)s, %(photo_option)s, %(priority)s, %(address)s, %(city)s, %(pincode)s, %(gst)s, %(company_count)s,
            %(parsed_company_count)s, %(priority_summary)s, %(bulk_file)s, %(bulk_file_url)s,
            %(report_file)s, %(report_url)s, %(company_report)s, %(risk_score)s,
            %(industry_sector)s, %(state)s, %(business_age)s, %(report_year)s, %(photo_status)s,
            %(quantity)s, %(value)s, %(agency)s, %(agency_secondary)s, %(agency_cost)s, %(remark)s,
            %(created_at)s, %(updated_at)s
        )
        on conflict (request_id) do update set
            client = excluded.client,
            target = excluded.target,
            target_company_code = excluded.target_company_code,
            assigned_to = excluded.assigned_to,
            report = excluded.report,
            status = excluded.status,
            request_type = excluded.request_type,
            service = excluded.service,
            photo_option = excluded.photo_option,
            priority = excluded.priority,
            address = excluded.address,
            city = excluded.city,
            pincode = excluded.pincode,
            gst = excluded.gst,
            company_count = excluded.company_count,
            parsed_company_count = excluded.parsed_company_count,
            priority_summary = excluded.priority_summary,
            bulk_file = excluded.bulk_file,
            bulk_file_url = excluded.bulk_file_url,
            report_file = excluded.report_file,
            report_url = excluded.report_url,
            company_report = excluded.company_report,
            risk_score = excluded.risk_score,
            industry_sector = excluded.industry_sector,
            state = excluded.state,
            business_age = excluded.business_age,
            report_year = excluded.report_year,
            photo_status = excluded.photo_status,
            quantity = excluded.quantity,
            value = excluded.value,
            agency = excluded.agency,
            agency_secondary = excluded.agency_secondary,
            agency_cost = excluded.agency_cost,
            remark = excluded.remark,
            updated_at = excluded.updated_at
    """
    company_sql = """
        insert into public.bulk_request_companies (
            request_id, row_number, company_name, company_code, legal_entity, address, state, city, pincode,
            gst_number, photo_option, contact_person, email, phone, priority, raw
        )
        values (
            %(request_id)s, %(row_number)s, %(company_name)s, %(company_code)s, %(legal_entity)s,
            %(address)s, %(state)s, %(city)s, %(pincode)s,
            %(gst_number)s, %(photo_option)s, %(contact_person)s, %(email)s, %(phone)s,
            %(priority)s, %(raw)s
        )
    """

    with get_postgres_connection() as connection:
        with connection.transaction():
            for record in statuses.values():
                request_id = record.get("request_id", "").strip()
                if not request_id:
                    continue

                payload = record_to_supabase_request(record)
                payload["priority_summary"] = Jsonb(payload["priority_summary"])
                connection.execute(request_sql, payload)

                if record.get("request_type") == "Bulk":
                    connection.execute(
                        "delete from public.bulk_request_companies where request_id = %s",
                        (request_id,),
                    )
                    for company in record.get("bulk_companies") or []:
                        connection.execute(
                            company_sql,
                            {
                                "request_id": request_id,
                                "row_number": int(company.get("row_number") or 0),
                                "company_name": str(company.get("company_name") or "").strip(),
                                "company_code": str(company.get("company_code") or "").strip(),
                                "legal_entity": str(company.get("legal_entity") or "").strip(),
                                "address": str(company.get("address") or "").strip(),
                                "state": str(company.get("state") or "").strip(),
                                "city": str(company.get("city") or "").strip(),
                                "pincode": str(company.get("pincode") or "").strip(),
                                "gst_number": str(company.get("gst_number") or "").strip(),
                                "photo_option": str(company.get("photo_option") or "").strip(),
                                "contact_person": str(company.get("contact_person") or "").strip(),
                                "email": str(company.get("email") or "").strip(),
                                "phone": str(company.get("phone") or "").strip(),
                                "priority": str(company.get("priority") or "Medium").strip(),
                                "raw": Jsonb(company.get("raw") or {}),
                            },
                        )


def seed_default_staff_accounts():
    if not postgres_enabled():
        return

    with get_postgres_connection() as connection:
        existing_count = connection.execute(
            "select count(*) as total from public.admins"
        ).fetchone()["total"]
        if existing_count:
            return

        with connection.transaction():
            for account in DEFAULT_STAFF_ACCOUNTS:
                connection.execute(
                    """
                    insert into public.admins (
                        admin_id, name, email, password_hash, role, is_active
                    )
                    values (%s, %s, %s, %s, %s, true)
                    on conflict (email) do nothing
                    """,
                    (
                        account["admin_id"],
                        account["name"],
                        account["email"],
                        generate_password_hash(account["password"]),
                        account["role"],
                    ),
                )


def run_schema_migrations():
    """Auto-apply lightweight schema migrations on startup."""
    if not postgres_enabled():
        return
    try:
        with get_postgres_connection() as connection:
            with connection.transaction():
                connection.execute(
                    "ALTER TABLE public.crm_requests ADD COLUMN IF NOT EXISTS report_year TEXT DEFAULT '';"
                )
                connection.execute(
                    "ALTER TABLE public.crm_requests ADD COLUMN IF NOT EXISTS photo_status TEXT DEFAULT 'Absent';"
                )
    except Exception:
        pass


def load_staff_accounts():
    cached = GLOBAL_CACHE.get("staff_accounts")
    if cached is not None:
        return cached

    if postgres_enabled():
        try:
            seed_default_staff_accounts()
            run_schema_migrations()
            with get_postgres_connection() as connection:
                rows = connection.execute(
                    """
                    select admin_id, name, email, password_hash, role
                    from public.admins
                    where is_active = true
                    """
                ).fetchall()
        except Exception:
            rows = []

        if rows:
            result = [
                {
                    "admin_id": row.get("admin_id", ""),
                    "name": row.get("name", ""),
                    "email": row.get("email", ""),
                    "password_hash": row.get("password_hash", ""),
                    "role": row.get("role", "employee"),
                }
                for row in rows
            ]
            GLOBAL_CACHE.set("staff_accounts", result)
            return result

    if supabase_enabled():
        try:
            result_data = (
                SUPABASE_CLIENT.table("admins")
                .select("admin_id, name, email, password_hash, role")
                .eq("is_active", True)
                .execute()
            )
            rows = result_data.data or []
            if rows:
                result = [
                    {
                        "admin_id": row.get("admin_id", ""),
                        "name": row.get("name", ""),
                        "email": row.get("email", ""),
                        "password_hash": row.get("password_hash", ""),
                        "role": row.get("role", "employee"),
                    }
                    for row in rows
                ]
                GLOBAL_CACHE.set("staff_accounts", result)
                return result
        except Exception:
            pass

    raise RuntimeError("Supabase/PostgreSQL database is not configured/enabled! Cannot load staff accounts.")


def save_single_staff_account(staff):
    """Update a single staff account (password reset)."""
    GLOBAL_CACHE.invalidate("staff_accounts")
    email = staff.get("email", "").strip().lower()
    if not email:
        return
    
    if postgres_enabled():
        with get_postgres_connection() as connection:
            connection.execute(
                "UPDATE public.admins SET password_hash = %s WHERE email = %s",
                (staff.get("password_hash"), email),
            )
        return
    
    if supabase_enabled():
        SUPABASE_CLIENT.table("admins").update(
            {"password_hash": staff.get("password_hash")}
        ).eq("email", email).execute()
        return
    
    raise RuntimeError("Supabase/PostgreSQL is not configured/enabled!")


def authenticate_staff(admin_id, email, password):
    admin_id = admin_id.strip().lower()
    email = email.strip().lower()
    for account in load_staff_accounts():
        account_admin_id = (account.get("admin_id") or "").strip().lower()
        account_email = (account.get("email") or "").strip().lower()
        account_name = (account.get("name") or "").strip().lower()

        # Match against Email, Staff ID, or Name
        login_matches = (
            (email and email == account_email)
            or (admin_id and admin_id == account_admin_id)
            or (admin_id and admin_id == account_name)
        )

        if login_matches and check_password_hash(account.get("password_hash", ""), password):
            return account

    return None


def employee_task_matches(record, staff_name, staff_email, staff_id=""):
    assigned_to = (record.get("assigned_to") or "").strip().lower()
    staff_name = staff_name.strip().lower()
    staff_email = staff_email.strip().lower()
    staff_id = staff_id.strip().lower()
    identities = {value for value in (staff_name, staff_email, staff_id) if value}
    return bool(
        assigned_to
        and (
            assigned_to in identities
            or any(name_part and assigned_to == name_part for name_part in staff_name.split())
            or (staff_name and assigned_to in staff_name)
        )
    )


def update_employee_request_fields(request_id, payload, staff_name, staff_email, staff_id):
    record = load_single_request_status(request_id)
    if not record:
        return None, "Task not found."

    if not employee_task_matches(record, staff_name, staff_email, staff_id):
        return None, "This task is not assigned to your account."

    # Save updates
    if "status" in payload:
        record["status"] = str(payload.get("status", "")).strip()

    for field in ["risk_score", "industry_sector", "sector", "state", "business_age", "report_year", "photo_status"]:
        if field in payload:
            record[field] = str(payload.get(field, "")).strip()

    record["updated_at"] = iso_utc_now()
    enriched = enrich_request_record(record)
    save_single_request_status(enriched)
    return enriched, None


def load_request_statuses():
    cached = GLOBAL_CACHE.get("request_statuses")
    if cached is not None:
        return cached

    if postgres_enabled():
        raw_statuses = load_postgres_request_statuses()
    elif supabase_enabled():
        raw_statuses = load_supabase_request_statuses()
    else:
        raise RuntimeError("Supabase/PostgreSQL is not configured/enabled! Cannot load request statuses.")

    # Sort: High Priority/Overdue on top, then newest first (created_at descending)
    def get_sort_key(item):
        req_id, req = item
        priority_lower = (req.get("priority") or "").strip().lower()
        is_high = True if priority_lower == "high" else False
        
        status_lower = (req.get("status") or "").strip().lower()
        is_completed = status_lower in ("delivered", "completed", "resolved")
        due_to_str = req.get("due_to")
        
        is_overdue = False
        if due_to_str and not is_completed:
            due_to_dt = parse_datetime_value(due_to_str)
            if due_to_dt:
                now_dt = local_now()
                if due_to_dt.tzinfo is None:
                    due_to_dt = due_to_dt.replace(tzinfo=APP_TIMEZONE)
                if now_dt > due_to_dt:
                    is_overdue = True
                    
        priority_val = 2 if is_high else (1 if is_overdue else 0)
        created_at_str = req.get("created_at") or ""
        return (priority_val, created_at_str)

    sorted_items = sorted(raw_statuses.items(), key=get_sort_key, reverse=True)
    result = dict(sorted_items)
    GLOBAL_CACHE.set("request_statuses", result)
    return result


def save_request_statuses(statuses):
    GLOBAL_CACHE.invalidate("request_statuses")
    if postgres_enabled():
        save_postgres_request_statuses(statuses)
        return

    if supabase_enabled():
        save_supabase_request_statuses(statuses)
        return

    raise RuntimeError("Supabase/PostgreSQL is not configured/enabled! Cannot save request statuses.")


def save_single_request_status(record):
    """Upsert a single request record without touching other records."""
    GLOBAL_CACHE.invalidate("request_statuses")
    request_id = record.get("request_id", "").strip()
    if not request_id:
        return
    if "photo_status" not in record:
        record["photo_status"] = "Absent"

    if postgres_enabled():
        request_sql = """
            insert into public.crm_requests (
                request_id, client, target, target_company_code, assigned_to, report, status, request_type,
                service, photo_option, priority, address, city, pincode, gst, company_count, parsed_company_count, priority_summary,
                bulk_file, bulk_file_url, report_file, report_url, company_report,
                risk_score, industry_sector, state, business_age, report_year, photo_status,
                quantity, value, agency, agency_secondary, agency_cost, remark,
                created_at, updated_at
            )
            values (
                %(request_id)s, %(client)s, %(target)s, %(target_company_code)s, %(assigned_to)s, %(report)s, %(status)s,
                %(request_type)s, %(service)s, %(photo_option)s, %(priority)s, %(address)s, %(city)s, %(pincode)s, %(gst)s, %(company_count)s,
                %(parsed_company_count)s, %(priority_summary)s, %(bulk_file)s, %(bulk_file_url)s,
                %(report_file)s, %(report_url)s, %(company_report)s, %(risk_score)s,
                %(industry_sector)s, %(state)s, %(business_age)s, %(report_year)s, %(photo_status)s,
                %(quantity)s, %(value)s, %(agency)s, %(agency_secondary)s, %(agency_cost)s, %(remark)s,
                %(created_at)s, %(updated_at)s
            )
            on conflict (request_id) do update set
                client = excluded.client,
                target = excluded.target,
                target_company_code = excluded.target_company_code,
                assigned_to = excluded.assigned_to,
                report = excluded.report,
                status = excluded.status,
                request_type = excluded.request_type,
                service = excluded.service,
                photo_option = excluded.photo_option,
                priority = excluded.priority,
                address = excluded.address,
                city = excluded.city,
                pincode = excluded.pincode,
                gst = excluded.gst,
                company_count = excluded.company_count,
                parsed_company_count = excluded.parsed_company_count,
                priority_summary = excluded.priority_summary,
                bulk_file = excluded.bulk_file,
                bulk_file_url = excluded.bulk_file_url,
                report_file = excluded.report_file,
                report_url = excluded.report_url,
                company_report = excluded.company_report,
                risk_score = excluded.risk_score,
                industry_sector = excluded.industry_sector,
                state = excluded.state,
                business_age = excluded.business_age,
                report_year = excluded.report_year,
                photo_status = excluded.photo_status,
                quantity = excluded.quantity,
                value = excluded.value,
                agency = excluded.agency,
                agency_secondary = excluded.agency_secondary,
                agency_cost = excluded.agency_cost,
                remark = excluded.remark,
                updated_at = excluded.updated_at
        """
        company_sql = """
            insert into public.bulk_request_companies (
                request_id, row_number, company_name, company_code, legal_entity, address, state, city, pincode,
                gst_number, photo_option, contact_person, email, phone, priority, raw
            )
            values (
                %(request_id)s, %(row_number)s, %(company_name)s, %(company_code)s, %(legal_entity)s,
                %(address)s, %(state)s, %(city)s, %(pincode)s,
                %(gst_number)s, %(photo_option)s, %(contact_person)s, %(email)s, %(phone)s,
                %(priority)s, %(raw)s
            )
        """
        with get_postgres_connection() as connection:
            with connection.transaction():
                payload = record_to_supabase_request(record)
                payload["priority_summary"] = Jsonb(payload["priority_summary"])
                connection.execute(request_sql, payload)
                if record.get("request_type") == "Bulk":
                    connection.execute(
                        "delete from public.bulk_request_companies where request_id = %s",
                        (request_id,),
                    )
                    for company in record.get("bulk_companies") or []:
                        connection.execute(
                            company_sql,
                            {
                                "request_id": request_id,
                                "row_number": int(company.get("row_number") or 0),
                                "company_name": str(company.get("company_name") or "").strip(),
                                "company_code": str(company.get("company_code") or "").strip(),
                                "legal_entity": str(company.get("legal_entity") or "").strip(),
                                "address": str(company.get("address") or "").strip(),
                                "state": str(company.get("state") or "").strip(),
                                "city": str(company.get("city") or "").strip(),
                                "pincode": str(company.get("pincode") or "").strip(),
                                "gst_number": str(company.get("gst_number") or "").strip(),
                                "photo_option": str(company.get("photo_option") or "").strip(),
                                "contact_person": str(company.get("contact_person") or "").strip(),
                                "email": str(company.get("email") or "").strip(),
                                "phone": str(company.get("phone") or "").strip(),
                                "priority": str(company.get("priority") or "Medium").strip(),
                                "raw": Jsonb(company.get("raw") or {}),
                            },
                        )
        return

    if supabase_enabled():
        SUPABASE_CLIENT.table("crm_requests").upsert(
            record_to_supabase_request(record),
            on_conflict="request_id",
        ).execute()
        if record.get("request_type") == "Bulk":
            SUPABASE_CLIENT.table("bulk_request_companies").delete().eq("request_id", request_id).execute()
            companies = []
            for company in record.get("bulk_companies") or []:
                companies.append({
                    "request_id": request_id,
                    "row_number": int(company.get("row_number") or 0),
                    "company_name": company.get("company_name", ""),
                    "company_code": company.get("company_code", ""),
                    "legal_entity": company.get("legal_entity", ""),
                    "address": company.get("address", ""),
                    "state": company.get("state", ""),
                    "city": company.get("city", ""),
                    "pincode": company.get("pincode", ""),
                    "gst_number": company.get("gst_number", ""),
                    "photo_option": company.get("photo_option", ""),
                    "contact_person": company.get("contact_person", ""),
                    "email": company.get("email", ""),
                    "phone": company.get("phone", ""),
                    "priority": company.get("priority", "Medium"),
                    "raw": company.get("raw") or {},
                })
            if companies:
                SUPABASE_CLIENT.table("bulk_request_companies").insert(companies).execute()
        return

    raise RuntimeError("Supabase/PostgreSQL is not configured/enabled!")


def load_single_request_status(request_id):
    """Load a single request record by request_id without loading all records."""
    # Check cache first
    cached = GLOBAL_CACHE.get("request_statuses")
    if cached is not None and request_id in cached:
        return cached[request_id]

    if postgres_enabled():
        with get_postgres_connection() as connection:
            row = connection.execute(
                "select * from public.crm_requests where request_id = %s",
                (request_id,),
            ).fetchone()
        if not row:
            return None
        bulk_companies = None
        if row.get("request_type") == "Bulk":
            with get_postgres_connection() as connection:
                company_rows = connection.execute(
                    "select * from public.bulk_request_companies where request_id = %s order by row_number asc",
                    (request_id,),
                ).fetchall()
            bulk_companies = [
                {
                    "row_number": c.get("row_number"),
                    "company_name": c.get("company_name", ""),
                    "company_code": c.get("company_code", ""),
                    "legal_entity": c.get("legal_entity", ""),
                    "address": c.get("address", ""),
                    "state": c.get("state", ""),
                    "city": c.get("city", ""),
                    "pincode": c.get("pincode", ""),
                    "gst_number": c.get("gst_number", ""),
                    "photo_option": c.get("photo_option", ""),
                    "contact_person": c.get("contact_person", ""),
                    "email": c.get("email", ""),
                    "phone": c.get("phone", ""),
                    "priority": c.get("priority", "Medium"),
                    "raw": c.get("raw") or {},
                }
                for c in company_rows
            ]
        return supabase_request_to_record(row, bulk_companies)

    if supabase_enabled():
        result = SUPABASE_CLIENT.table("crm_requests").select("*").eq("request_id", request_id).execute()
        rows = result.data or []
        if not rows:
            return None
        row = rows[0]
        bulk_companies = None
        if row.get("request_type") == "Bulk":
            companies_result = (
                SUPABASE_CLIENT.table("bulk_request_companies")
                .select("*")
                .eq("request_id", request_id)
                .order("row_number", desc=False)
                .execute()
            )
            bulk_companies = [
                {
                    "row_number": c.get("row_number"),
                    "company_name": c.get("company_name", ""),
                    "company_code": c.get("company_code", ""),
                    "legal_entity": c.get("legal_entity", ""),
                    "address": c.get("address", ""),
                    "state": c.get("state", ""),
                    "city": c.get("city", ""),
                    "pincode": c.get("pincode", ""),
                    "gst_number": c.get("gst_number", ""),
                    "photo_option": c.get("photo_option", ""),
                    "contact_person": c.get("contact_person", ""),
                    "email": c.get("email", ""),
                    "phone": c.get("phone", ""),
                    "priority": c.get("priority", "Medium"),
                    "raw": c.get("raw") or {},
                }
                for c in (companies_result.data or [])
            ]
        return supabase_request_to_record(row, bulk_companies)

    raise RuntimeError("Supabase/PostgreSQL is not configured/enabled!")


def next_request_id(statuses, prefix="REQ"):
    request_numbers = []
    for request_id in statuses:
        match = re.match(rf"{re.escape(prefix)}-(\d+)$", request_id)
        if match:
            request_numbers.append(int(match.group(1)))

    return f"{prefix}-{(max(request_numbers) if request_numbers else REQUEST_ID_START) + 1}"


def normalize_excel_header(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def column_index(cell_reference):
    column_letters = re.match(r"[A-Z]+", cell_reference or "")
    if not column_letters:
        return 0

    index = 0
    for letter in column_letters.group(0):
        index = index * 26 + ord(letter) - ord("A") + 1
    return index - 1


def read_shared_strings(workbook_zip):
    if "xl/sharedStrings.xml" not in workbook_zip.namelist():
        return []

    root = ElementTree.fromstring(workbook_zip.read("xl/sharedStrings.xml"))
    strings = []
    for item in root.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}si"):
        text_parts = [
            node.text or ""
            for node in item.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
        ]
        strings.append("".join(text_parts))
    return strings


def first_sheet_path(workbook_zip):
    workbook_root = ElementTree.fromstring(workbook_zip.read("xl/workbook.xml"))
    relationships_root = ElementTree.fromstring(workbook_zip.read("xl/_rels/workbook.xml.rels"))

    relationships = {}
    for relationship in relationships_root:
        relationship_id = relationship.attrib.get("Id")
        target = relationship.attrib.get("Target", "")
        if relationship_id and target:
            relationships[relationship_id] = target

    sheet = next(workbook_root.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet"), None)
    if sheet is None:
        raise ValueError("No worksheet found in the Excel file.")

    relation_id = sheet.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
    target = relationships.get(relation_id)
    if not target:
        raise ValueError("Could not find the first worksheet in the Excel file.")

    if target.startswith("/"):
        return target.lstrip("/")
    if target.startswith("xl/"):
        return target
    return f"xl/{target}"


def cell_text(cell, shared_strings):
    cell_type = cell.attrib.get("t")

    if cell_type == "inlineStr":
        return "".join(
            node.text or ""
            for node in cell.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
        ).strip()

    value_node = cell.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v")
    if value_node is None or value_node.text is None:
        return ""

    value = value_node.text
    if cell_type == "s":
        try:
            return shared_strings[int(value)].strip()
        except (IndexError, ValueError):
            return ""

    return value.strip()


def parse_xlsx_rows(upload_file):
    upload_file.stream.seek(0)

    try:
        with zipfile.ZipFile(upload_file.stream) as workbook_zip:
            shared_strings = read_shared_strings(workbook_zip)
            worksheet_root = ElementTree.fromstring(workbook_zip.read(first_sheet_path(workbook_zip)))
    except zipfile.BadZipFile as error:
        raise ValueError("Upload a valid .xlsx Excel file.") from error

    parsed_rows = []
    for row in worksheet_root.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"):
        row_values = []
        for cell in row.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c"):
            index = column_index(cell.attrib.get("r", ""))
            while len(row_values) <= index:
                row_values.append("")
            row_values[index] = cell_text(cell, shared_strings)

        if any(value for value in row_values):
            parsed_rows.append(row_values)

    if len(parsed_rows) < 2:
        raise ValueError("The Excel file must include a header row and at least one company row.")

    headers = [header or f"Column {index + 1}" for index, header in enumerate(parsed_rows[0])]
    normalized_headers = [normalize_excel_header(header) for header in headers]

    # Detect if the first data row is a hint row
    data_rows = parsed_rows[1:]
    start_row_num = 2
    if data_rows:
        first_row_cells = [str(val).strip().lower() for val in data_rows[0]]
        is_hint = False
        known_hint_substrings = [
            "as per records",
            "internal code e.g.",
            "corporate entity or",
            "street name, building",
            "union territory of",
            "followed by 6-digit",
            "valid gst or gstin",
            "yes or no"
        ]
        for cell in first_row_cells:
            normalized_cell = " ".join(cell.split())
            if any(sub in normalized_cell for sub in known_hint_substrings):
                is_hint = True
                break
        if is_hint:
            data_rows = data_rows[1:]
            start_row_num = 3

    rows = []
    for row_number, values in enumerate(data_rows[:MAX_BULK_PREVIEW_ROWS], start=start_row_num):
        raw = {}
        for index, header in enumerate(headers):
            raw[header] = values[index] if index < len(values) else ""

        normalized = {}
        for field_name, aliases in EXCEL_COLUMN_ALIASES.items():
            match_index = next(
                (index for index, header in enumerate(normalized_headers) if header in aliases),
                None,
            )
            normalized[field_name] = values[match_index] if match_index is not None and match_index < len(values) else ""

        normalized["company_name"] = normalized["company_name"] or next(
            (value for value in values if value),
            f"Company row {row_number}",
        )

        # Auto-detect priority from Excel; validate and fall back to Medium
        raw_priority = str(normalized.get("priority") or "").strip().title()
        priority_val = raw_priority if raw_priority in PRIORITY_VALUES else "Medium"

        rows.append(
            {
                "row_number":     row_number,
                "company_name":   normalized["company_name"],
                "company_code":   normalized["company_code"],
                "legal_entity":   normalized["service_type"],
                "service_type":   normalized["service_type"],
                "address":        normalized["address"],
                "state":          normalized["state"],
                "city":           normalized["city"],
                "pincode":        normalized["pincode"],
                "gst_number":     normalized["gst_number"],
                "photo_option":   normalized["photo_option"],
                "contact_person": normalized["contact_person"],
                "email":          normalized["email"],
                "phone":          normalized["phone"],
                "priority":       priority_val,
                "raw":            raw,
            }
        )

    upload_file.stream.seek(0)
    return {"headers": headers, "rows": rows, "truncated": len(parsed_rows) - 1 > MAX_BULK_PREVIEW_ROWS}


def parse_bulk_companies(form_data, upload_file=None):
    rows_payload = form_data.get("bulk_rows_json", "").strip()

    if rows_payload:
        try:
            rows = json.loads(rows_payload)
        except json.JSONDecodeError as error:
            raise ValueError("Could not read the company priority list.") from error
    elif upload_file and upload_file.filename:
        rows = parse_xlsx_rows(upload_file)["rows"]
    else:
        rows = []

    companies = []
    for index, row in enumerate(rows, start=1):
        priority = str(row.get("priority") or "Medium").strip().title()
        if priority not in PRIORITY_VALUES:
            raise ValueError(f"Choose a valid priority for company row {index}.")

        company_name = str(row.get("company_name") or "").strip()
        if not company_name:
            raise ValueError(f"Company row {index} is missing the company name.")

        companies.append(
            {
                "row_number":     row.get("row_number") or index + 1,
                "company_name":   company_name,
                "company_code":   str(row.get("company_code") or "").strip(),
                "legal_entity":   str(row.get("legal_entity") or row.get("service_type") or "").strip(),
                "service_type":   str(row.get("service_type") or "").strip(),
                "address":        str(row.get("address") or "").strip(),
                "state":          str(row.get("state") or "").strip(),
                "city":           str(row.get("city") or "").strip(),
                "pincode":        str(row.get("pincode") or "").strip(),
                "gst_number":     str(row.get("gst_number") or "").strip(),
                "photo_option":   str(row.get("photo_option") or "").strip(),
                "contact_person": str(row.get("contact_person") or "").strip(),
                "email":          str(row.get("email") or "").strip(),
                "phone":          str(row.get("phone") or "").strip(),
                "priority":       priority,
                "raw":            row.get("raw") or {},
            }
        )

    return companies


def create_user_request(form_data, upload_file=None):
    statuses = load_request_statuses()
    request_mode = form_data.get("request_mode", "single")
    client = session.get("company") or session.get("user") or "Customer"
    user_email = session.get("email")

    if request_mode == "single":
        required_single_fields = {
            "company_name":        "Corporate name",
            "target_company_code": "Customer code",
            "gstin":               "GSTIN",
            "company_address":     "Address",
            "company_state":       "State",
            "company_city":        "City",
            "company_pincode":     "Pin code",
        }
        for field_name, label in required_single_fields.items():
            if not form_data.get(field_name, "").strip():
                raise ValueError(f"{label} is required to submit a request.")

        gstin_value = form_data.get("gstin", "").strip()

        request_prefix = "REQ"
        request_id = next_request_id(statuses, request_prefix)

        # Credit deduction logic
        if user_email and user_email in REGISTERED_USERS:
            recalculate_user_credits_balance(user_email)
            user_data = REGISTERED_USERS[user_email]
            current_balance = int(user_data.get("credit_balance") or 0)
            
            if current_balance < 1:
                raise ValueError("Insufficient credits. 1 credit is required per request.")

            user_data["credit_balance"] = current_balance - 1
            save_single_user(user_email)

            # Log deduction transaction — save only the new record, not the entire list
            deduction = enrich_credit_transaction({
                "created_at": iso_utc_now(),
                "admin": "System",
                "user_email": user_email,
                "username": user_data.get("username", ""),
                "company": user_data.get("company", ""),
                "credits_added": 0,
                "credits_deducted": 1,
                "previous_balance": current_balance,
                "available_balance": current_balance - 1,
                "amount_received": 0,
                "transaction_id": request_id,
                "transaction_type": "deduction",
                "credits_valid_till": "",
            })
            save_single_credit_transaction(deduction)
        elif session.get("role") != "admin": # Allow admins to create requests if needed without credits
            raise ValueError("User account not found or credits could not be verified.")

        record = {
            "request_id": request_id,
            "created_at": iso_utc_now(),
            "updated_at": iso_utc_now(),
            "client": client,
            "target": form_data.get("company_name", "").strip() or "Company verification",
            "target_company_code": form_data.get("target_company_code", "").strip(),
            "assigned_to": "Unassigned",
            "report": "Awaiting upload",
            "status": "Pending",
            "request_type": "Single",
            "service": form_data.get("service_type", "").strip(),
            "photo_option": form_data.get("photo_option", "without_photos").strip() or "without_photos",
            "priority": form_data.get("priority", "Medium").strip(),
            "address": ", ".join(filter(None, [
                form_data.get("company_address", "").strip(),
                form_data.get("company_city", "").strip(),
                form_data.get("company_state", "").strip(),
                form_data.get("company_pincode", "").strip(),
            ])),
            "city": form_data.get("company_city", "").strip(),
            "state": form_data.get("company_state", "").strip(),
            "pincode": form_data.get("company_pincode", "").strip(),
            "gst": form_data.get("gstin", form_data.get("gst_number", "")).strip(),
        }
        statuses[request_id] = enrich_request_record(record)
        save_single_request_status(statuses[request_id])
        return request_id

    else:  # request_mode == "bulk"
        companies = parse_bulk_companies(form_data, upload_file)
        if not companies:
            raise ValueError("No companies found in the bulk upload Excel file.")

        num_companies = len(companies)
        check_3rd_party = form_data.get("check_3rd_party") == "on"
        cost_per_company = 3 if check_3rd_party else 1
        required_credits = num_companies * cost_per_company

        # Credit validation and deduction for all companies in the bulk upload
        if user_email and user_email in REGISTERED_USERS:
            recalculate_user_credits_balance(user_email)
            user_data = REGISTERED_USERS[user_email]
            current_balance = int(user_data.get("credit_balance") or 0)
            
            if current_balance < required_credits:
                raise ValueError(
                    f"Insufficient credits. {required_credits} credit{'s' if required_credits != 1 else ''} required for {num_companies} {'company' if num_companies == 1 else 'companies'} (1 credit per report). "
                    f"Your current balance is {current_balance} credit{'s' if current_balance != 1 else ''}."
                )
            
            user_data["credit_balance"] = current_balance - required_credits
            save_single_user(user_email)
        elif session.get("role") != "admin": # Allow admins to create requests if needed without credits
            raise ValueError("User account not found or credits could not be verified.")

        # Save the bulk excel file once
        bulk_file = ""
        bulk_file_url = ""
        if upload_file and upload_file.filename:
            BULK_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
            safe_name = secure_filename(upload_file.filename)
            timestamp_prefix = int(datetime.now(timezone.utc).timestamp())
            filename = f"bulk-{timestamp_prefix}-{safe_name}"
            upload_file.save(BULK_UPLOADS_DIR / filename)
            bulk_file = safe_name
            bulk_file_url = url_for("download_bulk_upload", filename=filename)

        first_request_id = None
        created_request_ids = []
        credit_transactions_to_add = []

        for idx, company in enumerate(companies):
            # Generate the next REQ ID
            request_id = next_request_id(statuses, "BULK")
            if first_request_id is None:
                first_request_id = request_id
            created_request_ids.append(request_id)

            # Map the company photo option:
            photo_val = str(company.get("photo_option") or "").strip().lower()
            photo_option = "with_photos" if photo_val in ["yes", "y", "with_photos", "with photos"] else "without_photos"

            # Map the service type:
            service_val = str(company.get("service_type") or "").strip().lower()
            if "non-corporate" in service_val or "non corporate" in service_val:
                service = "non-corporate-entities"
            else:
                service = "corporate-entity"

            # Construct address nicely
            address_parts = [
                str(company.get("address") or "").strip(),
                str(company.get("city") or "").strip(),
                str(company.get("state") or "").strip(),
                str(company.get("pincode") or "").strip(),
            ]
            full_address = ", ".join(filter(None, address_parts))

            record = {
                "request_id": request_id,
                "created_at": iso_utc_now(),
                "updated_at": iso_utc_now(),
                "client": client,
                "target": str(company.get("company_name") or "").strip(),
                "target_company_code": str(company.get("company_code") or "").strip(),
                "assigned_to": "Unassigned",
                "report": "Awaiting upload",
                "status": "Pending",
                "request_type": "Bulk",
                "service": service,
                "photo_option": photo_option,
                "priority": str(company.get("priority") or "Medium").strip().title(),
                "address": full_address,
                "city": str(company.get("city") or "").strip(),
                "state": str(company.get("state") or "").strip(),
                "pincode": str(company.get("pincode") or "").strip(),
                "gst": str(company.get("gst_number") or "").strip(),
                "bulk_file": bulk_file,
                "bulk_file_url": bulk_file_url,
                "report_url": bulk_file_url or "",
            }

            # Save in statuses dict dynamically so next_request_id gets incremented correctly in next loop iteration
            statuses[request_id] = enrich_request_record(record)
            save_single_request_status(statuses[request_id])

            # Prepare credit transaction log entry if not admin
            if user_email and user_email in REGISTERED_USERS:
                deduction = {
                    "created_at": iso_utc_now(),
                    "admin": "System",
                    "user_email": user_email,
                    "username": user_data.get("username", ""),
                    "company": user_data.get("company", ""),
                    "credits_added": 0,
                    "credits_deducted": cost_per_company,
                    "previous_balance": current_balance - (idx * cost_per_company),
                    "available_balance": current_balance - ((idx + 1) * cost_per_company),
                    "amount_received": 0,
                    "transaction_id": request_id,
                    "transaction_type": "deduction",
                    "credits_valid_till": "",
                }
                credit_transactions_to_add.append(enrich_credit_transaction(deduction))

        # Write credit transactions — one per company to avoid re-saving the full list
        for deduction in credit_transactions_to_add:
            save_single_credit_transaction(deduction)

        return first_request_id


def normalize_company_tokens(company_name):
    words = re.findall(r"[a-z0-9]+", company_name.lower())
    return [word for word in words if word not in COMPANY_SUFFIXES]


def email_domain(email):
    return email.rsplit("@", 1)[-1].lower()


def company_matches_email_domain(company_name, email):
    domain = email_domain(email)
    if domain in PUBLIC_EMAIL_DOMAINS:
        return False

    domain_parts = domain.split(".")
    if len(domain_parts) < 2:
        return False

    registrable_name = domain_parts[-2]
    company_tokens = normalize_company_tokens(company_name)
    if not company_tokens:
        return False

    compact_company = "".join(company_tokens)
    acronym = "".join(token[0] for token in company_tokens if token)
    allowed_names = {compact_company, acronym, *company_tokens}

    return registrable_name in allowed_names or any(
        name and (name in registrable_name or registrable_name in name)
        for name in allowed_names
        if len(name) >= 3
    )


def validate_email(email):
    if not email:
        return "Email is required."
    if not EMAIL_PATTERN.match(email):
        return "Enter a valid email address."
    if email_domain(email) in PUBLIC_EMAIL_DOMAINS:
        return "Use your company email address, not a personal email provider."
    return None


def validate_password(password):
    if not password:
        return "Password is required."
    if not PASSWORD_PATTERN.match(password):
        return (
            "Password must be at least 8 characters and include uppercase, "
            "lowercase, number, and special character."
        )
    return None


def validate_signup_form(form):
    username = form.get("username", "").strip()
    email = form.get("email", "").strip().lower()
    company = form.get("company", "").strip()
    phone = form.get("phone", "").strip()
    gstin = form.get("gstin", "").strip()
    password = form.get("password", "")
    confirm_password = form.get("confirm_password", "")
    errors = []

    if not username:
        errors.append("User name is required.")
    if not company:
        errors.append("Company name is required.")
    if not phone:
        errors.append("Phone number is required.")

    email_error = validate_email(email)
    if email_error:
        errors.append(email_error)

    password_error = validate_password(password)
    if password_error:
        errors.append(password_error)

    if password != confirm_password:
        errors.append("Password and confirm password must match.")

    if email and email in REGISTERED_USERS:
        errors.append("An account already exists for this email.")

    return {
        "username": username,
        "email": email,
        "company": company,
        "phone": phone,
        "gstin": gstin,
        "password": password,
    }, errors


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("user") or session.get("run_id") != APP_RUN_ID or session.get("role") != "user":
            session.clear()
            return redirect(url_for("signin"))

        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if (
            not session.get("user")
            or session.get("run_id") != APP_RUN_ID
            or session.get("role") != "admin"
        ):
            session.clear()
            return redirect(url_for("admin_signin"))

        return view(*args, **kwargs)

    return wrapped_view


def employee_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if (
            not session.get("user")
            or session.get("run_id") != APP_RUN_ID
            or session.get("role") != "employee"
        ):
            session.clear()
            return redirect(url_for("employee_signin"))

        return view(*args, **kwargs)

    return wrapped_view


@app.route("/css/<path:filename>")
def css_files(filename):
    legacy_names = {
        "Request.css": "request.css",
    }
    return app.send_static_file(f"css/{legacy_names.get(filename, filename)}")


@app.route("/images/<path:filename>")
def image_files(filename):
    return app.send_static_file(f"images/{filename}")


@app.route("/js/<path:filename>")
def js_files(filename):
    return app.send_static_file(f"js/{filename}")


@app.route("/admin-signin-assets/<path:filename>")
def admin_signin_assets(filename):
    asset_map = {
        "admin-signin.css": "css/admin/admin-signin.css",
        "admin-signin.js": "js/admin/admin-signin.js",
    }
    return app.send_static_file(asset_map.get(filename, filename))


@app.route("/admin-dashboard-assets/<path:filename>")
def admin_dashboard_assets(filename):
    asset_map = {
        "request-log.css": "css/admin/request-log.css",
        "request-log.js": "js/admin/request-log.js",
    }
    return app.send_static_file(asset_map.get(filename, filename))


@app.route("/navbar.html")
@login_required
def navbar_partial():
    email = session.get("email", "")
    recalculate_user_credits_balance(email)
    user = REGISTERED_USERS.get(email, {})
    username = user.get("username") or session.get("user") or "User"
    company = user.get("company") or session.get("company") or "Company"
    credit_balance = int(user.get("credit_balance") or 0)
    initial = (username or company or "U").strip()[:1].upper()

    if not session.get("csrf_token"):
        session["csrf_token"] = token_hex(32)

    return render_template(
        "partials/navbar.html",
        user_email=email,
        user_name=username,
        user_company=company,
        user_initial=initial,
        credit_balance=credit_balance,
        user_phone=user.get("phone", ""),
        user_gstin=user.get("gstin", ""),
        csrf_token=session.get("csrf_token"),
    )


@app.route("/")
def home():
    if session.get("user") and session.get("run_id") == APP_RUN_ID:
        if session.get("role") == "admin":
            return redirect(url_for("admin_dashboard"))

        return redirect(url_for("dashboard_page"))

    return render_template("index.html")


@app.route("/signin", methods=["GET", "POST"])
def signin():
    if request.method == "POST":
        reload_registered_users()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        company_submitted = request.form.get("company", "").strip()
        
        try:
            recalculate_user_credits_balance(email)
        except Exception as _e:
            logger.warning("Credit recalculation failed during signin (non-fatal): %s", _e)
        user = REGISTERED_USERS.get(email)

        if not user or not check_password_hash(user["password_hash"], password):
            return render_template(
                "auth/signin.html",
                error="Invalid registered email or password.",
                form_data=request.form,
            ), 400

        if not user.get("is_active", True):
            return render_template(
                "auth/signin.html",
                error="This account has been blocked by the admin. Please contact support.",
                form_data=request.form,
            ), 403

        registered_company = user.get("company", "").strip()

        if normalize_company(company_submitted) != normalize_company(registered_company):
            return render_template(
                "auth/signin.html",
                error="Company name does not match the registered user.",
                form_data=request.form,
            ), 400

        session["user"] = user["username"]
        session["email"] = user["email"]
        session["company"] = user["company"]
        session["role"] = "user"
        session["run_id"] = APP_RUN_ID
        session["csrf_token"] = token_hex(32)

        return redirect(url_for("dashboard_page"))

    return render_template("auth/signin.html")


@app.route("/signin.html", methods=["GET", "POST"])
def signin_html():
    return signin()


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        reload_registered_users()
        form_data, errors = validate_signup_form(request.form)

        if errors:
            return render_template(
                "auth/signup.html",
                errors=errors,
                form_data=form_data,
            ), 400

        REGISTERED_USERS[form_data["email"]] = {
            "username": form_data["username"],
            "email": form_data["email"],
            "company": form_data["company"],
            "phone": form_data["phone"],
            "gstin": form_data["gstin"],
            "password_hash": generate_password_hash(form_data["password"]),
        "credit_balance": 0,
        "is_active": True,
        "access_code": ''.join(__import__('secrets').choice(__import__('string').ascii_uppercase + __import__('string').digits) for _ in range(8)),
    }
    
        save_registered_users()

        session["user"] = form_data["username"]
        session["email"] = form_data["email"]
        session["company"] = form_data["company"]
        session["role"] = "user"
        session["run_id"] = APP_RUN_ID
        session["csrf_token"] = token_hex(32)

        return redirect(url_for("dashboard_page", signup="ok"))

    return render_template("auth/signup.html")


@app.route("/update-profile", methods=["POST"])
@login_required
def update_profile():
    payload = request.form if request.form else (request.get_json(silent=True) or {})
    email = session.get("email", "")
    
    if not email or email not in REGISTERED_USERS:
        return jsonify({"ok": False, "error": "User session not found."}), 401
        
    user = REGISTERED_USERS[email]
    old_email = email
    email_changed = False
    
    if "company" in payload:
        company_name = str(payload.get("company") or "").strip()
        if not company_name:
            return jsonify({"ok": False, "error": "Company name cannot be empty."}), 400
        user["company"] = company_name
        session["company"] = company_name
        
    if "username" in payload:
        username = str(payload.get("username") or "").strip()
        if not username:
            return jsonify({"ok": False, "error": "Username cannot be empty."}), 400
        user["username"] = username
        session["user"] = username
        
    if "phone" in payload:
        phone = str(payload.get("phone") or "").strip()
        user["phone"] = phone
        
    if "gstin" in payload:
        gstin = str(payload.get("gstin") or "").strip()
        user["gstin"] = gstin
        
    if "email" in payload:
        new_email = str(payload.get("email") or "").strip().lower()
        if not new_email:
            return jsonify({"ok": False, "error": "Email cannot be empty."}), 400
        email_error = validate_email(new_email)
        if email_error:
            return jsonify({"ok": False, "error": email_error}), 400
        if new_email != old_email:
            if new_email in REGISTERED_USERS:
                return jsonify({"ok": False, "error": "This email is already registered."}), 400
            
            user_data = REGISTERED_USERS.pop(old_email)
            user_data["email"] = new_email
            REGISTERED_USERS[new_email] = user_data
            session["email"] = new_email
            email_changed = True
            
    if "password" in payload:
        new_password = str(payload.get("password") or "").strip()
        if not new_password:
            return jsonify({"ok": False, "error": "Password cannot be empty."}), 400
        password_error = validate_password(new_password)
        if password_error:
            return jsonify({"ok": False, "error": password_error}), 400
            
        current_email = new_email if email_changed else old_email
        REGISTERED_USERS[current_email]["password_hash"] = generate_password_hash(new_password)

    if postgres_enabled() and email_changed:
        with get_postgres_connection() as connection:
            with connection.transaction():
                connection.execute("delete from public.crm_users where email = %s", (old_email,))
                
    save_registered_users()
    return jsonify({"ok": True, "message": "Profile updated successfully."})


@app.route("/sign-uppp.html")
def signup_html():
    return signup()


@app.route("/admin-signin", methods=["GET", "POST"])
def admin_signin():
    if request.method == "POST":
        admin_id = request.form.get("admin_id", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        staff = authenticate_staff(admin_id, email, password)

        if not staff or staff.get("role") != "admin":
            return render_template(
                "auth/admin_signin.html",
                error="Invalid Admin ID, email, or password.",
                form_data=request.form,
            ), 400

        session.clear()  # Ensure a fresh session
        session["user"] = staff.get("name") or staff.get("admin_id") or "Admin"
        session["email"] = staff.get("email", "")
        session["company"] = request.form.get("access_group", "").strip() or "Operations Admin"
        session["staff_id"] = staff.get("admin_id", "")
        session["role"] = "admin"
        session["run_id"] = APP_RUN_ID
        session["csrf_token"] = token_hex(32)

        return redirect(url_for("admin_dashboard"))

    return render_template("auth/admin_signin.html")


@app.route("/employee-signin", methods=["GET", "POST"])
def employee_signin():
    if request.method == "POST":
        employee_id = request.form.get("employee_id", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        staff = authenticate_staff(employee_id, email, password)

        if not staff or staff.get("role") != "employee":
            return render_template(
                "auth/employee_signin.html",
                error="Invalid Employee ID, email, or password.",
                form_data=request.form,
            ), 400

        session.clear()  # Ensure a fresh session
        session["user"] = staff.get("name") or staff.get("admin_id") or "Analyst"
        session["email"] = staff.get("email", "")
        session["company"] = "Analyst Operations"
        session["staff_id"] = staff.get("admin_id", "")
        session["role"] = "employee"
        session["run_id"] = APP_RUN_ID
        session["csrf_token"] = token_hex(32)

        return redirect(url_for("employee_tasks"))

    return render_template("auth/employee_signin.html")


@app.route("/admin-login", methods=["POST"])
def admin_login():
    return redirect(url_for("admin_signin"))


# In-memory store for reset tokens to make forgot/reset password fully functional under pure Supabase mode
RESET_TOKENS_STORE = {}


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        reload_registered_users()
        email = request.form.get("email", "").strip().lower()
        user = REGISTERED_USERS.get(email)
        
        if user:
            # Generate a temporary reset token
            token = token_hex(16)
            # Save the token in-memory with expiry
            RESET_TOKENS_STORE[token] = {
                "email": email,
                "expiry": utc_now() + timedelta(hours=1)
            }
            
            # Show demo reset link in-place on the UI
            return render_template(
                "auth/forgot_password.html", 
                submitted_email=email,
                reset_link=url_for("reset_password", token=token, _external=True)
            )
        else:
            return render_template(
                "auth/forgot_password.html", 
                error="Email not found in our records."
            ), 404

    return render_template("auth/forgot_password.html")


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    reload_registered_users()
    
    # Retrieve token details from the in-memory store
    token_data = RESET_TOKENS_STORE.get(token)
    if not token_data:
        return "Invalid or expired reset token.", 400
        
    # Check if the token is expired (UTC comparison)
    if token_data["expiry"] < utc_now():
        RESET_TOKENS_STORE.pop(token, None)
        return "Invalid or expired reset token.", 400
        
    user_email = token_data["email"]

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        
        errors = []
        password_error = validate_password(password)
        if password_error:
            errors.append(password_error)
        if password != confirm_password:
            errors.append("Passwords do not match.")
            
        if errors:
            return render_template("auth/reset_password.html", errors=errors, token=token), 400
            
        # Update the password hash for the user
        user = REGISTERED_USERS[user_email]
        user["password_hash"] = generate_password_hash(password)
        
        # Save updating password hash directly back to Supabase
        save_registered_users()
        
        # Invalidate/consume token
        RESET_TOKENS_STORE.pop(token, None)
        
        return redirect(url_for("signin", message="Password reset successfully. Please login."))

    return render_template("auth/reset_password.html", token=token)


@app.route("/admin-forgot-password", methods=["GET", "POST"])
def admin_forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        staff = None
        for account in load_staff_accounts():
            if (account.get("email", "").strip().lower()) == email:
                staff = account
                break
        
        if staff:
            token = token_hex(16)
            RESET_TOKENS_STORE[token] = {
                "email": email,
                "expiry": utc_now() + timedelta(hours=1),
                "type": "admin"
            }
            return render_template(
                "auth/forgot_password.html",
                submitted_email=email,
                reset_link=url_for("admin_reset_password", token=token, _external=True)
            )
        else:
            return render_template(
                "auth/forgot_password.html",
                error="Email not found in our records."
            ), 404

    return render_template("auth/forgot_password.html")


@app.route("/admin-reset-password/<token>", methods=["GET", "POST"])
def admin_reset_password(token):
    token_data = RESET_TOKENS_STORE.get(token)
    if not token_data or token_data.get("type") != "admin":
        return "Invalid or expired reset token.", 400
    
    if token_data["expiry"] < utc_now():
        RESET_TOKENS_STORE.pop(token, None)
        return "Invalid or expired reset token.", 400
    
    admin_email = token_data["email"]

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        
        errors = []
        password_error = validate_password(password)
        if password_error:
            errors.append(password_error)
        if password != confirm_password:
            errors.append("Passwords do not match.")
        
        if errors:
            return render_template("auth/reset_password.html", errors=errors, token=token), 400
        
        staff = {"email": admin_email, "password_hash": generate_password_hash(password)}
        save_single_staff_account(staff)
        RESET_TOKENS_STORE.pop(token, None)
        
        return redirect(url_for("admin_signin", message="Password reset successfully. Please login."))

    return render_template("auth/reset_password.html", token=token)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("signin"))


@app.route("/request", methods=["GET", "POST"])
@login_required
def request_page():
    if request.method == "POST":
        request_mode = request.form.get("request_mode", "single")
        upload_file = request.files.get("bulk_file")

        if request_mode == "bulk":
            company_count = request.form.get("company_count", "").strip()

            if not company_count:
                return render_template(
                    "user/request.html",
                    request_error="Enter the number of companies for the bulk upload.",
                ), 400

            if not upload_file or not upload_file.filename:
                return render_template(
                    "user/request.html",
                    request_error="Upload an Excel file for the bulk request.",
                ), 400

            if Path(upload_file.filename).suffix.lower() not in ALLOWED_BULK_EXTENSIONS:
                return render_template(
                    "user/request.html",
                    request_error="Upload only .xlsx Excel files.",
                ), 400

        try:
            request_id = create_user_request(request.form, upload_file)
        except ValueError as error:
            return render_template("user/request.html", request_error=str(error)), 400
        except Exception as error:
            logger.exception("Unexpected error during request creation: %s", error)
            return render_template(
                "user/request.html",
                request_error="An unexpected server error occurred while submitting your request. Please try again in a moment.",
            ), 500

        return redirect(url_for("tracking_page", request_id=request_id))

    return render_template("user/request.html")


@app.route("/bulk-preview", methods=["POST"])
@login_required
def bulk_preview():
    upload_file = request.files.get("bulk_file")

    if not upload_file or not upload_file.filename:
        return jsonify({"ok": False, "error": "Upload an Excel file first."}), 400

    if Path(upload_file.filename).suffix.lower() not in ALLOWED_BULK_EXTENSIONS:
        return jsonify({"ok": False, "error": "Upload only .xlsx Excel files."}), 400

    try:
        preview = parse_xlsx_rows(upload_file)
    except ValueError as error:
        return jsonify({"ok": False, "error": str(error)}), 400

    return jsonify({"ok": True, **preview})


@app.route("/admin-dashboard")
@admin_required
def admin_dashboard():
    requests_data = list(load_request_statuses().values())
    
    pending_count = 0
    assigned_count = 0
    completed_count = 0
    delivered_count = 0
    unassigned_count = 0
    
    for req in requests_data:
        is_unassigned = (req.get("assigned_to") or "Unassigned") == "Unassigned"
        if is_unassigned:
            unassigned_count += 1
            
        bucket = req.get("status_bucket") or request_status_bucket(req.get("status"))
        if bucket == "delivered":
            delivered_count += 1
        elif bucket == "completed":
            completed_count += 1
        else:
            if is_unassigned:
                pending_count += 1
            else:
                assigned_count += 1
                
    status_counts = request_status_counts(requests_data)

    # Employee task summary
    employee_task_summary = []
    try:
        staff_accounts = load_staff_accounts()
        employees_list = [s for s in staff_accounts if s.get("role") == "employee"]
        for emp in employees_list:
            emp_name = emp.get("name", "")
            emp_email = emp.get("email", "")
            assigned_tasks = [r for r in requests_data if r.get("assigned_to") == emp_name or r.get("assigned_to") == emp_email]
            emp_pending = sum(1 for t in assigned_tasks if request_status_bucket(t.get("status")) not in ("delivered", "completed"))
            emp_completed = sum(1 for t in assigned_tasks if request_status_bucket(t.get("status")) in ("delivered", "completed"))
            employee_task_summary.append({
                "name": emp_name,
                "email": emp_email,
                "total": len(assigned_tasks),
                "pending": emp_pending,
                "completed": emp_completed
            })
    except Exception:
        employee_task_summary = []

    employee_task_summary.sort(key=lambda x: x["pending"], reverse=True)
    
    return render_template(
        "admin/dashboard.html",
        requests=requests_data,
        total_count=len(requests_data),
        pending_count=pending_count,
        assigned_count=assigned_count,
        completed_count=completed_count,
        delivered_count=delivered_count,
        status_counts=status_counts,
        unassigned_count=unassigned_count,
        employee_task_summary=employee_task_summary
    )


@app.route("/admin-requests")
@admin_required
def admin_requests():
    all_requests = list(load_request_statuses().values())
    
    # Precompute available reports for each target company
    target_reports = {}
    for req in all_requests:
        t = req.get("target")
        if t and req.get("report_url"):
            target_reports[t] = {
                "report_file": req.get("report_file", ""),
                "report": req.get("report", ""),
                "report_url": req.get("report_url", "")
            }
            
    for req in all_requests:
        t = req.get("target")
        if t and not req.get("report_url") and t in target_reports:
            req["suggested_report"] = target_reports[t]
            
    try:
        staff_accounts = load_staff_accounts()
        employees = [s["name"] for s in staff_accounts if s.get("role") == "employee"]
    except Exception:
        employees = [s["name"] for s in DEFAULT_STAFF_ACCOUNTS if s.get("role") == "employee"]

    # Ensure already assigned analysts are also available in the dropdown options
    employees_set = set(employees)
    for req in all_requests:
        assignee = req.get("assigned_to", "Unassigned")
        if assignee and assignee.lower() != "unassigned" and assignee not in employees_set:
            employees.append(assignee)
            employees_set.add(assignee)

    unassigned_count = sum(1 for req in all_requests if (req.get("assigned_to") or "Unassigned") == "Unassigned")
    
    return render_template(
        "admin/request_log.html",
        requests=all_requests,
        employees=employees,
        unassigned_count=unassigned_count
    )


@app.route("/employee-tasks")
@employee_required
def employee_tasks():
    staff_name = session.get("user", "")
    staff_email = session.get("email", "")
    staff_id = session.get("staff_id", "")
    all_requests = list(load_request_statuses().values())
    assigned_requests = [
        item
        for item in all_requests
        if employee_task_matches(item, staff_name, staff_email, staff_id)
    ]
    
    # Sort to push 'Delivered' requests to the bottom
    assigned_requests.sort(key=lambda x: x.get("status") == "Delivered")

    return render_template(
        "admin/employee_tasks.html",
        requests=assigned_requests,
        employee_name=staff_name,
        employee_email=staff_email,
        employee_id=staff_id,
        state_options=INDIA_STATE_OPTIONS
    )


@app.route("/employee-task-update", methods=["POST"])
@employee_required
def employee_task_update():
    payload = request.form if request.form else (request.get_json(silent=True) or {})
    request_id = payload.get("request_id", "").strip()
    if not request_id:
        return jsonify({"ok": False, "error": "Request ID is required."}), 400

    record, error = update_employee_request_fields(
        request_id,
        payload,
        session.get("user", ""),
        session.get("email", ""),
        session.get("staff_id", ""),
    )
    if error:
        return jsonify({"ok": False, "error": error}), 403 if "assigned" in error else 404

    # Handle report file upload
    uploaded_report = request.files.get("report_file")
    if uploaded_report and uploaded_report.filename:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = secure_filename(uploaded_report.filename)
        filename = f"{secure_filename(request_id)}-{safe_name}"
        uploaded_report.save(REPORTS_DIR / filename)
        
        # Update the record with file info
        updated_record = load_single_request_status(request_id)
        updated_record["report"] = safe_name
        updated_record["report_file"] = filename
        updated_record["report_url"] = url_for("download_report", filename=filename)
        updated_record["status"] = "Report Generated"
        
        enriched = enrich_request_record(updated_record)
        save_single_request_status(enriched)
        record = enriched

    # Log to audit trail
    changes = {k: v for k, v in payload.items() if k not in ['request_id', 'csrf_token']}
    log_audit_entry(
        "SAVE_TASK_DATA",
        session.get("email"),
        {
            "request_id": request_id,
            "fields_updated": changes
        },
        employee_name=session.get("user")
    )

    return jsonify({"ok": True, "record": record})


@app.route("/employee-task-deliver", methods=["POST"])
@employee_required
def employee_task_deliver():
    payload = request.form if request.form else (request.get_json(silent=True) or {})
    request_id = payload.get("request_id", "").strip()
    if not request_id:
        return jsonify({"ok": False, "error": "Request ID is required."}), 400

    record = load_single_request_status(request_id)
    if not record:
        return jsonify({"ok": False, "error": "Record not found."}), 404

    staff_name = session.get("user", "")
    staff_email = session.get("email", "")
    staff_id = session.get("staff_id", "")
    if not employee_task_matches(record, staff_name, staff_email, staff_id):
        return jsonify({"ok": False, "error": "Task not assigned to you."}), 403

    # Backend validation
    required_fields = ["risk_score", "industry_sector", "sector", "state", "business_age", "report_year"]
    for field in required_fields:
        val = payload.get(field)
        if not val or not str(val).strip():
            return jsonify({"ok": False, "error": f"Missing required field: {field.replace('_', ' ')}"}), 400
            
    if not record.get("report_file"):
        return jsonify({"ok": False, "error": "Report file is required before delivery."}), 400

    # Save all the data on delivery
    record["risk_score"] = payload.get("risk_score", "N/A")
    record["industry_sector"] = payload.get("industry_sector", "N/A")
    record["sector"] = payload.get("sector", "N/A")
    record["state"] = payload.get("state", "N/A")
    record["business_age"] = payload.get("business_age", "N/A")
    record["report_year"] = payload.get("report_year", "")
    if "photo_status" in payload:
        record["photo_status"] = payload.get("photo_status")
    record["status"] = "Delivered"
    record["delivered_at"] = iso_utc_now()
    record["updated_at"] = iso_utc_now()

    enriched = enrich_request_record(record)
    save_single_request_status(enriched)

    # Send delivery email
    try:
        smtp_server = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
        smtp_port = int(os.environ.get("SMTP_PORT", 587))
        smtp_user = os.environ.get("SMTP_USER", "")
        smtp_pass = os.environ.get("SMTP_PASSWORD", "")
        client_email = record.get("client_email", "")

        if smtp_user and smtp_pass and client_email:
            msg = EmailMessage()
            msg['Subject'] = f"Report Delivered: {record.get('target', 'Your Request')}"
            msg['From'] = smtp_user
            msg['To'] = client_email
            msg.set_content(f"Hello,\n\nThe report for your request '{record.get('target', 'Task')}' has been successfully generated and delivered.\nPlease find it attached to this email.\n\nThank you.")

            report_file = record.get("report_file")
            if report_file:
                file_path = REPORTS_DIR / report_file
                if file_path.exists():
                    import mimetypes
                    ctype, encoding = mimetypes.guess_type(str(file_path))
                    if ctype is None or encoding is not None:
                        ctype = 'application/octet-stream'
                    maintype, subtype = ctype.split('/', 1)
                    with open(file_path, 'rb') as fp:
                        msg.add_attachment(fp.read(), maintype=maintype, subtype=subtype, filename=report_file)

            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
    except Exception as e:
        logger.error("Failed to send delivery email: %s", e)

    # Log to audit trail
    log_audit_entry(
        "DELIVER_REQUEST",
        staff_email,
        {
            "request_id": request_id,
            "company": record.get("target"),
            "risk_score": payload.get("risk_score"),
            "industry_sector": payload.get("industry_sector"),
            "state": payload.get("state"),
            "business_age": payload.get("business_age")
        },
        employee_name=staff_name
    )

    return jsonify({"ok": True, "record": enriched})


@app.route("/employee-generate-report", methods=["POST"])
@employee_required
def employee_generate_report():
    payload = request.form if request.form else (request.get_json(silent=True) or {})
    request_id = payload.get("request_id", "").strip()
    if not request_id:
        return jsonify({"ok": False, "error": "Request ID is required."}), 400

    risk_score = payload.get("risk_score", "N/A")
    industry = payload.get("industry_sector", "N/A")
    state = payload.get("state", "N/A")
    age = payload.get("business_age", "N/A")
    report_year = payload.get("report_year", "")

    record = load_single_request_status(request_id)
    if not record:
        return jsonify({"ok": False, "error": "Record not found."}), 404

    # Check if the task is assigned to this employee
    staff_name = session.get("user", "")
    staff_email = session.get("email", "")
    staff_id = session.get("staff_id", "")
    if not employee_task_matches(record, staff_name, staff_email, staff_id):
        return jsonify({"ok": False, "error": "Task not assigned to you."}), 403

    # Generate a simple text-based report
    content = f"""CRMpro Risk Analysis Report
Generated for: {record.get('target', 'Target Company')}
Request ID: {request_id}
Client: {record.get('client', 'N/A')}

--- Risk Assessment Details ---
Risk Score: {risk_score}
Entity: {industry}
State: {state}
Business Age: {age}

--- Analyst Summary ---
This is an automatically generated draft report based on the risk parameters 
submitted by the analyst. Final verification and manual report upload is 
pending for full delivery.
"""
    
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"Draft_Report_{secure_filename(request_id)}.txt"
    file_path = REPORTS_DIR / filename
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    # Update record
    record["risk_score"] = risk_score
    record["industry_sector"] = industry
    record["state"] = state
    record["business_age"] = age
    record["report_year"] = report_year
    record["report"] = filename
    record["report_file"] = filename
    record["report_url"] = url_for("download_report", filename=filename)
    record["status"] = "Report Generated"
    record["updated_at"] = iso_utc_now()
    
    enriched = enrich_request_record(record)
    save_single_request_status(enriched)

    # Log to audit trail
    log_audit_entry(
        "GENERATE_REPORT",
        staff_email,
        {
            "request_id": request_id,
            "risk_score": risk_score,
            "industry_sector": industry,
            "state": state,
            "business_age": age
        },
        employee_name=staff_name
    )

    return jsonify({"ok": True, "record": enriched})


@app.route("/admin-incoming-records")
@admin_required
def admin_incoming_records():
    all_requests = list(load_request_statuses().values())
    unassigned_count = sum(1 for req in all_requests if (req.get("assigned_to") or "Unassigned") == "Unassigned")
    all_requests.sort(key=lambda x: x.get("request_id", ""), reverse=True)
    all_requests.sort(key=lambda x: 0 if (x.get("priority") or "").lower() == "high" else 1)

    return render_template(
        "admin/incoming_records.html",
        staff_options=load_staff_accounts(),
        cases=sorted(all_requests, key=lambda x: x.get("request_id", ""), reverse=True),
        today_date=local_now().strftime("%Y-%m-%d"),
        unassigned_count=unassigned_count
    )


@app.route("/admin-add-incoming-record", methods=["POST"])
@admin_required
def admin_add_incoming_record():
    payload = request.form
    statuses = load_request_statuses()

    # Duplicate check: same client + target that is not yet Delivered
    incoming_client = payload.get("client", "").strip().lower()
    incoming_target = payload.get("target", "").strip().lower()
    for existing in statuses.values():
        existing_client = (existing.get("client") or "").strip().lower()
        existing_target = (existing.get("target") or "").strip().lower()
        existing_status = (existing.get("status") or "").strip()
        if (
            existing_client == incoming_client
            and existing_target == incoming_target
            and existing_status != "Delivered"
        ):
            return jsonify({
                "ok": False,
                "duplicate": True,
                "existing_id": existing.get("request_id", ""),
                "existing_status": existing_status,
                "error": f"A request already exists for this client–target pair (#{existing.get('request_id', '')}, status: {existing_status})."
            }), 409

    # Generate ID if not provided
    case_id = payload.get("caseId", "").strip() or next_request_id(statuses, "REQ")
    submitted_date = payload.get("date", "").strip()
    try:
        created_at = local_date_to_utc_iso(submitted_date) if submitted_date else iso_utc_now()
    except ValueError:
        return jsonify({"ok": False, "error": "Enter a valid record date."}), 400

    record = {
        "request_id": case_id,
        "created_at": created_at,
        "updated_at": iso_utc_now(),
        "client": payload.get("client", "Manual Entry"),
        "target": payload.get("target", "Unknown"),
        "target_company_code": payload.get("targetCode", "").strip(),
        "service": payload.get("service", "General"),
        "quantity": payload.get("quantity", "1"),
        "value": payload.get("value", "0"),
        "agency": payload.get("agency", "Internal"),
        "agency_secondary": payload.get("agencySecondary", ""),
        "agency_cost": payload.get("agencyCost", "0"),
        "assigned_to": payload.get("assignedTo", "Unassigned"),
        "status": "Pending",
        "remark": payload.get("remark", ""),
        "report": "Awaiting upload"
    }

    statuses[case_id] = enrich_request_record(record)
    save_request_statuses(statuses)

    return jsonify({"ok": True, "record": statuses[case_id]})


@app.route("/admin-credit-log")
@admin_required
def admin_credit_log():
    all_requests = list(load_request_statuses().values())
    unassigned_count = sum(1 for req in all_requests if (req.get("assigned_to") or "Unassigned") == "Unassigned")
    
    transactions = load_credit_transactions()[::-1]
    total_revenue = sum(float(item.get("amount_received") or 0) for item in transactions)
    total_credits_added = sum(int(item.get("credits_added") or 0) for item in transactions)
    total_utilized_credit = sum(int(item.get("credits_deducted") or 0) for item in transactions if item.get("transaction_type") == "deduction")
    
    # Aggregate by company
    companies_data = {}
    for item in transactions:
        company = item.get("company", "").strip() or item.get("username", "")
        if not company:
            continue
        if company not in companies_data:
            companies_data[company] = {
                "company": company,
                "total_credits_added": 0,
                "utilized_credit": 0,
                "available_balance": 0,
                "money_earned": 0.0,
                "transactions": []
            }
        
        c_data = companies_data[company]
        c_data["transactions"].append(item)
        if item.get("transaction_type") == "deduction":
            c_data["utilized_credit"] += int(item.get("credits_deducted") or 0)
        else:
            c_data["total_credits_added"] += int(item.get("credits_added") or 0)
            c_data["money_earned"] += float(item.get("amount_received") or 0.0)
            
    # set available balance to the latest transaction for that company
    for c_data in companies_data.values():
        if c_data["transactions"]:
            c_data["available_balance"] = c_data["transactions"][0].get("available_balance", 0)
            
    active_companies = len(companies_data)
    company_list = list(companies_data.values())

    return render_template(
        "admin/credit_log.html",
        transactions=transactions,
        company_list=company_list,
        total_revenue=total_revenue,
        total_credits_added=total_credits_added,
        total_utilized_credit=total_utilized_credit,
        active_companies=active_companies,
        unassigned_count=unassigned_count
    )


@app.route("/admin-add-credits")
@admin_required
def admin_add_credits():
    all_requests = list(load_request_statuses().values())
    unassigned_count = sum(1 for req in all_requests if (req.get("assigned_to") or "Unassigned") == "Unassigned")
    
    prefill_email = request.args.get("prefill_email", "")
    prefill_credits = request.args.get("prefill_credits", "")
    agreement_id = request.args.get("agreement_id", "")
    
    return render_template(
        "admin/add_credits.html",
        users=admin_user_options(),
        recent_transactions=load_credit_transactions()[-8:][::-1],
        unassigned_count=unassigned_count,
        prefill_email=prefill_email,
        prefill_credits=prefill_credits,
        agreement_id=agreement_id
    )


@app.route("/admin-add-employee", methods=["GET", "POST"])
@admin_required
def admin_add_employee():
    all_requests = list(load_request_statuses().values())
    unassigned_count = sum(1 for req in all_requests if (req.get("assigned_to") or "Unassigned") == "Unassigned")
    
    if request.method == "POST":
        payload = request.form if request.form else (request.get_json(silent=True) or {})
        name = payload.get("name", "").strip()
        email = payload.get("email", "").strip()
        password = payload.get("password", "")
        
        if not name or not email or not password:
            return jsonify({"ok": False, "error": "All fields are required."}), 400
            
        import random
        emp_id = f"EMP-{random.randint(1000, 9999)}"
        password_hash = generate_password_hash(password)
        
        try:
            if postgres_enabled():
                with get_postgres_connection() as connection:
                    connection.execute(
                        """
                        insert into public.admins (
                            admin_id, name, email, password_hash, role, is_active
                        )
                        values (%s, %s, %s, %s, 'employee', true)
                        on conflict (email) do nothing
                        """,
                        (emp_id, name, email, password_hash)
                    )
            
            if supabase_enabled():
                try:
                    SUPABASE_CLIENT.table("admins").upsert({
                        "admin_id": emp_id,
                        "name": name,
                        "email": email,
                        "password_hash": password_hash,
                        "role": "employee",
                        "is_active": True
                    }).execute()
                except Exception as e:
                    print("Supabase upsert error:", e)
            
            GLOBAL_CACHE.invalidate("staff_accounts")
            log_audit_entry("ADD_EMPLOYEE", session.get("email", "admin"), f"Created employee {name} ({email}) with ID {emp_id}")
            
            return jsonify({"ok": True, "message": f"Employee {name} ({emp_id}) added successfully."})
            
        except Exception as e:
            return jsonify({"ok": False, "error": f"Error creating employee: {str(e)}"}), 500

    # Employee task summary
    requests_data = list(load_request_statuses().values())
    employee_task_summary = []
    try:
        staff_accounts = load_staff_accounts()
        employees_list = [s for s in staff_accounts if s.get("role") == "employee"]
        for emp in employees_list:
            emp_name = emp.get("name", "")
            emp_email = emp.get("email", "")
            assigned_tasks = [r for r in requests_data if r.get("assigned_to") == emp_name or r.get("assigned_to") == emp_email]
            emp_pending = sum(1 for t in assigned_tasks if request_status_bucket(t.get("status")) not in ("delivered", "completed"))
            emp_completed = sum(1 for t in assigned_tasks if request_status_bucket(t.get("status")) in ("delivered", "completed"))
            employee_task_summary.append({
                "name": emp_name,
                "email": emp_email,
                "total": len(assigned_tasks),
                "pending": emp_pending,
                "completed": emp_completed
            })
    except Exception:
        employee_task_summary = []
    employee_task_summary.sort(key=lambda x: x["pending"], reverse=True)

    return render_template(
        "admin/add_employee.html",
        unassigned_count=unassigned_count,
        employee_task_summary=employee_task_summary
    )


@app.route("/admin-companies")
@admin_required
def admin_companies():
    all_requests = list(load_request_statuses().values())
    unassigned_count = sum(1 for req in all_requests if (req.get("assigned_to") or "Unassigned") == "Unassigned")
    
    users = admin_user_options()
    return render_template("admin/company_search.html", users=users, unassigned_count=unassigned_count)


@app.route("/admin-company/<email>")
@admin_required
def admin_company_detail(email):
    recalculate_user_credits_balance(email)
    user = REGISTERED_USERS.get(email)
    if not user:
        return "Company/User not found", 404
    
    company_name = user.get("company")
    all_requests = load_request_statuses()
    unassigned_count = sum(1 for req in all_requests.values() if (req.get("assigned_to") or "Unassigned") == "Unassigned")
    
    # Filter requests where this user is the client
    company_requests = [
        req for req in all_requests.values()
        if req.get("client") == company_name or req.get("client_email") == email
    ]
    
    # Filter transactions for this user
    all_transactions = load_credit_transactions()
    company_transactions = [
        tx for tx in all_transactions
        if tx.get("user_email") == email
    ]
    
    return render_template(
        "admin/company_detail.html",
        user=user,
        requests=company_requests,
        transactions=company_transactions[::-1],
        unassigned_count=unassigned_count
    )


@app.route("/admin-delete-client", methods=["POST"])
@admin_required
def admin_delete_client():
    payload = request.get_json(silent=True) or {}
    email = payload.get("email")
    if not email or email not in REGISTERED_USERS:
        return jsonify({"ok": False, "error": "Client not found"}), 404

    # Delete from REGISTERED_USERS
    del REGISTERED_USERS[email]
    save_single_user(email)
    if postgres_enabled():
        try:
            with get_postgres_connection() as conn:
                conn.execute("DELETE FROM public.users WHERE email = %s", [email])
        except Exception as e:
            logger.error("Failed to delete client from PG: %s", e)
    
    # Archive requests instead of leaving orphaned
    reqs = load_request_statuses()
    changes_made = False
    for req_id, req in list(reqs.items()):
        if req.get("client") == email:
            req["client"] = email + "_deleted"
            req["status"] = "Archived"
            save_single_request_status(req)
            changes_made = True

    # Also check single files just in case
    log_audit_entry("DELETE_CLIENT", session.get("email", "admin"), f"Deleted client {email} and archived their requests.")
    
    # Optional: invalidate cache
    GLOBAL_CACHE.invalidate("admin_dashboard_stats")
    
    return jsonify({"ok": True})


@app.route("/admin-client-overview")
@app.route("/admin-client-overview/<email>")
@admin_required
def admin_client_overview(email=None):
    """Admin tab: pick a client from the dropdown and view that client's
    full Overview dashboard (rendered in an embedded frame)."""
    users = admin_user_options()
    all_requests = load_request_statuses()
    unassigned_count = sum(
        1 for req in all_requests.values()
        if (req.get("assigned_to") or "Unassigned") == "Unassigned"
    )

    # Default to the first client when none is explicitly selected.
    selected_email = email or (users[0]["email"] if users else "")
    if selected_email and selected_email not in REGISTERED_USERS:
        selected_email = users[0]["email"] if users else ""

    return render_template(
        "admin/client_overview.html",
        users=users,
        selected_email=selected_email,
        unassigned_count=unassigned_count,
    )


@app.route("/admin-client-overview-frame/<email>")
@admin_required
def admin_client_overview_frame(email):
    """Embedded body for the Client Overview iframe — the user's Overview
    dashboard rendered without the user navbar/footer/CTA."""
    recalculate_user_credits_balance(email)
    user = REGISTERED_USERS.get(email)
    if not user:
        return "Company/User not found", 404

    if not user.get("access_code"):
        user["access_code"] = ''.join(__import__('secrets').choice(__import__('string').ascii_uppercase + __import__('string').digits) for _ in range(8))
        save_single_user(email)

    username = user.get("username") or "User"
    company = user.get("company") or "Company"
    initial = (username or company or "U").strip()[:1].upper()

    return render_template(
        "user/dashboard.html",
        embed=True,
        access_code=user["access_code"],
        user_name=username,
        user_company=company,
        user_initial=initial,
        credit_balance=int(user.get("credit_balance") or 0),
        requests_url=url_for("admin_client_requests", email=email),
    )


@app.route("/admin-client-requests/<email>")
@admin_required
def admin_client_requests(email):
    """Admin-only: the selected client's request records in the same shape and
    with the same delivered-only masking as /user-requests, so the embedded
    Overview renders the client's real map/score/industry data."""
    user = REGISTERED_USERS.get(email)
    if not user:
        return jsonify([])

    client_name = user.get("company") or user.get("username")
    all_statuses = load_request_statuses()

    user_records = []
    for record in all_statuses.values():
        if record.get("client") == client_name or record.get("client_email") == email:
            rec = enrich_request_record(record).copy()
            if request_status_bucket(rec.get("status")) != "delivered":
                for field in ["risk_score", "industry_sector", "sector", "state", "business_age", "report_year", "report_url", "report_file", "company_report"]:
                    rec[field] = ""
                rec["report"] = "Awaiting upload"
            user_records.append(rec)

    return jsonify(user_records)


@app.route("/admin-toggle-block-client", methods=["POST"])
@admin_required
def admin_toggle_block_client():
    """Toggle the is_active flag on a user account to block/unblock login."""
    payload = request.get_json(silent=True) or {}
    email = payload.get("email", "").strip().lower()
    if not email or email not in REGISTERED_USERS:
        return jsonify({"ok": False, "error": "Client not found."}), 404

    user = REGISTERED_USERS[email]
    current = user.get("is_active", True)
    new_status = not current
    user["is_active"] = new_status

    save_single_user(email)
    GLOBAL_CACHE.invalidate("registered_users")

    status_text = "unblocked" if new_status else "blocked"
    return jsonify({"ok": True, "message": f"Client {email} has been {status_text}.", "is_active": new_status})


@app.route("/admin-reports")
@admin_required
def admin_reports_redirect():
    return redirect(url_for("admin_credit_log"))


@app.route("/admin-add-credits", methods=["POST"])
@admin_required
def admin_add_credits_submit():
    payload = request.form if request.form else (request.get_json(silent=True) or {})
    user_email = payload.get("user_email", "").strip().lower()
    transaction_id = payload.get("transaction_id", "").strip()
    try:
        validity_months = max(0, int(payload.get("credits_validity_months", 0) or 0))
    except (TypeError, ValueError):
        validity_months = 0
    if validity_months > 0:
        import calendar as _cal
        from datetime import date as _date
        _today = _date.today()
        _total = _today.month + validity_months
        _exp_year = _today.year + (_total - 1) // 12
        _exp_month = (_total - 1) % 12 + 1
        _exp_day = min(_today.day, _cal.monthrange(_exp_year, _exp_month)[1])
        credits_valid_till = _date(_exp_year, _exp_month, _exp_day).isoformat()
    else:
        credits_valid_till = ""
    agreement_id = payload.get("agreement_id", "").strip()

    try:
        credits = int(payload.get("credits", "0"))
    except (TypeError, ValueError):
        credits = 0

    try:
        amount_received = float(payload.get("amount_received", "0"))
    except (TypeError, ValueError):
        amount_received = 0

    if not user_email or user_email not in REGISTERED_USERS:
        return jsonify({"ok": False, "error": "Choose a registered user."}), 400

    if credits <= 0:
        return jsonify({"ok": False, "error": "Enter credits greater than zero."}), 400

    if amount_received <= 0:
        return jsonify({"ok": False, "error": "Enter the amount received."}), 400

    if not transaction_id:
        return jsonify({"ok": False, "error": "Enter the transaction ID."}), 400

    transactions = load_credit_transactions()
    if any(item.get("transaction_id", "").lower() == transaction_id.lower() for item in transactions):
        return jsonify({"ok": False, "error": "This transaction ID is already recorded."}), 400

    recalculate_user_credits_balance(user_email)
    user = REGISTERED_USERS[user_email]
    previous_balance = int(user.get("credit_balance") or 0)
    new_balance = previous_balance + credits
    user["credit_balance"] = new_balance
    save_registered_users()

    transaction = {
        "created_at": iso_utc_now(),
        "admin": session.get("user", "Admin"),
        "user_email": user_email,
        "username": user.get("username", ""),
        "company": user.get("company", ""),
        "credits_added": credits,
        "previous_balance": previous_balance,
        "available_balance": new_balance,
        "amount_received": amount_received,
        "transaction_id": transaction_id,
        "transaction_type": "addition",
        "credits_valid_till": credits_valid_till,
    }
    transaction = enrich_credit_transaction(transaction)
    transactions.append(transaction)
    save_credit_transactions(transactions)

    if agreement_id:
        store = load_agreements()
        owner_email, idx, agr = _find_agreement(store, agreement_id)
        if agr:
            employee = session.get("user") or session.get("email") or "Admin"
            now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %I:%M %p")
            agr["credits"] = int(agr.get("credits", 0) or 0) + credits
            agr["approved_credits"] = agr["credits"]
            agr.setdefault("allocation_history", []).append({
                "date": now,
                "employee": employee,
                "credits_added": credits,
                "remarks": "Allocated via Add Credits",
                "expiry": credits_valid_till,
            })
            agr.setdefault("timeline", []).append({
                "date": now,
                "event": f"{credits:,} credits allocated by {employee}",
                "user": employee,
            })
            if agr.get("status") in ("Pending Verification", "Needs Changes"):
                agr["status"] = "Approved"
            _store_set_agreement(store, owner_email, idx, agr)
            save_agreements(store)
            return jsonify({"ok": True, "transaction": transaction, "redirect": url_for("admin_agreement_detail", agreement_id=agreement_id)})

    return jsonify({"ok": True, "transaction": transaction})



@app.route("/admin-remove-credits")
@admin_required
def admin_remove_credits():
    return render_template(
        "admin/remove_credits.html",
        users=admin_user_options(),
        recent_transactions=load_credit_transactions()[-8:][::-1],
    )

@app.route("/admin-remove-credits-submit", methods=["POST"])
@admin_required
def admin_remove_credits_submit():
    payload = request.form if request.form else (request.get_json(silent=True) or {})
    user_email = payload.get("user_email", "").strip().lower()
    reason = payload.get("reason", "").strip()
    reference_note = payload.get("reference_note", "").strip()
    
    try:
        credits_to_remove = int(payload.get("credits", "0"))
    except (TypeError, ValueError):
        credits_to_remove = 0
        
    if not user_email or user_email not in REGISTERED_USERS:
        return jsonify({"ok": False, "error": "Choose a registered user."}), 400
        
    if credits_to_remove <= 0:
        return jsonify({"ok": False, "error": "Enter credits greater than zero."}), 400
        
    user = REGISTERED_USERS[user_email]
    if user.get("credit_balance", 0) < credits_to_remove:
        return jsonify({"ok": False, "error": "User does not have enough credits to remove."}), 400
        
    user["credit_balance"] -= credits_to_remove
    
    transactions = load_credit_transactions()
    transaction = {
        "created_at": iso_utc_now(),
        "admin": session.get("user", "Admin"),
        "user_email": user_email,
        "username": user.get("username", ""),
        "company": user.get("company", ""),
        "credits_deducted": credits_to_remove,
        "previous_balance": user["credit_balance"] + credits_to_remove,
        "available_balance": user["credit_balance"],
        "reason": reason,
        "reference_note": reference_note,
        "transaction_type": "deduction",
        "description": "Credits deducted by Admin",
        "credits_valid_till": "",
    }
    transaction = enrich_credit_transaction(transaction)
    transactions.append(transaction)
    save_credit_transactions(transactions)
    save_single_user(user_email)
    
    return jsonify({"ok": True, "message": f"Successfully removed {credits_to_remove} credits."})


@app.route("/admin-credit-expiry/<path:email>")
@admin_required
def admin_credit_expiry_get(email):
    """Return the latest credits_valid_till date for a user."""
    email = email.strip().lower()
    transactions = load_credit_transactions()
    user_txns = [
        t for t in transactions
        if t.get("user_email", "").lower() == email and t.get("credits_valid_till")
    ]
    if not user_txns:
        return jsonify({"expiry": None})
    latest = max(user_txns, key=lambda t: t.get("credits_valid_till", ""))
    return jsonify({"expiry": latest.get("credits_valid_till")})


@app.route("/admin-extend-credit-expiry", methods=["POST"])
@admin_required
def admin_extend_credit_expiry():
    """Extend credits_valid_till for all of a user's transactions by N months."""
    payload = request.get_json(silent=True) or request.form
    user_email = (payload.get("user_email") or "").strip().lower()
    try:
        extend_months = max(1, int(payload.get("extend_months") or 0))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid months value."}), 400

    if not user_email or user_email not in REGISTERED_USERS:
        return jsonify({"ok": False, "error": "User not found."}), 400

    import calendar as _cal
    from datetime import date as _date

    transactions = load_credit_transactions()
    new_expiry = None
    updated = 0

    for txn in transactions:
        if txn.get("user_email", "").lower() != user_email:
            continue
        current_str = txn.get("credits_valid_till") or ""
        try:
            base = _date.fromisoformat(current_str[:10]) if current_str else _date.today()
        except ValueError:
            base = _date.today()
        total = base.month + extend_months
        exp_year  = base.year + (total - 1) // 12
        exp_month = (total - 1) % 12 + 1
        exp_day   = min(base.day, _cal.monthrange(exp_year, exp_month)[1])
        extended  = _date(exp_year, exp_month, exp_day).isoformat()
        txn["credits_valid_till"] = extended
        new_expiry = extended
        updated += 1

    if updated == 0:
        return jsonify({"ok": False, "error": "No credit transactions found for this user."}), 400

    save_credit_transactions(transactions)
    logger.info("Admin extended credit expiry for %s by %d months → %s", user_email, extend_months, new_expiry)
    return jsonify({"ok": True, "new_expiry": new_expiry, "updated": updated})


@app.route("/admin-request-status", methods=["POST"])
@admin_required
def admin_request_status():
    payload = request.form if request.form else (request.get_json(silent=True) or {})
    request_id = payload.get("request_id", "").strip()
    status = payload.get("status", "").strip()
    report = payload.get("report", "").strip()

    if not request_id or not status:
        return jsonify({"ok": False, "error": "Request ID and status are required."}), 400

    record = load_single_request_status(request_id)

    if not record:
        record = {
            "request_id": request_id,
            "client": payload.get("client", "").strip(),
            "target": payload.get("target", "").strip(),
            "assigned_to": payload.get("assigned_to", "").strip(),
            "report": "",
            "status": status,
            "request_type": "Bulk" if request_id.upper().startswith("BULK-") else "Single",
        }
    
    # Refined Assignment Logic
    if payload.get("assigned_to"):
        new_assignee = payload.get("assigned_to", "").strip()
        old_assignee = record.get("assigned_to", "Unassigned")
        
        if new_assignee.lower() != "unassigned" and new_assignee != old_assignee:
            record["assigned_at"] = iso_utc_now()
            if status in ["Pending", "Assigned"]:
                status = "In Progress"
        
        record["assigned_to"] = new_assignee

    # Agency fields
    if "agency_name" in payload:
        record["agency_name"] = payload.get("agency_name", "").strip()
    if "agency_activity" in payload:
        record["agency_activity"] = payload.get("agency_activity", "").strip()

    record["status"] = status
    
    uploaded_report = request.files.get("report_file")
    if uploaded_report and uploaded_report.filename:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = secure_filename(uploaded_report.filename)
        filename = f"{secure_filename(request_id)}-{safe_name}"
        uploaded_report.save(REPORTS_DIR / filename)
        record["report"] = safe_name
        record["report_file"] = filename
        record["report_url"] = url_for("download_report", filename=filename)
        record["status"] = "Report Generated" if status != "Delivered" else "Delivered"
    elif "copy_report_from" in payload:
        copy_data = payload.get("copy_report_from")
        if copy_data and isinstance(copy_data, dict):
            record["report"] = copy_data.get("report", "")
            record["report_file"] = copy_data.get("report_file", "")
            record["report_url"] = copy_data.get("report_url", "")
    elif report:
        record["report"] = report

    record["updated_at"] = iso_utc_now()
    enriched = enrich_request_record(record)
    save_single_request_status(enriched)
    return jsonify({"ok": True, "record": enriched})


@app.route("/admin-bulk-company-priority", methods=["POST"])
@admin_required
def admin_bulk_company_priority():
    """Update priority for a single company row within a bulk request."""
    payload = request.get_json(silent=True) or {}
    request_id  = str(payload.get("request_id", "")).strip()
    row_number  = payload.get("row_number")
    priority    = str(payload.get("priority", "")).strip().title()

    if not request_id or row_number is None or priority not in PRIORITY_VALUES:
        return jsonify({"ok": False, "error": "request_id, row_number and a valid priority (High/Medium/Low) are required."}), 400

    try:
        row_number = int(row_number)
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "row_number must be an integer."}), 400

    if postgres_enabled():
        with get_postgres_connection() as conn:
            conn.execute(
                "UPDATE public.bulk_request_companies SET priority = %s WHERE request_id = %s AND row_number = %s",
                (priority, request_id, row_number),
            )
        GLOBAL_CACHE.invalidate("request_statuses")
        return jsonify({"ok": True, "priority": priority})

    if supabase_enabled():
        SUPABASE_CLIENT.table("bulk_request_companies") \
            .update({"priority": priority}) \
            .eq("request_id", request_id) \
            .eq("row_number", row_number) \
            .execute()
        GLOBAL_CACHE.invalidate("request_statuses")
        return jsonify({"ok": True, "priority": priority})

    return jsonify({"ok": False, "error": "No database configured."}), 500


@app.route("/admin-audit-log")
@admin_required
def admin_audit_log():
    """Serve the audit log page for admins"""
    audit_entries = load_audit_log()
    # Sort by timestamp descending (newest first)
    audit_entries = sorted(audit_entries, key=lambda x: x.get("timestamp", ""), reverse=True)
    return render_template("admin/audit_log.html", entries=audit_entries)


@app.route("/admin-audit-log-api")
@admin_required
def admin_audit_log_api():
    """API endpoint to get audit log entries"""
    try:
        audit_entries = load_audit_log()
        # Sort by timestamp descending (newest first)
        audit_entries = sorted(audit_entries, key=lambda x: x.get("timestamp", ""), reverse=True)
        return jsonify({"ok": True, "entries": audit_entries})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/reports-download/<path:filename>")
@login_required
def download_report(filename):
    return send_from_directory(REPORTS_DIR, filename, as_attachment=True)


@app.route("/bulk-upload-download/<path:filename>")
@admin_required
def download_bulk_upload(filename):
    return send_from_directory(BULK_UPLOADS_DIR, filename, as_attachment=True)


@app.route("/download-bulk-template")
@login_required
def download_bulk_template():
    """Serve the pre-built sample Excel template for bulk uploads."""
    static_dir = Path(__file__).parent / "static"
    return send_from_directory(
        static_dir,
        "bulk_template.xlsx",
        as_attachment=True,
        download_name="TrustShield360_Bulk_Upload_Template.xlsx",
    )


@app.route("/request-status/<request_id>")
@login_required
def request_status(request_id):
    statuses = load_request_statuses()
    record = statuses.get(request_id)
    if not record:
        return jsonify(
            enrich_request_record({
                "request_id": request_id,
                "created_at": iso_utc_now(),
                "updated_at": iso_utc_now(),
                "client": session.get("company", ""),
                "target": "Company verification",
                "assigned_to": "Unassigned",
                "report": "Awaiting upload",
                "status": "Pending",
                "request_type": "Bulk" if request_id.upper().startswith("BULK-") else "Single",
            })
        ), 404
        
    rec = enrich_request_record(record).copy()
    if request_status_bucket(rec.get("status")) != "delivered":
        for field in ["risk_score", "industry_sector", "sector", "state", "business_age", "report_year", "report_url", "report_file", "company_report"]:
            rec[field] = ""
        rec["report"] = "Awaiting upload"
        
    return jsonify(rec)


@app.route("/tracking")
@login_required
def tracking_page():
    return render_template("user/tracking.html")


@app.route("/user-requests")
@login_required
def user_requests():
    client_name = session.get("company") or session.get("user")
    all_statuses = load_request_statuses()
    
    # Filter by client name
    user_records = []
    for record in all_statuses.values():
        if record.get("client") == client_name:
            rec = enrich_request_record(record).copy()
            if request_status_bucket(rec.get("status")) != "delivered":
                for field in ["risk_score", "industry_sector", "sector", "state", "business_age", "report_year", "report_url", "report_file", "company_report"]:
                    rec[field] = ""
                rec["report"] = "Awaiting upload"
            user_records.append(rec)
            
    return jsonify(user_records)


@app.route("/reports")
@login_required
def reports_page():
    return render_template("user/reports.html")


@app.route("/account")
@login_required
def account_page():
    email = session.get("email", "")
    recalculate_user_credits_balance(email)
    user = REGISTERED_USERS.get(email, {})
    username = user.get("username") or session.get("user") or "User"
    company = user.get("company") or session.get("company") or "Company"
    credit_balance = int(user.get("credit_balance") or 0)
    initial = (username or company or "U").strip()[:1].upper()
    
    return render_template(
        "user/account.html",
        user_email=email,
        user_name=username,
        user_company=company,
        user_initial=initial,
        credit_balance=credit_balance,
        user_phone=user.get("phone", ""),
        user_gstin=user.get("gstin", ""),
    )


@app.route("/credits-history")
@login_required
def credits_history():
    email = session.get("email", "")
    recalculate_user_credits_balance(email)
    user = REGISTERED_USERS.get(email, {})
    username = user.get("username") or session.get("user") or "User"
    company = user.get("company") or session.get("company") or "Company"
    credit_balance = int(user.get("credit_balance") or 0)
    initial = (username or company or "U").strip()[:1].upper()
    
    transactions = load_credit_transactions()
    user_transactions = [tx for tx in transactions if tx.get("user_email") == email]
    user_transactions = sorted(user_transactions, key=lambda x: x.get("created_at", ""), reverse=True)
    
    total_spent = sum(int(tx.get("credits_deducted") or 0) for tx in user_transactions if tx.get("transaction_type") == "deduction")
    
    logger.debug("Credits history accessed by %s — balance=%d, transactions=%d", email, credit_balance, len(user_transactions))
    
    return render_template(
        "user/credits_history.html",
        user_email=email,
        user_name=username,
        user_company=company,
        user_initial=initial,
        credit_balance=credit_balance,
        transactions=user_transactions,
        spending_by_request=[],
        total_spent=total_spent,
    )


@app.route("/dashboard")
@login_required
def dashboard_page():
    email = session.get("email", "")
    user = REGISTERED_USERS.get(email, {})
    username = user.get("username") or session.get("user") or "User"
    company = user.get("company") or session.get("company") or "Company"
    initial = (username or company or "U").strip()[:1].upper()

    if not user.get("access_code"):
        user["access_code"] = ''.join(__import__('secrets').choice(__import__('string').ascii_uppercase + __import__('string').digits) for _ in range(8))
        save_single_user(email)
    
    return render_template(
        "user/dashboard.html",
        user_name=username,
        user_company=company,
        user_initial=initial,
        access_code=user["access_code"],
    )


@app.route("/buy")
@login_required
def buy_page():
    return render_template("user/buy.html")


@app.route("/privacy-policy")
def privacy_policy():
    return redirect("https://crm-pro.in/privacy-policy")


@app.route("/about")
def about():
    return redirect("https://crm-pro.in/about")


@app.route("/contact")
def contact():
    return redirect("https://crm-pro.in/contact")


@app.route("/disclaimer")
def disclaimer():
    return render_template("pages/disclaimer.html")


@app.route("/faq")
def faq():
    return render_template("pages/faq.html")


# ---------------------------------------------------------------------------
# Agreements & Proposals Module
# ---------------------------------------------------------------------------

def _user_agreement_list(store, email):
    """Return the list of agreements for an email, normalizing the legacy
    single-dict-per-email shape into a list so existing seed data keeps working."""
    value = store.get(email)
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _next_agreement_id(store):
    """Generate the next AGR-YYYY-NNNN id by scanning every stored agreement."""
    max_seq = 0
    year = datetime.now(ZoneInfo("Asia/Kolkata")).year
    for value in store.values():
        items = value if isinstance(value, list) else [value]
        for agr in items:
            if not isinstance(agr, dict):
                continue
            match = re.match(r"AGR-\d{4}-(\d+)", str(agr.get("agreement_id", "")))
            if match:
                max_seq = max(max_seq, int(match.group(1)))
    return f"AGR-{year}-{max_seq + 1:04d}"


@app.route("/agreements")
@login_required
def user_agreements():
    """List all agreements for the logged-in user (newest first)."""
    email = session.get("email", "")
    user = REGISTERED_USERS.get(email, {})
    username = user.get("username") or session.get("user") or "User"
    company = user.get("company") or session.get("company") or "Company"
    credit_balance = int(user.get("credit_balance") or 0)
    initial = (username or "U").strip()[:1].upper()

    try:
        agreements = sorted(
            _user_agreement_list(load_agreements(), email),
            key=lambda a: a.get("created_at") or a.get("submitted_date") or "",
            reverse=True,
        )
        email_key = email.strip().lower()
        docs_lookup = load_agreement_documents()
        doc_meta = docs_lookup.get(email_key, {})
        for a in agreements:
            if not a.get("credit_expiry_date"):
                allocations = a.get("allocation_history") or []
                expiries = [alloc.get("expiry") for alloc in allocations if alloc.get("expiry")]
                if expiries:
                    latest = sorted(expiries)[-1]
                    try:
                        from datetime import datetime
                        dt = datetime.strptime(latest[:10], "%Y-%m-%d")
                        a["credit_expiry_date"] = dt.strftime("%d-%m-%y")
                    except Exception:
                        a["credit_expiry_date"] = latest

            # Needed to mirror the admin's full-document rendering on the user side.
            upload_date_iso = a.get("source_document_uploaded_at") or doc_meta.get("uploaded_at") or ""
            if upload_date_iso:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(upload_date_iso)
                    a["crmpro_upload_date"] = dt.strftime("%d-%m-%Y")
                except Exception:
                    a["crmpro_upload_date"] = upload_date_iso[:10]
            else:
                a["crmpro_upload_date"] = ""

            client_date_raw = a.get("signature_date") or a.get("submitted_date") or ""
            if client_date_raw:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(client_date_raw)
                    a["client_signature_date"] = dt.strftime("%d-%m-%Y")
                except Exception:
                    a["client_signature_date"] = client_date_raw[:10]
            else:
                a["client_signature_date"] = ""
    except Exception as e:
        logger.error(f"Error loading agreements: {e}")
        agreements = []

    agreement_doc = load_agreement_documents().get(email.strip().lower())
    if agreement_doc and agreement_doc.get("uploaded_at"):
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(agreement_doc["uploaded_at"])
            agreement_doc["crmpro_upload_date"] = dt.strftime("%d-%m-%Y")
        except:
            agreement_doc["crmpro_upload_date"] = agreement_doc["uploaded_at"]
    credit_packs = get_packs_for_customer(email)

    # Every agreement document CRMPro has ever uploaded for this customer
    # (Active + Replaced), newest first, so they can always re-download an
    # older version even after it's been superseded by a newer one.
    document_history = [
        rec for rec in load_upload_history()
        if rec.get("customer_email") == email.strip().lower()
    ]
    for rec in document_history:
        if rec.get("uploaded_at"):
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(rec["uploaded_at"])
                rec["uploaded_at_display"] = dt.strftime("%d-%m-%Y %I:%M %p")
            except Exception:
                rec["uploaded_at_display"] = rec["uploaded_at"]

    return render_template(
        "user/agreements.html",
        agreements=agreements,
        agreement_doc=agreement_doc,
        document_history=document_history,
        credit_packs=credit_packs,
        submitted=request.args.get("submitted"),
        submit_error=request.args.get("error"),
        user_email=email,
        user_name=username,
        user_company=company,
        user_initial=initial,
        credit_balance=credit_balance,
        user_phone=user.get("phone", ""),
        user_gstin=user.get("gstin", ""),
        csrf_token=session.get("csrf_token"),
    )


@app.route("/agreement", methods=["GET", "POST"])
@login_required
def user_agreement():
    """Submit a new agreement. The interactive document reader is a modal on
    the My Agreements page, so GET simply redirects there."""
    email = session.get("email", "")
    user = REGISTERED_USERS.get(email, {})
    username = user.get("username") or session.get("user") or "User"
    company = user.get("company") or session.get("company") or "Company"

    if request.method == "GET":
        return redirect(url_for("user_agreements"))

    # ---- POST: persist the submitted agreement into the JSON store ----
    try:
        form = request.form

        def _checked(name):
            return form.get(name) in ("true", "on", "1", "yes")

        try:
            requested_credits = max(0, int(form.get("requested_credits") or 0))
        except (TypeError, ValueError):
            requested_credits = 0

        now_dt = datetime.now(ZoneInfo("Asia/Kolkata"))
        submitted_iso = now_dt.isoformat()
        submitted_human = now_dt.strftime("%Y-%m-%d %I:%M %p")

        registered_address = form.get("registered_address", "").strip()
        city = form.get("city", "").strip()
        state = form.get("state", "").strip()
        pincode = form.get("pincode", "").strip()
        city_state_pin = ", ".join(filter(None, [city, state, pincode]))
        contact_mobile = form.get("contact_mobile", "").strip()
        signatory = form.get("signature_name", "").strip() or username

        store = load_agreements()
        agreement_id = _next_agreement_id(store)

        source_doc_meta = load_agreement_documents().get(email.strip().lower()) or {}

        agr = {
            "agreement_id": agreement_id,
            "agreement_number": agreement_id,
            "user_email": email.strip().lower(),
            "source_document": source_doc_meta.get("filename", ""),
            "source_document_name": source_doc_meta.get("original_name", ""),
            "source_document_uploaded_at": source_doc_meta.get("uploaded_at", ""),
            "company_name": form.get("company_name", company).strip() or company,
            "contact_person": form.get("contact_person", username).strip() or username,
            "designation": form.get("designation", "").strip(),
            "agreement_type": form.get(
                "agreement_type", "Customer & Vendor Screening Services Agreement"
            ),
            "submitted_date": submitted_iso,
            "created_at": submitted_iso,
            "status": "Pending Verification",
            "credits": 0,
            "approved_credits": 0,
            "requested_credits": requested_credits,
            "price_per_credit": max(0, int(form.get("price_per_credit") or 0)),
            "package": form.get("package", "").strip(),
            "package_quantity": form.get("quantity", "").strip(),
            "company_address": registered_address,
            "registered_address": registered_address,
            "city": city,
            "state": state,
            "pincode": pincode,
            "city_state_pin": city_state_pin,
            "gstin": form.get("gstin", "").strip(),
            "pan": form.get("pan", "").strip(),
            "company_phone": contact_mobile,
            "contact_mobile": contact_mobile,
            "company_email": email,
            "contact_email": email,
            "signature_name": signatory,
            "signature_image": form.get("signature_image", "").strip(),
            "signature_designation": form.get("signature_designation", "").strip(),
            "signature_date": form.get("signature_date", "").strip()
            or now_dt.strftime("%Y-%m-%d"),
            "place": form.get("place", "").strip(),
            "purpose": form.get("purpose", "").strip(),
            "terms_accepted": _checked("terms_accepted"),
            "declarations": {
                "read_and_agree": _checked("declare_read"),
                "authority": _checked("declare_authority"),
                "verified_scope": _checked("declare_scope"),
                "accept_website_terms": _checked("declare_website_terms"),
            },
            "checklist": {
                "gstin_verified": False,
                "identity_verified": False,
                "signature_valid": bool(signatory),
            },
            "employee_notes": "",
            "assigned_employee": "Unassigned",
            "timeline": [
                {
                    "date": submitted_human,
                    "event": f"Agreement submitted by {signatory}",
                    "user": "Customer",
                }
            ],
            "allocation_history": [],
        }

        lst = _user_agreement_list(store, email)
        lst.append(agr)
        store[email] = lst
        save_agreements(store)

        # Consume the uploaded document so admin must upload a fresh one for any next agreement
        docs = load_agreement_documents()
        email_key = email.strip().lower()
        if email_key in docs:
            used_filename = docs[email_key].get("filename", "")
            del docs[email_key]
            save_agreement_documents(docs)
            # Mark the corresponding history record as Used
            history = load_upload_history()
            for rec in history:
                if rec.get("customer_email") == email_key and rec.get("status") == "Active" and rec.get("filename") == used_filename:
                    rec["status"] = "Used"
                    rec["status_updated_at"] = datetime.now(ZoneInfo("Asia/Kolkata")).isoformat()
                    rec["agreement_id"] = agreement_id
                    break
            save_upload_history(history)

        return redirect(url_for("user_agreements", submitted=agreement_id))
    except Exception as e:
        logger.error(f"Error submitting agreement: {e}")
        return redirect(url_for("user_agreements", error="1"))


_DOCX_MIME = {
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".doc": "application/msword",
}


def _find_soffice():
    """Locate the LibreOffice headless binary, checking PATH and the usual
    install locations on Windows/macOS/Linux. Override with the
    LIBREOFFICE_PATH env var if it lives somewhere non-standard."""
    override = os.environ.get("LIBREOFFICE_PATH")
    if override and Path(override).exists():
        return override
    for name in ("soffice", "soffice.exe", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found
    for candidate in (
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "/usr/bin/soffice",
        "/usr/lib/libreoffice/program/soffice",
    ):
        if Path(candidate).exists():
            return candidate
    return None


class DocConversionError(Exception):
    pass


def _convert_doc_to_docx(doc_path):
    """Convert a legacy binary .doc to modern .docx via headless LibreOffice
    (needed because .doc has no XML settings part to inject protection
    into). Returns the path to the converted file inside a temp dir the
    caller is responsible for cleaning up alongside its TemporaryDirectory."""
    soffice = _find_soffice()
    if not soffice:
        raise DocConversionError(
            "LibreOffice is not installed on this server. Install it (or set "
            "the LIBREOFFICE_PATH env var to the soffice binary) to enable "
            "handling legacy .doc agreement documents."
        )
    tmp_dir = tempfile.mkdtemp(prefix="docconv_")
    profile_dir = Path(tmp_dir) / "lo_profile"
    cmd = [
        soffice,
        "--headless", "--norestore", "--nolockcheck", "--nodefault", "--nofirststartwizard",
        f"-env:UserInstallation=file:///{profile_dir.as_posix()}",
        "--convert-to", "docx",
        "--outdir", tmp_dir,
        str(doc_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired as e:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise DocConversionError("Document conversion timed out.") from e

    converted = Path(tmp_dir) / (Path(doc_path).stem + ".docx")
    if result.returncode != 0 or not converted.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)
        logger.error(
            "LibreOffice .doc->.docx conversion failed (rc=%s): %s",
            result.returncode, (result.stderr or result.stdout or "").strip(),
        )
        raise DocConversionError("Could not process the document.")
    return converted


_WORDML_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _spin_hash(password, salt, spin_count=100000):
    """The standard OOXML 'legacy password' derivation used for
    w:documentProtection (ECMA-376): SHA-512(salt || utf16le(password)),
    then spin_count rounds of SHA-512(counter_LE32(i) || hash)."""
    h = hashlib.sha512(salt + password.encode("utf-16-le")).digest()
    for i in range(spin_count):
        h = hashlib.sha512(struct.pack("<I", i) + h).digest()
    return h


def _protect_settings_xml(xml_bytes, password):
    """Inject a w:documentProtection element (edit=readOnly, enforced with a
    password the caller/customer never sees) into word/settings.xml, so the
    document opens read-only in Word/LibreOffice and can't be turned back
    to editable without the password."""
    text = xml_bytes.decode("utf-8")

    ns_match = re.search(r'xmlns:(\w+)="%s"' % re.escape(_WORDML_NS), text)
    prefix = ns_match.group(1) if ns_match else "w"

    # Drop any pre-existing protection element (self-closing or with a body).
    text = re.sub(r"<%s:documentProtection\b[^>]*/>" % re.escape(prefix), "", text)
    text = re.sub(
        r"<%s:documentProtection\b[^>]*>.*?</%s:documentProtection>" % (re.escape(prefix), re.escape(prefix)),
        "", text, flags=re.DOTALL,
    )

    open_tag = re.search(r"<%s:settings\b[^>]*>" % re.escape(prefix), text)
    if not open_tag:
        raise DocConversionError("Unrecognized settings.xml structure; can't protect this document.")

    salt = os.urandom(16)
    digest = _spin_hash(password, salt)
    protection_el = (
        '<{p}:documentProtection {p}:edit="readOnly" {p}:enforcement="1" '
        '{p}:cryptProviderType="rsaAES" {p}:cryptAlgorithmClass="hash" '
        '{p}:cryptAlgorithmType="typeAny" {p}:cryptAlgorithmSid="14" '
        '{p}:cryptSpinCount="100000" {p}:hash="{h}" {p}:salt="{s}"/>'
    ).format(
        p=prefix,
        h=base64.b64encode(digest).decode("ascii"),
        s=base64.b64encode(salt).decode("ascii"),
    )

    insert_at = open_tag.end()
    return (text[:insert_at] + protection_el + text[insert_at:]).encode("utf-8")


def make_readonly_docx_cached(source_path, cache_dir):
    """Produce a read-only-protected copy of source_path (.docx or legacy
    .doc), caching it in cache_dir keyed off the source filename.
    Re-generated only when the source file is newer than the cache entry."""
    source_path = Path(source_path)
    cache_dir = Path(cache_dir)
    cached = cache_dir / (source_path.stem + ".docx")

    if cached.exists() and cached.stat().st_mtime >= source_path.stat().st_mtime:
        return cached

    convert_tmp_dir = None
    docx_source = source_path
    if source_path.suffix.lower() == ".doc":
        converted = _convert_doc_to_docx(source_path)
        convert_tmp_dir = converted.parent
        docx_source = converted

    try:
        password = secrets.token_urlsafe(24)  # never stored/shown — there is no "unlock" feature
        with zipfile.ZipFile(docx_source, "r") as zin:
            if "word/settings.xml" not in zin.namelist():
                raise DocConversionError("This document is missing settings.xml and can't be protected.")
            protected_settings = _protect_settings_xml(zin.read("word/settings.xml"), password)

            cache_dir.mkdir(parents=True, exist_ok=True)
            tmp_out = cache_dir / (cached.name + ".tmp")
            with zipfile.ZipFile(tmp_out, "w", zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    if item.filename == "word/settings.xml":
                        data = protected_settings
                    zout.writestr(item, data)
            tmp_out.replace(cached)
    finally:
        if convert_tmp_dir:
            shutil.rmtree(convert_tmp_dir, ignore_errors=True)

    return cached


@app.route("/agreement-document")
@login_required
def user_agreement_document():
    """Serve the agreement Word document inline so mammoth.js can fetch and render it."""
    email = session.get("email", "").strip().lower()
    meta = load_agreement_documents().get(email)
    if not meta or not meta.get("filename"):
        return "No agreement document available.", 404
    filename = meta["filename"]
    if not (AGREEMENT_DOCS_DIR / filename).exists():
        return "Agreement document not found.", 404
    ext = Path(filename).suffix.lower()
    mime = _DOCX_MIME.get(ext, "application/octet-stream")
    return send_from_directory(AGREEMENT_DOCS_DIR, filename, mimetype=mime)


@app.route("/agreement-document/download")
@login_required
def user_agreement_document_download():
    """Force-download the agreement Word document (used by the toolbar download button)."""
    email = session.get("email", "").strip().lower()
    meta = load_agreement_documents().get(email)
    if not meta or not meta.get("filename"):
        return "No agreement document available.", 404
    filename = meta["filename"]
    if not (AGREEMENT_DOCS_DIR / filename).exists():
        return "Agreement document not found.", 404
    ext = Path(filename).suffix.lower()
    mime = _DOCX_MIME.get(ext, "application/octet-stream")
    return send_from_directory(AGREEMENT_DOCS_DIR, filename, mimetype=mime,
                               as_attachment=True, download_name=meta.get("original_name", filename))


@app.route("/agreement-document/download-readonly")
@login_required
def user_agreement_document_download_readonly():
    """Download the agreement document as a native Word (.docx) file with
    Word's built-in 'read-only, enforced' document protection turned on.

    This is the original document — same pagination the admin uploaded,
    so nothing is ever re-flowed/re-paginated (the source of the previous
    html2pdf word-splitting bug is gone entirely) — just re-zipped with a
    documentProtection flag in word/settings.xml and a random password that
    is never shared, so the recipient can open/read/print it in Word but
    cannot edit its contents without knowing that password."""
    email = session.get("email", "").strip().lower()
    meta = load_agreement_documents().get(email)
    if not meta or not meta.get("filename"):
        return "No agreement document available.", 404
    filename = meta["filename"]
    doc_path = AGREEMENT_DOCS_DIR / filename
    if not doc_path.exists():
        return "Agreement document not found.", 404

    try:
        protected_path = make_readonly_docx_cached(doc_path, AGREEMENT_PROTECTED_DOCX_CACHE_DIR)
    except DocConversionError as e:
        logger.error(f"Agreement read-only protection failed for {email}: {e}")
        return str(e), 503

    original_stem = Path(meta.get("original_name", filename)).stem
    return send_from_directory(
        protected_path.parent, protected_path.name, mimetype=_DOCX_MIME[".docx"],
        as_attachment=True, download_name=f"{original_stem} (Read-Only).docx",
    )


@app.route("/agreement-document/download-history/<upload_id>")
@login_required
def user_agreement_document_download_history(upload_id):
    """Download a specific past agreement document from this user's upload
    history (Active or Replaced) — same read-only protection as the current
    document, so an older version can still be reviewed after being replaced."""
    email = session.get("email", "").strip().lower()
    record = next(
        (rec for rec in load_upload_history()
         if rec.get("upload_id") == upload_id and rec.get("customer_email") == email),
        None,
    )
    if not record or not record.get("filename"):
        return "Agreement document not found.", 404
    doc_path = AGREEMENT_DOCS_DIR / record["filename"]
    if not doc_path.exists():
        return "Agreement document not found.", 404

    try:
        protected_path = make_readonly_docx_cached(doc_path, AGREEMENT_PROTECTED_DOCX_CACHE_DIR)
    except DocConversionError as e:
        logger.error(f"Agreement read-only protection failed for {email} (history {upload_id}): {e}")
        return str(e), 503

    original_stem = Path(record.get("original_name", record["filename"])).stem
    return send_from_directory(
        protected_path.parent, protected_path.name, mimetype=_DOCX_MIME[".docx"],
        as_attachment=True, download_name=f"{original_stem} (Read-Only).docx",
    )


@app.route("/agreement-document/source/<agreement_id>")
@login_required
def user_agreement_document_source(agreement_id):
    """Serve the archived source Word document for one of the logged-in user's
    own submitted agreements, so the browser can render + download the full
    agreement (same content the admin sees) via mammoth.js."""
    email = session.get("email", "").strip().lower()
    store = load_agreements()
    owner_email, _idx, agr = _find_agreement(store, agreement_id)
    if not agr or (owner_email or "").strip().lower() != email:
        return "Agreement not found", 404
    filename = agr.get("source_document", "")
    if not filename:
        return "No document attached to this agreement", 404
    doc_path = AGREEMENT_DOCS_DIR / filename
    if not doc_path.exists():
        return "Document file not found on server", 404
    ext = Path(filename).suffix.lower()
    mime = _DOCX_MIME.get(ext, "application/octet-stream")
    return send_from_directory(AGREEMENT_DOCS_DIR, filename, mimetype=mime)


@app.route("/proposals")
@login_required
def user_proposals():
    """List all proposals for the logged-in user"""
    email = session.get("email", "")
    user = REGISTERED_USERS.get(email, {})
    username = user.get("username") or session.get("user") or "User"
    company = user.get("company") or session.get("company") or "Company"
    credit_balance = int(user.get("credit_balance") or 0)
    initial = (username or company or "U").strip()[:1].upper()
    
    try:
        from agreements_proposals import load_proposals
        all_proposals = load_proposals()
        proposals = [p for p in all_proposals.values() if p.get("customer_email") == email]
    except Exception as e:
        logger.error(f"Error loading proposals: {e}")
        proposals = []
    
    return render_template(
        "user/proposals.html",
        proposals=proposals,
        user_email=email,
        user_name=username,
        user_company=company,
        user_initial=initial,
        credit_balance=credit_balance,
        user_phone=user.get("phone", ""),
        user_gstin=user.get("gstin", ""),
        csrf_token=session.get("csrf_token"),
    )


@app.route("/my-proposal")
@login_required
def user_my_proposal():
    """Keep for backward compatibility - redirects to /proposals"""
    return redirect(url_for("user_proposals"))


# ---------------------------------------------------------------------------
# Admin: Agreements management (JSON store, per-email list with history)
# ---------------------------------------------------------------------------
def _find_agreement(store, agreement_id):
    """Locate an agreement by id across the per-email store.
    Returns (email, index, agreement_dict) or (None, None, None)."""
    for owner_email, value in store.items():
        items = value if isinstance(value, list) else [value]
        for idx, agr in enumerate(items):
            if isinstance(agr, dict) and str(agr.get("agreement_id")) == str(agreement_id):
                return owner_email, idx, agr
    return None, None, None


def _store_set_agreement(store, owner_email, index, agr):
    """Write an updated agreement back into the per-email store (list-normalized)."""
    value = store.get(owner_email)
    if isinstance(value, list):
        value[index] = agr
    else:
        store[owner_email] = [agr]
    return store


def _agreement_view(owner_email, agr):
    """Return a render-friendly copy with the aliases the admin templates expect."""
    view = dict(agr)
    view["id"] = agr.get("agreement_id")
    view["agreement_number"] = agr.get("agreement_number") or agr.get("agreement_id")
    view["user_email"] = agr.get("user_email") or owner_email
    view["reviewed_by"] = agr.get("assigned_employee") or "Unassigned"
    view["credits"] = int(agr.get("credits") or 0)
    view["approved_credits"] = int(agr.get("approved_credits") or agr.get("credits") or 0)
    view["credits_requested"] = int(agr.get("requested_credits") or agr.get("credits_requested") or 0)
    view["created_at"] = agr.get("created_at") or agr.get("submitted_date") or ""
    
    if not view.get("credit_expiry_date"):
        allocations = agr.get("allocation_history") or []
        expiries = [alloc.get("expiry") for alloc in allocations if alloc.get("expiry")]
        if expiries:
            latest = sorted(expiries)[-1]
            try:
                from datetime import datetime
                dt = datetime.strptime(latest[:10], "%Y-%m-%d")
                view["credit_expiry_date"] = dt.strftime("%B %Y")
            except Exception:
                view["credit_expiry_date"] = latest
    docs = load_agreement_documents()
    doc_meta = docs.get(owner_email.strip().lower(), {})
    upload_date_iso = agr.get("source_document_uploaded_at") or doc_meta.get("uploaded_at") or ""
    if upload_date_iso:
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(upload_date_iso)
            view["crmpro_upload_date"] = dt.strftime("%d-%m-%Y")
        except Exception:
            view["crmpro_upload_date"] = upload_date_iso[:10]
    else:
        view["crmpro_upload_date"] = ""

    client_date_raw = agr.get("signature_date") or agr.get("submitted_date") or ""
    if client_date_raw:
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(client_date_raw)
            view["client_signature_date"] = dt.strftime("%d-%m-%Y")
        except Exception:
            view["client_signature_date"] = client_date_raw[:10]
    else:
        view["client_signature_date"] = ""

    return view


def _grant_user_credits(owner_email, credits, expiry, employee, agreement_id):
    """Add a real, usable credit grant to the customer's balance + ledger so
    allocated agreement credits actually become spendable report credits."""
    if not owner_email or owner_email not in REGISTERED_USERS or credits <= 0:
        return
    try:
        recalculate_user_credits_balance(owner_email)
        user = REGISTERED_USERS[owner_email]
        previous = int(user.get("credit_balance") or 0)
        user["credit_balance"] = previous + credits
        save_registered_users()

        transactions = load_credit_transactions()
        transaction = {
            "created_at": iso_utc_now(),
            "admin": employee,
            "user_email": owner_email,
            "username": user.get("username", ""),
            "company": user.get("company", ""),
            "credits_added": credits,
            "previous_balance": previous,
            "available_balance": previous + credits,
            "amount_received": 0,
            "transaction_id": f"AGR-{agreement_id}-{token_hex(3)}",
            "transaction_type": "addition",
            "credits_valid_till": expiry or "",
            "remarks": f"Allocated against agreement {agreement_id}",
        }
        try:
            transaction = enrich_credit_transaction(transaction)
        except Exception:
            pass
        transactions.append(transaction)
        save_credit_transactions(transactions)
    except Exception as e:
        logger.error(f"Failed to grant credits for {owner_email}: {e}")


@app.route("/admin-agreements")
@admin_required
def admin_agreements():
    """Admin list of every submitted agreement across all customers."""
    store = load_agreements()
    agreements = []
    for owner_email, value in store.items():
        items = value if isinstance(value, list) else [value]
        for agr in items:
            if isinstance(agr, dict):
                agreements.append(_agreement_view(owner_email, agr))
    agreements.sort(key=lambda a: a.get("created_at") or "", reverse=True)

    # Collect all pending credit-extension requests across every agreement
    pending_extension_requests = []
    for owner_email, value in store.items():
        items = value if isinstance(value, list) else [value]
        for agr in items:
            if not isinstance(agr, dict):
                continue
            for req in (agr.get("extension_requests") or []):
                if req.get("status") == "Pending":
                    pending_extension_requests.append({
                        "agreement_id":    agr.get("agreement_id") or agr.get("agreement_number", ""),
                        "user_email":      owner_email,
                        "company_name":    agr.get("company_name", ""),
                        "months_requested": req.get("months_requested", 0),
                        "requested_at":    req.get("requested_at", ""),
                        "current_expiry":  agr.get("credit_expiry_date", ""),
                    })
    pending_extension_requests.sort(key=lambda r: r.get("requested_at") or "", reverse=True)

    today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    pending_statuses = {"Pending Verification", "Pending Review", "Under Review", "Needs Changes"}
    allocated_today = 0
    for a in agreements:
        for h in (a.get("allocation_history") or []):
            if str(h.get("date", "")).startswith(today):
                allocated_today += int(h.get("credits_added") or 0)
    kpis = {
        "total": len(agreements),
        "pending": sum(1 for a in agreements if a.get("status") in pending_statuses),
        "approved": sum(1 for a in agreements if a.get("status") == "Approved"),
        "rejected": sum(1 for a in agreements if a.get("status") == "Rejected"),
        "active_accounts": len({a.get("user_email") for a in agreements if a.get("status") == "Approved"}),
        "allocated_today": allocated_today,
    }
    # Build a sorted list of all real users from Supabase for the modal dropdowns
    all_users = sorted(
        [
            {"email": email, "company": u.get("company") or "", "username": u.get("username") or ""}
            for email, u in REGISTERED_USERS.items()
        ],
        key=lambda u: (u["company"] or u["username"] or u["email"]).lower(),
    )

    return render_template(
        "admin/agreements_dashboard.html",
        agreements=agreements,
        kpis=kpis,
        all_users=all_users,
        pending_extension_requests=pending_extension_requests,
        uploaded_docs=load_agreement_documents(),
        upload_history=load_upload_history(),
        upload_status=request.args.get("uploaded"),
        upload_error=request.args.get("upload_error"),
        default_packs=load_credit_packs(),
        customer_credit_packs=load_customer_credit_packs(),
        packs_saved=request.args.get("packs_saved"),
        packs_error=request.args.get("packs_error"),
    )


@app.route("/admin-accept-credit-extension", methods=["POST"])
@admin_required
def admin_accept_credit_extension():
    """Accept a user's pending credit-extension request and perform the actual extension."""
    payload = request.get_json(silent=True) or {}
    agreement_id  = (payload.get("agreement_id") or "").strip()
    user_email    = (payload.get("user_email") or "").strip().lower()
    months        = int(payload.get("months_requested") or 0)

    if not agreement_id or not user_email or months < 1:
        return jsonify({"ok": False, "error": "Invalid request."}), 400

    import calendar as _cal
    from datetime import date as _date

    try:
        # 1. Extend the actual credit transactions
        transactions = load_credit_transactions()
        new_expiry = None
        updated = 0
        for txn in transactions:
            if txn.get("user_email", "").lower() != user_email:
                continue
            current_str = txn.get("credits_valid_till") or ""
            try:
                base = _date.fromisoformat(current_str[:10]) if current_str else _date.today()
            except ValueError:
                base = _date.today()
            total     = base.month + months
            exp_year  = base.year + (total - 1) // 12
            exp_month = (total - 1) % 12 + 1
            exp_day   = min(base.day, _cal.monthrange(exp_year, exp_month)[1])
            extended  = _date(exp_year, exp_month, exp_day).isoformat()
            txn["credits_valid_till"] = extended
            new_expiry = extended
            updated += 1
        if updated == 0:
            return jsonify({"ok": False, "error": "No credit transactions found for this user."}), 400
        save_credit_transactions(transactions)

        # 2. Mark the matching extension request as Accepted in the agreement store
        store = load_agreements()
        items = store.get(user_email)
        if items:
            if not isinstance(items, list):
                items = [items]
            for agr in items:
                if agr.get("agreement_id") == agreement_id or agr.get("agreement_number") == agreement_id:
                    for req in (agr.get("extension_requests") or []):
                        if req.get("status") == "Pending" and req.get("months_requested") == months:
                            req["status"] = "Accepted"
                            req["resolved_at"] = utc_now().isoformat()
                            req["new_expiry"] = new_expiry
                            break
            store[user_email] = items
            save_agreements(store)

        logger.info("Admin accepted %d-month credit extension for %s → %s", months, user_email, new_expiry)
        return jsonify({"ok": True, "new_expiry": new_expiry})
    except Exception as e:
        logger.error("Error accepting credit extension: %s", e)
        return jsonify({"ok": False, "error": "Server error. Please try again."}), 500


@app.route("/admin-reject-credit-extension", methods=["POST"])
@admin_required
def admin_reject_credit_extension():
    """Reject a user's pending credit-extension request."""
    payload = request.get_json(silent=True) or {}
    agreement_id  = (payload.get("agreement_id") or "").strip()
    user_email    = (payload.get("user_email") or "").strip().lower()
    months        = int(payload.get("months_requested") or 0)

    if not agreement_id or not user_email:
        return jsonify({"ok": False, "error": "Invalid request."}), 400

    try:
        store = load_agreements()
        items = store.get(user_email)
        if not items:
            return jsonify({"ok": False, "error": "Agreement not found."}), 404
        if not isinstance(items, list):
            items = [items]
        for agr in items:
            if agr.get("agreement_id") == agreement_id or agr.get("agreement_number") == agreement_id:
                for req in (agr.get("extension_requests") or []):
                    if req.get("status") == "Pending" and req.get("months_requested") == months:
                        req["status"] = "Rejected"
                        req["resolved_at"] = utc_now().isoformat()
                        break
        store[user_email] = items
        save_agreements(store)
        logger.info("Admin rejected credit extension for %s (agreement %s)", user_email, agreement_id)
        return jsonify({"ok": True})
    except Exception as e:
        logger.error("Error rejecting credit extension: %s", e)
        return jsonify({"ok": False, "error": "Server error. Please try again."}), 500


@app.route("/admin-agreement-upload", methods=["POST"])
@admin_required
def admin_agreement_upload():
    """Upload (or replace) the per-user agreement PDF a customer will review & sign."""
    email = request.form.get("email", "").strip().lower()
    upload_file = request.files.get("agreement_doc")

    if not email:
        return redirect(url_for("admin_agreements", upload_error="Enter the customer email."))
    if not upload_file or not upload_file.filename:
        return redirect(url_for("admin_agreements", upload_error="Choose a PDF file to upload."))
    if Path(upload_file.filename).suffix.lower() not in ALLOWED_AGREEMENT_DOC_EXTENSIONS:
        return redirect(url_for("admin_agreements", upload_error="Upload only .docx or .doc Word files."))

    try:
        AGREEMENT_DOCS_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = secure_filename(upload_file.filename)
        timestamp_prefix = int(datetime.now(timezone.utc).timestamp())
        filename = f"AGRDOC-{timestamp_prefix}-{token_hex(3)}-{safe_name}"
        upload_file.save(AGREEMENT_DOCS_DIR / filename)

        now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
        admin_name = session.get("admin_user") or session.get("user") or "Admin"
        customer_info = REGISTERED_USERS.get(email, {})
        company_name = customer_info.get("company") or customer_info.get("username") or email

        docs = load_agreement_documents()
        docs[email] = {
            "filename": filename,
            "original_name": safe_name,
            "uploaded_at": now_ist.isoformat(),
            "uploaded_by": admin_name,
        }
        save_agreement_documents(docs)

        # Append to upload history; mark any previous Active entry for this email as Replaced
        history = load_upload_history()
        for rec in history:
            if rec.get("customer_email") == email and rec.get("status") == "Active":
                rec["status"] = "Replaced"
                rec["status_updated_at"] = now_ist.isoformat()
        history.insert(0, {
            "upload_id": f"UPLOAD-{int(datetime.now(timezone.utc).timestamp())}-{token_hex(3)}",
            "customer_email": email,
            "company_name": company_name,
            "filename": filename,
            "original_name": safe_name,
            "uploaded_at": now_ist.isoformat(),
            "uploaded_by": admin_name,
            "status": "Active",
            "status_updated_at": now_ist.isoformat(),
        })
        save_upload_history(history)
    except Exception as e:
        logger.error(f"Failed to upload agreement document for {email}: {e}")
        return redirect(url_for("admin_agreements", upload_error="Upload failed. Please try again."))

    return redirect(url_for("admin_agreements", uploaded=email))


@app.route("/admin-credit-packs", methods=["POST"])
@admin_required
def admin_credit_packs_save():
    """Save per-customer credit pack pricing from the admin modal."""
    try:
        from agreements_proposals import DEFAULT_CREDIT_PACKS
        email = request.form.get("customer_email", "").strip().lower()
        if not email:
            return redirect(url_for("admin_agreements", packs_error="Select a customer."))

        packs = []
        for default in DEFAULT_CREDIT_PACKS:
            key = default["key"]
            name = request.form.get(f"pack_name_{key}", default["name"]).strip() or default["name"]
            custom_flag = default["custom"]
            try:
                credits = max(1, int(request.form.get(f"pack_credits_{key}", default["credits"])))
            except (TypeError, ValueError):
                credits = default["credits"]
            if custom_flag:
                rate = 0
            else:
                try:
                    rate = max(0, int(request.form.get(f"pack_rate_{key}", default["rate"])))
                except (TypeError, ValueError):
                    rate = default["rate"]
            try:
                price_per_report = max(0, int(request.form.get(f"pack_ppr_{key}") or 0))
            except (TypeError, ValueError):
                price_per_report = 0
            packs.append({"key": key, "name": name, "credits": credits, "rate": rate, "custom": custom_flag, "price_per_report": price_per_report})

        all_customer_packs = load_customer_credit_packs()
        all_customer_packs[email] = packs
        save_customer_credit_packs(all_customer_packs)
        return redirect(url_for("admin_agreements", packs_saved=email))
    except Exception as e:
        logger.error(f"Failed to save customer credit packs: {e}")
        return redirect(url_for("admin_agreements", packs_error="1"))


@app.route("/admin-agreement-document/<path:email>")
@admin_required
def admin_agreement_document(email):
    """Download the agreement Word document uploaded for a given customer."""
    meta = load_agreement_documents().get(email.strip().lower())
    if not meta or not meta.get("filename"):
        return "No agreement document available.", 404
    filename = meta["filename"]
    if not (AGREEMENT_DOCS_DIR / filename).exists():
        return "Agreement document not found.", 404
    ext = Path(filename).suffix.lower()
    mime = _DOCX_MIME.get(ext, "application/octet-stream")
    return send_from_directory(AGREEMENT_DOCS_DIR, filename, mimetype=mime, as_attachment=True,
                               download_name=meta.get("original_name", filename))


@app.route("/admin-agreement/<agreement_id>")
@admin_required
def admin_agreement_detail(agreement_id):
    store = load_agreements()
    owner_email, _idx, agr = _find_agreement(store, agreement_id)
    if not agr:
        return redirect(url_for("admin_agreements"))
    view = _agreement_view(owner_email, agr)
    return render_template(
        "admin/agreement_details.html",
        agreement=view,
        agr=view,
        email=owner_email,
        action_error=request.args.get("action_error"),
    )


@app.route("/admin-agreement-source-doc/<agreement_id>")
@admin_required
def admin_agreement_source_doc(agreement_id):
    """Serve the original Word document that was attached to a submitted agreement,
    so the admin can preview it inline via mammoth.js."""
    store = load_agreements()
    _owner_email, _idx, agr = _find_agreement(store, agreement_id)
    if not agr:
        return "Agreement not found", 404
    filename = agr.get("source_document", "")
    if not filename:
        return "No document attached to this agreement", 404
    doc_path = AGREEMENT_DOCS_DIR / filename
    if not doc_path.exists():
        return "Document file not found on server", 404
    ext = Path(filename).suffix.lower()
    mime = _DOCX_MIME.get(ext, "application/octet-stream")
    return send_from_directory(AGREEMENT_DOCS_DIR, filename, mimetype=mime)


@app.route("/admin-agreement-action/<agreement_id>", methods=["POST"])
@admin_required
def admin_agreement_action(agreement_id):
    store = load_agreements()
    owner_email, idx, agr = _find_agreement(store, agreement_id)
    if not agr:
        return redirect(url_for("admin_agreements"))

    action = request.form.get("action")
    notes = request.form.get("notes", "").strip()
    employee = session.get("user") or session.get("email") or "Admin"
    now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %I:%M %p")

    checklist = {
        "gstin_verified": request.form.get("gstin_verified") == "on",
        "identity_verified": request.form.get("identity_verified") == "on",
        "signature_valid": request.form.get("signature_valid") == "on",
    }
    agr["checklist"] = checklist
    if notes:
        agr["employee_notes"] = notes

    if action == "approve" and not all(checklist.values()):
        # Guard against a forged/direct POST bypassing the disabled button —
        # approval requires every checklist item to be verified first.
        _store_set_agreement(store, owner_email, idx, agr)
        save_agreements(store)
        return redirect(url_for(
            "admin_agreement_detail",
            agreement_id=agreement_id,
            action_error="Complete all three verification checklist items before approving.",
        ))

    status_map = {
        "approve": "Approved",
        "reject": "Rejected",
        "request_changes": "Needs Changes",
    }
    new_status = status_map.get(action)
    if new_status:
        agr["status"] = new_status
        event_map = {
            "approve": f"Approved by {employee}",
            "reject": f"Rejected by {employee}",
            "request_changes": f"Modification requested by {employee}",
        }
        agr.setdefault("timeline", []).append({
            "date": now, "event": event_map[action], "user": employee
        })
        agr["assigned_employee"] = employee

    _store_set_agreement(store, owner_email, idx, agr)
    save_agreements(store)
    return redirect(url_for("admin_agreement_detail", agreement_id=agreement_id))


@app.route("/admin-credit-allocation/<agreement_id>", methods=["GET"])
@admin_required
def admin_credit_allocation(agreement_id):
    store = load_agreements()
    owner_email, idx, agr = _find_agreement(store, agreement_id)
    if not agr:
        return redirect(url_for("admin_agreements"))

    if agr.get("status") != "Approved":
        # Defense-in-depth: block direct navigation to the allocation page too,
        # not just the disabled button — credits can't be allocated until the
        # agreement has cleared the verification checklist and been approved.
        return redirect(url_for(
            "admin_agreement_detail",
            agreement_id=agreement_id,
            action_error="Complete the verification checklist and approve this agreement before allocating credits.",
        ))

    prefill_email = owner_email
    prefill_credits = agr.get("credits_requested", 0)
    return redirect(url_for("admin_add_credits", prefill_email=prefill_email, prefill_credits=prefill_credits, agreement_id=agreement_id))


@app.route("/admin-agreement-download/<agreement_id>")
@admin_required
def admin_agreement_download(agreement_id):
    store = load_agreements()
    _owner_email, _idx, agr = _find_agreement(store, agreement_id)
    if not agr:
        return "Agreement not found", 404
    # Render a plain text summary for now
    content = f"""CRMPro - Agreement Summary
==========================
Agreement ID  : {agr.get('agreement_id')}
Company       : {agr.get('company_name')}
Contact       : {agr.get('contact_person')}
Type          : {agr.get('agreement_type')}
Status        : {agr.get('status')}
Submitted     : {agr.get('submitted_date', '')[:10]}
Credits       : {agr.get('credits', 0):,}
Employee      : {agr.get('assigned_employee')}
Address       : {agr.get('company_address')}
Phone         : {agr.get('company_phone')}

Employee Notes:
{agr.get('employee_notes', 'N/A')}
"""
    from flask import Response
    return Response(
        content,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment;filename={agr.get('agreement_id','agreement')}.txt"}
    )


@app.route("/admin-proposals")
@admin_required
def admin_proposals():
    proposals = load_proposals()
    draft = sum(1 for p in proposals.values() if p.get("status") == "Draft")
    sent = sum(1 for p in proposals.values() if p.get("status") == "Sent")
    accepted = sum(1 for p in proposals.values() if p.get("status") == "Accepted")
    expired = sum(1 for p in proposals.values() if p.get("status") == "Expired")
    kpis = {"draft": draft, "sent": sent, "accepted": accepted, "expired": expired}
    return render_template("admin/proposals_dashboard.html", proposals=proposals, kpis=kpis)


@app.route("/admin-proposal/<proposal_id>")
@admin_required
def admin_proposal_preview(proposal_id):
    proposals = load_proposals()
    proposal = proposals.get(proposal_id)
    if not proposal:
        return redirect(url_for("admin_proposals"))
    return render_template("admin/proposal_preview.html", prop=proposal)


@app.route("/admin-proposal-status/<proposal_id>", methods=["POST"])
@admin_required
def admin_proposal_status(proposal_id):
    proposals = load_proposals()
    if proposal_id in proposals:
        new_status = request.form.get("status", "").strip()
        if new_status in ("Draft", "Sent", "Accepted", "Expired"):
            proposals[proposal_id]["status"] = new_status
            save_proposals(proposals)
    return redirect(url_for("admin_proposal_preview", proposal_id=proposal_id))


@app.route("/admin-proposal-action/<proposal_id>", methods=["POST"])
@admin_required
def admin_proposal_action(proposal_id):
    """Handle Send / Duplicate actions from the proposals table and preview."""
    proposals = load_proposals()
    action_status = request.form.get("action_status", "").strip()

    if action_status == "Duplicate":
        original = proposals.get(proposal_id)
        if original:
            import uuid as _uuid
            new_id = "PROP-" + _uuid.uuid4().hex[:6].upper()
            clone = dict(original)
            clone["proposal_id"] = new_id
            clone["status"] = "Draft"
            clone["created_at"] = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S")
            proposals[new_id] = clone
            save_proposals(proposals)
        return redirect(url_for("admin_proposals"))

    if action_status in ("Sent", "Accepted", "Expired", "Draft"):
        if proposal_id in proposals:
            proposals[proposal_id]["status"] = action_status
            save_proposals(proposals)

    # Redirect back to preview if we came from there, otherwise list
    referer = request.referrer or ""
    if f"/admin-proposal/{proposal_id}" in referer:
        return redirect(url_for("admin_proposal_preview", proposal_id=proposal_id))
    return redirect(url_for("admin_proposals"))


@app.route("/admin-proposal-save", methods=["POST"])
@admin_required
def admin_proposal_save():
    """Create or update a proposal from the modal form."""
    proposals = load_proposals()

    proposal_id = request.form.get("proposal_id", "").strip()
    customer_name = request.form.get("customer_name", "").strip()
    customer_email = request.form.get("customer_email", "").strip()
    package_name = request.form.get("package_name", "Silver Starter").strip()
    validity = request.form.get("validity", "30 Days").strip()
    reports_count = int(request.form.get("reports_count", 0) or 0)
    amount = float(request.form.get("amount", 0) or 0)
    terms = request.form.get("terms", "").strip()

    subtotal = amount
    gst = round(subtotal * 0.18, 2)
    total = round(subtotal + gst, 2)

    if proposal_id and proposal_id in proposals:
        # Update existing
        prop = proposals[proposal_id]
        prop.update({
            "customer_name": customer_name,
            "customer_email": customer_email,
            "package_name": package_name,
            "validity": validity,
            "reports_count": reports_count,
            "amount": amount,
            "terms": terms,
            "subtotal": subtotal,
            "gst": gst,
            "total": total,
        })
    else:
        # Create new
        import uuid as _uuid
        new_id = "PROP-" + _uuid.uuid4().hex[:6].upper()
        proposals[new_id] = {
            "proposal_id": new_id,
            "customer_name": customer_name,
            "customer_email": customer_email,
            "package_name": package_name,
            "validity": validity,
            "reports_count": reports_count,
            "amount": amount,
            "terms": terms,
            "subtotal": subtotal,
            "gst": gst,
            "total": total,
            "status": "Draft",
            "created_at": datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S"),
        }

    save_proposals(proposals)
    return redirect(url_for("admin_proposals"))


@app.route("/admin-proposal-download/<proposal_id>")
@admin_required
def admin_proposal_download(proposal_id):
    """Return a plain-text version of the proposal as a downloadable file."""
    proposals = load_proposals()
    prop = proposals.get(proposal_id)
    if not prop:
        return "Proposal not found", 404
    content = f"""CRMPro Solutions Ltd. — Commercial Proposal
=============================================
Proposal Number : {prop.get('proposal_id')}
Date            : {prop.get('created_at', '')[:10]}
Validity        : {prop.get('validity')}
Status          : {prop.get('status')}

ISSUED TO
---------
Customer        : {prop.get('customer_name')}
Email           : {prop.get('customer_email')}

PACKAGE DETAILS
---------------
Package         : {prop.get('package_name')}
Reports         : {prop.get('reports_count')}
Amount          : ₹{prop.get('amount', 0):,.2f}

PRICING SUMMARY
---------------
Subtotal        : ₹{prop.get('subtotal', 0):,.2f}
GST (18%)       : ₹{prop.get('gst', 0):,.2f}
Grand Total     : ₹{prop.get('total', 0):,.2f}

TERMS & CONDITIONS
------------------
{prop.get('terms', 'Standard terms apply.')}
- Allocated credits expire per validity period.
- Invoice raised upon acceptance.

For CRMPro Solutions Ltd.
Authorised Signatory
"""
    from flask import Response
    filename = f"Proposal_{proposal_id}.txt"
    return Response(
        content,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ---------------------------------------------------------------------------
# Health-check endpoint (for monitoring / reverse-proxy probes)
# ---------------------------------------------------------------------------
@app.route("/health")
def health_check():
    return jsonify({"status": "ok", "service": "crmpro"}), 200


if __name__ == "__main__":
    # For LOCAL development only. In production use: python wsgi.py
    app.run(
        host=os.getenv("WSGI_HOST", "0.0.0.0"),
        port=int(os.getenv("WSGI_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() in ("1", "true"),
    )
