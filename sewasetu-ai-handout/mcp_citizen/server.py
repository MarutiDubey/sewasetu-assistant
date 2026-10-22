# -*- coding: utf-8 -*-
"""
Sewa Setu — Citizen MCP Server (FastMCP 4.x)

Exposes pension-scheme tools so any AI assistant can help a citizen:
  - get_scheme_info      (public)
  - check_eligibility    (public)
  - start_application    (auth)
  - upload_document      (auth)
  - submit_application   (auth)
  - get_application_status (auth)
  - withdraw_application (auth)

Authentication: OAuth 2.1 Bearer token with scope=citizen, injected via
FastMCP middleware and accessed through fastmcp.server.dependencies.get_http_request().

PLAN.md Rules enforced:
  Rule 1: Portal is system of record
  Rule 2: validate_application() + create_application() called, not reimplemented
  Rule 3: Officer tools are ABSENT from this server
  Rule 5: write_audit called with actor mcp:citizen:<mobile>
  Rule 7: Plain-language errors, no tech jargon
"""

import os
import sys
import base64
import logging
import configparser
from datetime import datetime
from zoneinfo import ZoneInfo

from fastmcp import FastMCP, Context
from fastmcp.server.dependencies import get_http_request

_APP_DIR = os.path.join(os.path.dirname(__file__), "..", "app")
if _APP_DIR not in sys.path:
    sys.path.insert(0, os.path.abspath(_APP_DIR))

_BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _BASE_DIR not in sys.path:
    sys.path.insert(0, _BASE_DIR)

# ---------------------------------------------------------------------------
# FastMCP server (instantiated first to avoid circular imports with app.py)
# ---------------------------------------------------------------------------

mcp = FastMCP(
    name="Sewa Setu Citizen Assistant",
    instructions=(
        "You are helping a citizen apply for the Old Age Pension scheme in Purvanchal. "
        "The scheme gives Rs.250/month to residents aged 60 and above. "
        "Always be patient and use simple language — applicants are often elderly. "
        "Start by checking eligibility, then guide through the application step by step. "
        "You will need: full name, date of birth (DD/MM/YYYY), village, block name, "
        "gender, marital status, bank account number, IFSC code, and an age-proof document."
    ),
)

import app as portal
from mcp_shared.auth import (
    verify_citizen_token, extract_bearer_token, AuthError
)

logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")

MCP_URL = os.environ.get("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/") + "/mcp/citizen"


# ---------------------------------------------------------------------------
# Auth helper — reads Bearer from HTTP headers via FastMCP 4 dependency
# ---------------------------------------------------------------------------

def _require_citizen_auth() -> dict:
    """
    Get and verify citizen OAuth token from the current HTTP request.
    Returns claims dict (includes 'mobile' key).
    Raises AuthError on failure.
    """
    try:
        request = get_http_request()
        auth_header = request.headers.get("authorization", "") or request.headers.get("Authorization", "")
    except Exception:
        raise AuthError("Cannot read Authorization header")

    token = extract_bearer_token(auth_header)
    return verify_citizen_token(token, MCP_URL)


# ===========================================================================
# TOOL 1: get_scheme_info  (no auth required)
# ===========================================================================

@mcp.tool()
def get_scheme_info() -> dict:
    """
    Get information about the Old Age Pension scheme.

    Returns benefit amount, eligibility criteria, valid blocks, scheme deadline,
    and step-by-step instructions for applying via this assistant.
    No login required — call this first to explain the scheme to the citizen.
    """
    config = configparser.ConfigParser()
    config.read(os.path.join(_APP_DIR, "config", "app.ini"))

    try:
        deadline_str = config.get("pension", "scheme_deadline")
        min_age = config.getint("pension", "min_age")
    except Exception:
        deadline_str = "2026-10-31 23:59"
        min_age = 60

    base_url = os.environ.get("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")

    return {
        "scheme_name": "Old Age Pension Scheme — Purvanchal",
        "benefit_amount": "Rs. 250 per month",
        "min_age_years": min_age,
        "who_can_apply": (
            f"Any resident of Purvanchal aged {min_age} years or above "
            "who does not already have an active application."
        ),
        "eligible_blocks": portal.BLOCKS,
        "scheme_deadline": deadline_str,
        "required_documents": [
            "Age proof: Aadhaar card, voter ID, birth certificate, school certificate, or passport",
        ],
        "required_information": [
            "Full name", "Date of birth (DD/MM/YYYY)", "Village name", "Block name",
            "Gender", "Marital status", "Bank account number (9-18 digits)", "IFSC code (11 characters)",
        ],
        "how_to_apply_via_assistant": (
            "Step 1: Use check_eligibility to confirm you qualify. "
            "Step 2: Log in when prompted (mobile number + OTP). "
            "Step 3: Upload your age proof using upload_document. "
            "Step 4: Call submit_application with all your details. "
            "Step 5: Note your application number and use get_application_status to track it."
        ),
        "status_portal_url": base_url + "/status",
        "note": "Applications made here appear immediately on the official portal.",
    }


# ===========================================================================
# TOOL 2: check_eligibility  (no auth required)
# ===========================================================================

@mcp.tool()
def check_eligibility(dob: str, mobile: str = "") -> dict:
    """
    Check whether a person is eligible for the Old Age Pension scheme.

    Checks age (must be 60+), whether the scheme window is still open,
    and optionally whether the mobile number already has an active application.

    Args:
        dob: Date of birth in DD/MM/YYYY format (e.g. "15/03/1954")
        mobile: Optional 10-digit mobile number to check for existing applications

    No login required.
    """
    config = configparser.ConfigParser()
    config.read(os.path.join(_APP_DIR, "config", "app.ini"))

    try:
        min_age = config.getint("pension", "min_age")
        deadline_str = config.get("pension", "scheme_deadline")
        deadline = datetime.strptime(deadline_str, "%Y-%m-%d %H:%M")
    except Exception:
        min_age = 60
        deadline = datetime(2026, 10, 31, 23, 59)

    reasons = []
    eligible = True

    dob_date = portal.parse_dob(dob)
    if dob_date is None:
        return {
            "eligible": False,
            "age_calculated": None,
            "reasons": ["Please provide date of birth in DD/MM/YYYY format. Example: 15/03/1954"],
            "has_active_application": False,
            "existing_application_no": None,
            "message": "Invalid date of birth format.",
        }

    age = portal.age_on(dob_date, portal.now_ist().date())
    if age < min_age:
        eligible = False
        reasons.append(
            f"Applicant is {age} years old. The minimum age required is {min_age} years."
        )

    if portal.now_ist() > deadline:
        eligible = False
        reasons.append(
            f"The application window closed on {deadline_str}. New applications are not accepted."
        )

    has_active = False
    existing_no = None
    if mobile and mobile.isdigit() and len(mobile) == 10:
        try:
            conn = portal.get_db()
            cur = conn.cursor()
            row = portal.active_application(cur, mobile)
            cur.close()
            conn.close()
            if row:
                has_active = True
                existing_no = row[1]
                eligible = False
                reasons.append(
                    f"This mobile number already has an active application "
                    f"({row[1]}, status: {row[2]}). "
                    "A pending application can be withdrawn if you need to re-apply."
                )
        except Exception as e:
            logger.error("check_eligibility DB error: %s", e)

    return {
        "eligible": eligible,
        "age_calculated": age,
        "reasons": reasons,
        "has_active_application": has_active,
        "existing_application_no": existing_no,
        "message": (
            "This person is eligible to apply for the pension."
            if eligible else
            "This person cannot apply right now. See reasons above."
        ),
    }


# ===========================================================================
# TOOL 3: start_application  (auth required)
# ===========================================================================

@mcp.tool()
def start_application() -> dict:
    """
    Begin a new pension application for the authenticated citizen.

    Checks if the citizen can apply (no existing active application, scheme still open).
    Returns the list of required information to collect before calling submit_application.

    The citizen must be logged in (OAuth citizen scope).
    """
    try:
        claims = _require_citizen_auth()
    except AuthError as e:
        return {"can_apply": False, "reason": f"Authentication required: {e.message}"}

    mobile = claims["mobile"]

    try:
        conn = portal.get_db()
        cur = conn.cursor()
        existing = portal.active_application(cur, mobile)
        cur.close()
        conn.close()
    except Exception as e:
        logger.error("start_application DB error: %s", e)
        return {"can_apply": False, "reason": "Database error. Please try again."}

    if existing:
        return {
            "can_apply": False,
            "reason": (
                f"You already have an active application "
                f"(No: {existing[1]}, Status: {existing[2]}). "
                "You can only have one active application at a time. "
                "Withdraw the existing one first if you need to re-apply."
            ),
            "existing_application_no": existing[1],
            "existing_status": existing[2],
        }

    if portal.deadline_remaining() is None:
        return {
            "can_apply": False,
            "reason": "The application window for this scheme has closed.",
        }

    return {
        "can_apply": True,
        "reason": None,
        "mobile_on_file": mobile,
        "next_step": "Upload your age-proof document using upload_document, then call submit_application.",
        "required_fields": {
            "applicant_name": "Full name as on your documents",
            "dob": "Date of birth in DD/MM/YYYY format",
            "gender": "Male / Female / Other",
            "marital_status": "Single / Married / Widowed / Divorced",
            "husband_name": "Husband name (only for married/widowed women, optional)",
            "village": "Name of your village",
            "block": f"Your block — must be one of: {', '.join(portal.BLOCKS)}",
            "bank_account": "Bank account number (9 to 18 digits, no spaces)",
            "ifsc": "Bank IFSC code (11 characters, e.g. SBIN0003077)",
        },
    }


# ===========================================================================
# TOOL 4: upload_document  (auth required)
# ===========================================================================

@mcp.tool()
def upload_document(
    filename: str,
    content_base64: str,
    file_type: str,
) -> dict:
    """
    Upload an age-proof document for the pension application.

    Accepted documents: Aadhaar card, voter ID, birth certificate, school certificate.
    The document proves the applicant's age.

    Args:
        filename: Name of the file (e.g. "aadhaar.pdf")
        content_base64: The file's content encoded in base64
        file_type: Format of the file — "pdf", "jpg", "jpeg", or "png"

    Returns an upload_id to use in submit_application.
    Maximum file size: 5 MB.
    """
    try:
        claims = _require_citizen_auth()
    except AuthError as e:
        return {"success": False, "upload_id": None, "error": f"Authentication required: {e.message}"}

    mobile = claims["mobile"]

    file_type = file_type.lower().strip().lstrip(".")
    if file_type not in {"pdf", "jpg", "jpeg", "png"}:
        return {
            "success": False, "upload_id": None,
            "error": f"File type '{file_type}' is not supported. Please upload a PDF, JPG, or PNG file.",
        }

    try:
        content = base64.b64decode(content_base64)
    except Exception:
        return {
            "success": False, "upload_id": None,
            "error": "Could not read the file. Please make sure it is sent as base64-encoded content.",
        }

    if len(content) > 5 * 1024 * 1024:
        return {
            "success": False, "upload_id": None,
            "error": f"File size ({len(content)//1024} KB) exceeds the 5 MB limit. Please use a smaller file.",
        }

    config = configparser.ConfigParser()
    config.read(os.path.join(_APP_DIR, "config", "app.ini"))
    upload_dir = config.get("app", "upload_dir", fallback="/var/sewasetu/uploads")

    try:
        os.makedirs(upload_dir, exist_ok=True)
        safe_name = f"mcp_{mobile}_{filename.replace('/','_').replace('..','_')}"
        path = os.path.join(upload_dir, safe_name)
        with open(path, "wb") as f:
            f.write(content)
    except Exception as e:
        logger.error("upload_document save error mobile=%s: %s", mobile, e)
        return {"success": False, "upload_id": None, "error": "Could not save the document. Please try again."}

    return {
        "success": True,
        "upload_id": path,
        "filename": safe_name,
        "size_kb": round(len(content) / 1024, 1),
        "message": "Document uploaded successfully. Use this upload_id when calling submit_application.",
    }


# ===========================================================================
# TOOL 5: submit_application  (auth required)
# ===========================================================================

@mcp.tool()
def submit_application(
    applicant_name: str,
    dob: str,
    gender: str,
    marital_status: str,
    village: str,
    block: str,
    bank_account: str,
    ifsc: str,
    document_upload_id: str,
    husband_name: str = "",
) -> dict:
    """
    Submit a complete pension application for the authenticated citizen.

    Runs the SAME validation as the official web portal — no rules are bypassed.
    Upload your age-proof document first using upload_document.

    Args:
        applicant_name: Full name as on documents
        dob: Date of birth in DD/MM/YYYY format (e.g. "15/03/1954")
        gender: "Male", "Female", or "Other"
        marital_status: "Single", "Married", "Widowed", or "Divorced"
        village: Name of village
        block: One of: Sonari, Rajapara, Dhemaji Pathar, Borgaon, Namti, Khelua
        bank_account: Bank account number (9-18 digits)
        ifsc: Bank IFSC code (11 characters, e.g. SBIN0003077)
        document_upload_id: The upload_id returned by upload_document
        husband_name: Husband name (optional, for married/widowed women)

    Returns the application number on success, or validation errors on failure.
    """
    try:
        claims = _require_citizen_auth()
    except AuthError as e:
        return {"success": False, "application_no": None, "errors": [], "message": f"Authentication required: {e.message}"}

    mobile = claims["mobile"]

    data = {
        "applicant_name": applicant_name,
        "dob": dob,
        "gender": gender,
        "marital_status": marital_status,
        "husband_name": husband_name,
        "village": village,
        "block": block,
        "bank_account": bank_account,
        "ifsc": ifsc,
    }

    # RULE 2: Use the portal's single validation path
    errors, cleaned = portal.validate_application(data, document_upload_id)

    if errors:
        return {
            "success": False,
            "application_no": None,
            "errors": errors,
            "message": "Application not submitted. Please correct: " + "; ".join(errors) + ".",
        }

    try:
        conn = portal.get_db()
        cur = conn.cursor()

        existing = portal.active_application(cur, mobile)
        if existing:
            cur.close()
            conn.close()
            return {
                "success": False,
                "application_no": None,
                "errors": [],
                "message": (
                    f"You already have an active application ({existing[1]}, {existing[2]}). "
                    "Withdraw it first before applying again."
                ),
            }

        # RULE 2: Use portal's create_application
        new_id, app_no = portal.create_application(cur, mobile, cleaned)

        # RULE 5: Audit with MCP actor
        portal.write_audit(cur, new_id, "SUBMIT", f"mcp:citizen:{mobile}",
                           "Submitted via citizen AI assistant")
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error("submit_application DB error mobile=%s: %s", mobile, e)
        return {"success": False, "application_no": None, "errors": [], "message": "Database error. Please try again."}

    portal.send_sms(
        mobile,
        f"Sewa Setu: application {app_no} received. "
        "Track at the status portal with your mobile no. and password (DOB as DDMMYYYY)."
    )

    return {
        "success": True,
        "application_no": app_no,
        "errors": [],
        "message": (
            f"Application submitted successfully! Application number: {app_no}. "
            "You will receive an SMS confirmation. "
            "If nobody decides within 15 days, the law automatically approves it."
        ),
    }


# ===========================================================================
# TOOL 6: get_application_status  (auth required)
# ===========================================================================

@mcp.tool()
def get_application_status() -> dict:
    """
    Get the current status of the authenticated citizen's most recent application.

    Returns the application number, status, submission date, and a plain-language
    explanation of what the status means.
    """
    try:
        claims = _require_citizen_auth()
    except AuthError as e:
        return {"found": False, "message": f"Authentication required: {e.message}"}

    mobile = claims["mobile"]

    STATUS_EXPLANATIONS = {
        "PENDING": (
            "Your application is waiting for the block officer to review it. "
            "If nobody decides within 15 days of submission, "
            "the law automatically approves it (deemed approval)."
        ),
        "APPROVED": "Your application has been approved. The pension will be sent to your bank account.",
        "REJECTED": "Your application was rejected. Please visit the status portal for the reason.",
        "DEEMED_APPROVED": (
            "Your application was automatically approved because the officer did not "
            "decide within 15 days. The pension will be sent to your bank account."
        ),
        "WITHDRAWN": "You withdrew this application. You may submit a new one.",
    }

    try:
        conn = portal.get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT application_no, applicant_name, status, submitted_at, decided_at, block "
            "FROM applications WHERE mobile = %s ORDER BY submitted_at DESC LIMIT 1",
            (mobile,)
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error("get_application_status error mobile=%s: %s", mobile, e)
        return {"found": False, "message": "Could not fetch your application status. Please try again."}

    if not row:
        return {
            "found": False,
            "application_no": None,
            "status": None,
            "message": "No application found for your mobile number. Use submit_application to apply.",
        }

    app_no, name, status, submitted_at, decided_at, blk = row
    return {
        "found": True,
        "application_no": app_no,
        "applicant_name": name,
        "status": status,
        "block": blk,
        "submitted_at": submitted_at.isoformat() if submitted_at else None,
        "decided_at": decided_at.isoformat() if decided_at else None,
        "message": STATUS_EXPLANATIONS.get(status, f"Status: {status}"),
    }


# ===========================================================================
# TOOL 7: withdraw_application  (auth required)
# ===========================================================================

@mcp.tool()
def withdraw_application() -> dict:
    """
    Withdraw the authenticated citizen's current PENDING application.

    Only PENDING applications can be withdrawn. After withdrawal,
    you can submit a new application — for example, to correct your bank details.
    No arguments needed — operates on the citizen's own application.
    """
    try:
        claims = _require_citizen_auth()
    except AuthError as e:
        return {"success": False, "message": f"Authentication required: {e.message}"}

    mobile = claims["mobile"]

    try:
        conn = portal.get_db()
        cur = conn.cursor()
        cur.execute(
            "UPDATE applications SET status = 'WITHDRAWN', decided_at = %s, decided_by = %s "
            "WHERE mobile = %s AND status = 'PENDING' RETURNING id, application_no",
            (datetime.now(), f"mcp:citizen:{mobile}", mobile)
        )
        row = cur.fetchone()
        if row:
            app_id, app_no = row
            # RULE 5: Audit with MCP actor
            portal.write_audit(cur, app_id, "WITHDRAW", f"mcp:citizen:{mobile}",
                               "Withdrawn via citizen AI assistant")
            conn.commit()
            cur.close()
            conn.close()
            return {
                "success": True,
                "message": (
                    f"Application {app_no} has been withdrawn. "
                    "You can now submit a new application with correct details."
                ),
            }
        else:
            cur.close()
            conn.close()
            return {
                "success": False,
                "message": (
                    "No pending application found to withdraw. "
                    "Only PENDING applications can be withdrawn. "
                    "Use get_application_status to check your current status."
                ),
            }
    except Exception as e:
        logger.error("withdraw_application error mobile=%s: %s", mobile, e)
        return {"success": False, "message": "Database error. Please try again."}
