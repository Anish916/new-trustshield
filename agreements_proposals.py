import json
import logging
from pathlib import Path
from datetime import datetime, timezone

logger = logging.getLogger("crmpro")

DATA_DIR = Path(__file__).parent / "data"
AGREEMENTS_FILE = DATA_DIR / "agreements.json"
PROPOSALS_FILE = DATA_DIR / "proposals.json"
AGREEMENT_DOCS_FILE = DATA_DIR / "agreement_documents.json"
AGREEMENT_UPLOAD_HISTORY_FILE = DATA_DIR / "agreement_upload_history.json"

def load_upload_history():
    """Return list of all agreement document upload records, newest first."""
    if not AGREEMENT_UPLOAD_HISTORY_FILE.exists():
        return []
    try:
        with open(AGREEMENT_UPLOAD_HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("Failed to load upload history: %s", e)
        return []

def save_upload_history(history):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(AGREEMENT_UPLOAD_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error("Failed to save upload history: %s", e)
CREDIT_PACKS_FILE = DATA_DIR / "credit_packs.json"
CUSTOMER_CREDIT_PACKS_FILE = DATA_DIR / "customer_credit_packs.json"

DEFAULT_CREDIT_PACKS = [
    {"key": "standard",   "name": "Standard Pack",   "credits": 1,   "rate": 0,   "custom": False, "admin_price": True},
    {"key": "starter",    "name": "Starter Pack",    "credits": 10,  "rate": 400, "custom": False},
    {"key": "growth",     "name": "Growth Pack",     "credits": 30,  "rate": 380, "custom": False},
    {"key": "enterprise", "name": "Enterprise Pack",  "credits": 50,  "rate": 350, "custom": False},
    {"key": "custom",     "name": "Custom Pack",      "credits": 50,  "rate": 0,   "custom": True},
]

def load_credit_packs():
    """Load the global default credit packs (used as fallback)."""
    if not CREDIT_PACKS_FILE.exists():
        save_credit_packs(DEFAULT_CREDIT_PACKS)
        return DEFAULT_CREDIT_PACKS
    try:
        with open(CREDIT_PACKS_FILE, "r", encoding="utf-8") as f:
            packs = json.load(f)
        changed = False
        keys = [p.get("key") for p in packs]
        # Migrate: insert Standard Pack at position 0 if missing
        if "standard" not in keys:
            packs.insert(0, {"key": "standard", "name": "Standard Pack", "credits": 1, "rate": 0, "custom": False, "admin_price": True})
            changed = True
        # Migrate: correct Growth Pack credits to 30 if wrong
        for p in packs:
            if p.get("key") == "growth" and p.get("credits") != 30:
                p["credits"] = 30
                changed = True
        if changed:
            save_credit_packs(packs)
        return packs
    except Exception as e:
        logger.error("Failed to load credit packs: %s", e)
        return DEFAULT_CREDIT_PACKS

def save_credit_packs(packs):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(CREDIT_PACKS_FILE, "w", encoding="utf-8") as f:
            json.dump(packs, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error("Failed to save credit packs: %s", e)

def load_customer_credit_packs():
    """Per-customer pack pricing, keyed by lowercased email."""
    if not CUSTOMER_CREDIT_PACKS_FILE.exists():
        return {}
    try:
        with open(CUSTOMER_CREDIT_PACKS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("Failed to load customer credit packs: %s", e)
        return {}

def save_customer_credit_packs(data):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(CUSTOMER_CREDIT_PACKS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error("Failed to save customer credit packs: %s", e)

def get_packs_for_customer(email):
    """Return packs for a specific customer; falls back to global defaults."""
    email_key = (email or "").strip().lower()
    per_customer = load_customer_credit_packs()
    if email_key in per_customer:
        return per_customer[email_key]
    return load_credit_packs()

def seed_default_agreements():
    return {
        "connect@crm-pro.in": {
            "agreement_id": "AGR-2026-0001",
            "company_name": "Acme Corporation",
            "contact_person": "John Smith",
            "agreement_type": "SaaS Service Agreement",
            "submitted_date": "2026-06-25T10:30:00+05:30",
            "status": "Pending Verification",
            "credits": 0,
            "assigned_employee": "Priya Shah",
            "company_address": "123 Industrial Way, Sector 4, Gurgaon, Haryana, 122001",
            "company_phone": "+91 98765 43210",
            "company_email": "connect@crm-pro.in",
            "signature_name": "John Smith",
            "signature_date": "2026-06-25",
            "terms_accepted": True,
            "employee_notes": "Checking registration documents.",
            "checklist": {
                "gstin_verified": True,
                "identity_verified": False,
                "signature_valid": True
            },
            "timeline": [
                {"date": "2026-06-25 10:30 AM", "event": "Agreement submitted by John Smith", "user": "Customer"}
            ],
            "allocation_history": []
        },
        "accounts@crm-pro.in": {
            "agreement_id": "AGR-2026-0002",
            "company_name": "Stark Industries",
            "contact_person": "Pepper Potts",
            "agreement_type": "Enterprise License Agreement",
            "submitted_date": "2026-06-24T14:15:00+05:30",
            "status": "Approved",
            "credits": 5000,
            "assigned_employee": "Admin",
            "company_address": "Stark Tower, Penthouse Suite, Mumbai, Maharashtra, 400001",
            "company_phone": "+91 99999 88888",
            "company_email": "accounts@crm-pro.in",
            "signature_name": "Pepper Potts",
            "signature_date": "2026-06-24",
            "terms_accepted": True,
            "employee_notes": "All checks passed. Highly reputable client.",
            "checklist": {
                "gstin_verified": True,
                "identity_verified": True,
                "signature_valid": True
            },
            "timeline": [
                {"date": "2026-06-24 02:15 PM", "event": "Agreement submitted by Pepper Potts", "user": "Customer"},
                {"date": "2026-06-24 03:00 PM", "event": "Verified & Approved by Admin", "user": "Admin"}
            ],
            "allocation_history": [
                {
                    "date": "2026-06-24 03:05 PM",
                    "employee": "Admin",
                    "credits_added": 5000,
                    "remarks": "Initial credit allocation upon approval."
                }
            ]
        },
        "verify@crm-pro.in": {
            "agreement_id": "AGR-2026-0003",
            "company_name": "Wayne Enterprises",
            "contact_person": "Lucius Fox",
            "agreement_type": "SaaS Service Agreement",
            "submitted_date": "2026-06-23T09:00:00+05:30",
            "status": "Rejected",
            "credits": 0,
            "assigned_employee": "Priya Shah",
            "company_address": "Wayne Tower, Central Plaza, Bengaluru, Karnataka, 560001",
            "company_phone": "+91 91234 56789",
            "company_email": "verify@crm-pro.in",
            "signature_name": "Lucius Fox",
            "signature_date": "2026-06-23",
            "terms_accepted": True,
            "employee_notes": "Signature doesn't match official registration documents. Suspicious company profile.",
            "checklist": {
                "gstin_verified": False,
                "identity_verified": False,
                "signature_valid": False
            },
            "timeline": [
                {"date": "2026-06-23 09:00 AM", "event": "Agreement submitted by Lucius Fox", "user": "Customer"},
                {"date": "2026-06-23 11:30 AM", "event": "Rejected by Priya Shah due to verification failure", "user": "Priya Shah"}
            ],
            "allocation_history": []
        },
        "globex@crmpro.local": {
            "agreement_id": "AGR-2026-0004",
            "company_name": "Globex Corporation",
            "contact_person": "Hank Scorpio",
            "agreement_type": "Custom Credit Agreement",
            "submitted_date": "2026-06-22T16:45:00+05:30",
            "status": "Needs Changes",
            "credits": 0,
            "assigned_employee": "Priya Shah",
            "company_address": "Scorpio Plaza, Cypress Creek, Pune, Maharashtra, 411001",
            "company_phone": "+91 92222 33333",
            "company_email": "globex@crmpro.local",
            "signature_name": "Hank Scorpio",
            "signature_date": "2026-06-22",
            "terms_accepted": True,
            "employee_notes": "Please upload or provide updated GSTIN certificate. The current GSTIN is showing inactive on portal.",
            "checklist": {
                "gstin_verified": False,
                "identity_verified": True,
                "signature_valid": True
            },
            "timeline": [
                {"date": "2026-06-22 04:45 PM", "event": "Agreement submitted by Hank Scorpio", "user": "Customer"},
                {"date": "2026-06-23 10:15 AM", "event": "Requested modification by Priya Shah", "user": "Priya Shah"}
            ],
            "allocation_history": []
        },
        "wesker@umbrella.local": {
            "agreement_id": "AGR-2026-0005",
            "company_name": "Umbrella Corp",
            "contact_person": "Albert Wesker",
            "agreement_type": "Enterprise License Agreement",
            "submitted_date": "2026-06-21T11:00:00+05:30",
            "status": "Approved",
            "credits": 12000,
            "assigned_employee": "Admin",
            "company_address": "Raccoon City Tech Center, Noida, Uttar Pradesh, 201301",
            "company_phone": "+91 93333 44444",
            "company_email": "wesker@umbrella.local",
            "signature_name": "Albert Wesker",
            "signature_date": "2026-06-21",
            "terms_accepted": True,
            "employee_notes": "Pre-verified contract. Standard allocation.",
            "checklist": {
                "gstin_verified": True,
                "identity_verified": True,
                "signature_valid": True
            },
            "timeline": [
                {"date": "2026-06-21 11:00 AM", "event": "Agreement submitted", "user": "Customer"},
                {"date": "2026-06-21 12:00 PM", "event": "Approved by Admin", "user": "Admin"}
            ],
            "allocation_history": [
                {
                    "date": "2026-06-21 12:05 PM",
                    "employee": "Admin",
                    "credits_added": 12000,
                    "remarks": "Approved and allocated 12000 credits."
                }
            ]
        },
        "peter@initech.local": {
            "agreement_id": "AGR-2026-0006",
            "company_name": "Initech LLC",
            "contact_person": "Peter Gibbons",
            "agreement_type": "SaaS Service Agreement",
            "submitted_date": "2026-06-26T08:30:00+05:30",
            "status": "Pending Verification",
            "credits": 0,
            "assigned_employee": "Unassigned",
            "company_address": "4120 Freemont Ave, Austin, TX (India Branch: Chennai, Tamil Nadu, 600001)",
            "company_phone": "+91 94444 55555",
            "company_email": "peter@initech.local",
            "signature_name": "Peter Gibbons",
            "signature_date": "2026-06-26",
            "terms_accepted": True,
            "employee_notes": "Waiting for assignee.",
            "checklist": {
                "gstin_verified": False,
                "identity_verified": False,
                "signature_valid": False
            },
            "timeline": [
                {"date": "2026-06-26 08:30 AM", "event": "Agreement submitted", "user": "Customer"}
            ],
            "allocation_history": []
        }
    }

def seed_default_proposals():
    return {
        "PROP-2026-0001": {
            "proposal_id": "PROP-2026-0001",
            "customer_name": "Acme Corporation",
            "customer_email": "connect@crm-pro.in",
            "package_name": "Gold Professional",
            "reports_count": 250,
            "amount": 75000.0,
            "validity": "30 Days",
            "status": "Sent",
            "created_at": "2026-06-25T11:00:00+05:30",
            "subtotal": 75000.0,
            "gst": 13500.0,
            "total": 88500.0,
            "terms": "Payment due within 15 days of acceptance. Reports valid for 12 months."
        },
        "PROP-2026-0002": {
            "proposal_id": "PROP-2026-0002",
            "customer_name": "Stark Industries",
            "customer_email": "accounts@crm-pro.in",
            "package_name": "Platinum Enterprise",
            "reports_count": 1000,
            "amount": 250000.0,
            "validity": "60 Days",
            "status": "Accepted",
            "created_at": "2026-06-24T10:00:00+05:30",
            "subtotal": 250000.0,
            "gst": 45000.0,
            "total": 295000.0,
            "terms": "Enterprise support SLA included. Billing quarterly."
        },
        "PROP-2026-0003": {
            "proposal_id": "PROP-2026-0003",
            "customer_name": "Wayne Enterprises",
            "customer_email": "verify@crm-pro.in",
            "package_name": "Silver Starter",
            "reports_count": 50,
            "amount": 20000.0,
            "validity": "30 Days",
            "status": "Expired",
            "created_at": "2026-05-10T10:00:00+05:30",
            "subtotal": 20000.0,
            "gst": 3600.0,
            "total": 23600.0,
            "terms": "Starter tier terms apply."
        },
        "PROP-2026-0004": {
            "proposal_id": "PROP-2026-0004",
            "customer_name": "Globex Corporation",
            "customer_email": "globex@crmpro.local",
            "package_name": "Gold Professional",
            "reports_count": 250,
            "amount": 75000.0,
            "validity": "30 Days",
            "status": "Draft",
            "created_at": "2026-06-26T12:00:00+05:30",
            "subtotal": 75000.0,
            "gst": 13500.0,
            "total": 88500.0,
            "terms": "Custom terms for Globex Corporation."
        }
    }

def load_agreements():
    if not AGREEMENTS_FILE.exists():
        default_agreements = seed_default_agreements()
        save_agreements(default_agreements)
        return default_agreements
    try:
        with open(AGREEMENTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("Failed to load agreements: %s", e)
        return {}

def save_agreements(agreements):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(AGREEMENTS_FILE, "w", encoding="utf-8") as f:
            json.dump(agreements, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error("Failed to save agreements: %s", e)

def load_proposals():
    if not PROPOSALS_FILE.exists():
        default_proposals = seed_default_proposals()
        save_proposals(default_proposals)
        return default_proposals
    try:
        with open(PROPOSALS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("Failed to load proposals: %s", e)
        return {}

def save_proposals(proposals):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(PROPOSALS_FILE, "w", encoding="utf-8") as f:
            json.dump(proposals, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error("Failed to save proposals: %s", e)

def load_agreement_documents():
    """Per-user uploaded agreement documents, keyed by lowercased email.
    Each value: {filename, original_name, uploaded_at, uploaded_by}."""
    if not AGREEMENT_DOCS_FILE.exists():
        return {}
    try:
        with open(AGREEMENT_DOCS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("Failed to load agreement documents: %s", e)
        return {}

def save_agreement_documents(docs):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(AGREEMENT_DOCS_FILE, "w", encoding="utf-8") as f:
            json.dump(docs, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error("Failed to save agreement documents: %s", e)

def user_agreement_status(email):
    """Returns status and agreement dict for the user."""
    agreements = load_agreements()
    agreement = agreements.get(email)
    if agreement:
        return agreement.get("status"), agreement
    return "Not Submitted", None
