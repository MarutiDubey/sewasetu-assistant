# -*- coding: utf-8 -*-
"""
Sewa Setu — Officer MCP Server (FastMCP 4.x)

Exposes pension queue management tools for block officer AI assistants:
  - get_dashboard          (auth)
  - list_applications      (auth)
  - get_application        (auth)
  - approve_application    (auth)
  - reject_application     (auth)
  - search_applications    (auth)

Authentication: OAuth 2.1 Bearer token with scope=officer AND role=officer,
or a long-lived program token from /admin/tokens.

PLAN.md Rules enforced:
  Rule 1: Portal is system of record (all reads/writes from portal DB)
  Rule 3: Citizen tools are ABSENT from this server
  Rule 4: Program tokens also accepted
  Rule 5: write_audit with actor mcp:officer:<username>
  Rule 6: Structured errors, mandatory reason on rejection
"""

import os
import sys
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastmcp import FastMCP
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
    name="Sewa Setu Officer Assistant",
    instructions=(
        "You are assisting a block officer of the Department of Social Welfare, "
        "Government of Purvanchal, to manage Old Age Pension applications. "
        "You can view the pending queue, examine applications in detail, "
        "and approve or reject them. Always record a clear reason when rejecting. "
        "Remember: if a PENDING application is not decided within 15 days of submission, "
        "the Purvanchal Right to Public Services Act automatically approves it."
    ),
)

import app as portal
from mcp_shared.auth import (
    verify_officer_token, extract_bearer_token, AuthError
)

logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")

MCP_URL = os.environ.get("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/") + "/mcp/officer"


# ---------------------------------------------------------------------------
# Auth helper
# ---------------------------------------------------------------------------

def _require_officer_auth() -> dict:
    """Get and verify officer OAuth token. Returns claims with 'username' key."""
    try:
        request = get_http_request()
        auth_header = request.headers.get("authorization", "") or request.headers.get("Authorization", "")
    except Exception:
        raise AuthError("Cannot read Authorization header")

    token = extract_bearer_token(auth_header)
    return verify_officer_token(token, MCP_URL)


# ===========================================================================
# TOOL 1: get_dashboard
# ===========================================================================

@mcp.tool()
def get_dashboard() -> dict:
    """
    Get the current pension queue dashboard statistics.

    Returns total applications by status, how many pending cases are overdue
    (waiting longer than the 15-day statutory SLA), and a breakdown by block.
    Use this to understand the current workload.
    """
    try:
        _require_officer_auth()
    except AuthError as e:
        return {"error": f"Authentication required: {e.message}"}

    try:
        conn = portal.get_db()
        cur = conn.cursor()

        cur.execute("SELECT status, count(*) FROM applications GROUP BY status")
        by_status = {r[0]: r[1] for r in cur.fetchall()}

        overdue_cutoff = datetime.now() - timedelta(days=portal.SLA_DAYS)
        cur.execute(
            "SELECT count(*) FROM applications WHERE status = 'PENDING' AND submitted_at < %s",
            (overdue_cutoff,)
        )
        overdue = cur.fetchone()[0]

        cur.execute(
            "SELECT block, count(*) FROM applications WHERE status = 'PENDING' "
            "GROUP BY block ORDER BY count(*) DESC"
        )
        by_block = [{"block": r[0], "pending_count": r[1]} for r in cur.fetchall()]

        cur.close()
        conn.close()
    except Exception as e:
        logger.error("get_dashboard error: %s", e)
        return {"error": "Could not load dashboard. Please try again."}

    return {
        "total_pending": by_status.get("PENDING", 0),
        "total_approved": by_status.get("APPROVED", 0),
        "total_rejected": by_status.get("REJECTED", 0),
        "total_deemed_approved": by_status.get("DEEMED_APPROVED", 0),
        "total_withdrawn": by_status.get("WITHDRAWN", 0),
        "overdue_pending": overdue,
        "sla_days": portal.SLA_DAYS,
        "overdue_note": (
            f"ATTENTION: {overdue} application(s) have been pending more than {portal.SLA_DAYS} days "
            "and will be auto-approved unless decided soon."
            if overdue > 0 else
            f"No overdue applications (SLA: {portal.SLA_DAYS} days)."
        ),
        "by_block": by_block,
    }


# ===========================================================================
# TOOL 2: list_applications
# ===========================================================================

@mcp.tool()
def list_applications(
    status: str = "PENDING",
    block: str = "",
    page: int = 1,
) -> dict:
    """
    List applications in the queue, with optional filters. Paginated (20 per page).

    Args:
        status: Filter by status: PENDING (default), APPROVED, REJECTED,
                DEEMED_APPROVED, or WITHDRAWN
        block: Optional block name to filter (e.g. "Sonari")
        page: Page number (starts at 1)

    Returns a list with key details. Use get_application for full details of one application.
    """
    try:
        _require_officer_auth()
    except AuthError as e:
        return {"error": f"Authentication required: {e.message}"}

    valid_statuses = {"PENDING", "APPROVED", "REJECTED", "DEEMED_APPROVED", "WITHDRAWN"}
    status = status.upper().strip()
    if status not in valid_statuses:
        return {"error": f"Invalid status '{status}'. Use: {', '.join(sorted(valid_statuses))}"}

    page = max(1, page)
    page_size = 20
    offset = (page - 1) * page_size
    now = datetime.now()

    try:
        conn = portal.get_db()
        cur = conn.cursor()

        if block:
            cur.execute(
                "SELECT id, application_no, applicant_name, mobile, block, submitted_at, status "
                "FROM applications WHERE status = %s AND block = %s "
                "ORDER BY submitted_at ASC LIMIT %s OFFSET %s",
                (status, block, page_size + 1, offset)
            )
        else:
            cur.execute(
                "SELECT id, application_no, applicant_name, mobile, block, submitted_at, status "
                "FROM applications WHERE status = %s "
                "ORDER BY submitted_at ASC LIMIT %s OFFSET %s",
                (status, page_size + 1, offset)
            )

        rows = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error("list_applications error: %s", e)
        return {"error": "Could not load applications. Please try again."}

    has_more = len(rows) > page_size
    rows = rows[:page_size]

    applications = []
    for r in rows:
        app_id, app_no, name, mobile, blk, submitted_at, app_status = r
        days = (now - submitted_at).days if submitted_at else 0
        applications.append({
            "id": app_id,
            "application_no": app_no,
            "applicant_name": name,
            "mobile": mobile,
            "block": blk,
            "submitted_at": submitted_at.isoformat() if submitted_at else None,
            "days_pending": days,
            "overdue": days > portal.SLA_DAYS and app_status == "PENDING",
        })

    return {
        "applications": applications,
        "page": page,
        "has_more": has_more,
        "count_on_page": len(applications),
        "filter": {"status": status, "block": block or "all blocks"},
    }


# ===========================================================================
# TOOL 3: get_application
# ===========================================================================

@mcp.tool()
def get_application(application_id: int) -> dict:
    """
    Get full details of a specific application, including the complete audit trail.

    Args:
        application_id: The numeric ID from list_applications (the 'id' field)

    Returns all applicant fields plus every action recorded in the audit trail.
    """
    try:
        _require_officer_auth()
    except AuthError as e:
        return {"found": False, "message": f"Authentication required: {e.message}"}

    try:
        conn = portal.get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, application_no, applicant_name, mobile, dob, gender, "
            "marital_status, husband_name, village, block, bank_account, ifsc, "
            "status, submitted_at, decided_at, decided_by "
            "FROM applications WHERE id = %s",
            (application_id,)
        )
        row = cur.fetchone()
        if not row:
            cur.close()
            conn.close()
            return {"found": False, "message": f"No application found with ID {application_id}."}

        cur.execute(
            "SELECT at, action, actor, note FROM audit_log "
            "WHERE application_id = %s ORDER BY at ASC",
            (application_id,)
        )
        audit_rows = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error("get_application error id=%s: %s", application_id, e)
        return {"found": False, "message": "Could not fetch application. Please try again."}

    (app_id, app_no, name, mobile, dob, gender, marital, husband,
     village, block, bank_acct, ifsc, status, submitted_at, decided_at, decided_by) = row

    days = 0
    if submitted_at and status == "PENDING":
        days = (datetime.now() - submitted_at).days

    return {
        "found": True,
        "id": app_id,
        "application_no": app_no,
        "applicant_name": name,
        "mobile": mobile,
        "dob": dob.strftime("%d/%m/%Y") if dob else None,
        "gender": gender,
        "marital_status": marital,
        "husband_name": husband,
        "village": village,
        "block": block,
        "bank_account": bank_acct,
        "ifsc": ifsc,
        "status": status,
        "submitted_at": submitted_at.isoformat() if submitted_at else None,
        "decided_at": decided_at.isoformat() if decided_at else None,
        "decided_by": decided_by,
        "days_pending": days,
        "overdue": days > portal.SLA_DAYS and status == "PENDING",
        "audit_trail": [
            {"at": r[0].isoformat() if r[0] else None, "action": r[1], "actor": r[2], "note": r[3] or ""}
            for r in audit_rows
        ],
    }


# ===========================================================================
# TOOL 4: approve_application
# ===========================================================================

@mcp.tool()
def approve_application(application_id: int, note: str = "") -> dict:
    """
    Approve a PENDING pension application.

    Records the officer's decision with timestamp. Only PENDING applications can be approved.

    Args:
        application_id: The numeric ID from list_applications
        note: Optional reason or note (e.g. "Documents verified, applicant is eligible")
    """
    try:
        claims = _require_officer_auth()
    except AuthError as e:
        return {"success": False, "application_no": None, "message": f"Authentication required: {e.message}"}

    username = claims["username"]

    try:
        conn = portal.get_db()
        cur = conn.cursor()
        cur.execute(
            "UPDATE applications SET status = 'APPROVED', decided_at = %s, decided_by = %s "
            "WHERE id = %s AND status = 'PENDING' RETURNING application_no",
            (datetime.now(), f"mcp:officer:{username}", application_id)
        )
        row = cur.fetchone()
        if row:
            app_no = row[0]
            # RULE 5: Audit with MCP officer actor
            portal.write_audit(
                cur, application_id, "APPROVED", f"mcp:officer:{username}",
                note or "Approved via officer AI assistant"
            )
            conn.commit()
            cur.close()
            conn.close()
            return {
                "success": True,
                "application_no": app_no,
                "message": f"Application {app_no} approved. The applicant will receive the pension.",
            }
        else:
            cur.close()
            conn.close()
            return {
                "success": False,
                "application_no": None,
                "message": (
                    f"Could not approve application ID {application_id}. "
                    "It may not exist or is not in PENDING status. "
                    "Use get_application to check its current status."
                ),
            }
    except Exception as e:
        logger.error("approve_application error id=%s: %s", application_id, e)
        return {"success": False, "application_no": None, "message": "Database error. Please try again."}


# ===========================================================================
# TOOL 5: reject_application
# ===========================================================================

@mcp.tool()
def reject_application(application_id: int, reason: str) -> dict:
    """
    Reject a PENDING pension application.

    A clear reason is REQUIRED — the citizen has a right to know why they were rejected.
    Only PENDING applications can be rejected.

    Args:
        application_id: The numeric ID from list_applications
        reason: The reason for rejection (required, e.g. "Applicant is below 60 years of age")
    """
    try:
        claims = _require_officer_auth()
    except AuthError as e:
        return {"success": False, "application_no": None, "message": f"Authentication required: {e.message}"}

    username = claims["username"]

    if not reason or not reason.strip():
        return {
            "success": False,
            "application_no": None,
            "message": "A reason is required when rejecting an application. The citizen has a right to know why.",
        }

    reason = reason.strip()

    try:
        conn = portal.get_db()
        cur = conn.cursor()
        cur.execute(
            "UPDATE applications SET status = 'REJECTED', decided_at = %s, decided_by = %s "
            "WHERE id = %s AND status = 'PENDING' RETURNING application_no",
            (datetime.now(), f"mcp:officer:{username}", application_id)
        )
        row = cur.fetchone()
        if row:
            app_no = row[0]
            # RULE 5: Audit with reason
            portal.write_audit(cur, application_id, "REJECTED", f"mcp:officer:{username}", reason)
            conn.commit()
            cur.close()
            conn.close()
            return {
                "success": True,
                "application_no": app_no,
                "message": f"Application {app_no} rejected. Reason recorded: {reason}",
            }
        else:
            cur.close()
            conn.close()
            return {
                "success": False, "application_no": None,
                "message": f"Could not reject application ID {application_id}. It may not exist or is not PENDING.",
            }
    except Exception as e:
        logger.error("reject_application error id=%s: %s", application_id, e)
        return {"success": False, "application_no": None, "message": "Database error. Please try again."}


# ===========================================================================
# TOOL 6: search_applications
# ===========================================================================

@mcp.tool()
def search_applications(mobile: str = "", application_no: str = "") -> dict:
    """
    Search for applications by mobile number or application number.

    At least one of mobile or application_no must be provided.

    Args:
        mobile: 10-digit mobile number to search
        application_no: Application number (e.g. "SSP26123456")
    """
    try:
        _require_officer_auth()
    except AuthError as e:
        return {"error": f"Authentication required: {e.message}"}

    if not mobile and not application_no:
        return {"error": "Provide either a mobile number or an application number to search."}

    try:
        conn = portal.get_db()
        cur = conn.cursor()

        if application_no:
            cur.execute(
                "SELECT id, application_no, applicant_name, mobile, block, status, submitted_at "
                "FROM applications WHERE application_no = %s",
                (application_no.strip(),)
            )
        else:
            cur.execute(
                "SELECT id, application_no, applicant_name, mobile, block, status, submitted_at "
                "FROM applications WHERE mobile = %s ORDER BY submitted_at DESC",
                (mobile.strip(),)
            )

        rows = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error("search_applications error: %s", e)
        return {"error": "Search failed. Please try again."}

    if not rows:
        return {
            "found": False,
            "applications": [],
            "message": f"No applications found for '{application_no or mobile}'.",
        }

    applications = [
        {
            "id": r[0], "application_no": r[1], "applicant_name": r[2],
            "mobile": r[3], "block": r[4], "status": r[5],
            "submitted_at": r[6].isoformat() if r[6] else None,
        }
        for r in rows
    ]

    return {
        "found": True,
        "applications": applications,
        "count": len(applications),
        "message": f"Found {len(applications)} application(s).",
    }
