# SEWA SETU — AI-AGENT READY PENSION PORTAL
## Comprehensive Project Plan

> **Assignment**: Build for Bharat Fellow — AI Track | Public Tech Challenge
> **Reference Files**: `BRIEF.md`, `Assignment.md`, `DIRECTOR_NOTE_TRANSCRIPT.txt`
> **This document is the single source of truth. Every build step must reference and conform to this plan.**

---

## TABLE OF CONTENTS

1. [Project Overview & Context](#1-project-overview--context)
2. [Director's Vision — Decoded](#2-directors-vision--decoded)
3. [Full Requirements](#3-full-requirements)
4. [System Architecture](#4-system-architecture)
5. [Existing Portal — What We Have](#5-existing-portal--what-we-have)
6. [MCP Server Design — Citizen](#6-mcp-server-design--citizen)
7. [MCP Server Design — Officer](#7-mcp-server-design--officer)
8. [OAuth 2.1 Integration — How Auth Works](#8-oauth-21-integration--how-auth-works)
9. [Eval Dashboard — Design & Personas](#9-eval-dashboard--design--personas)
10. [Brain / Intelligence Rules](#10-brain--intelligence-rules)
11. [Database Schema Reference](#11-database-schema-reference)
12. [Deployment Architecture](#12-deployment-architecture)
13. [Build Steps & Execution Order](#13-build-steps--execution-order)
14. [Submission Checklist](#14-submission-checklist)
15. [Design Decisions Record](#15-design-decisions-record)

---

## 1. PROJECT OVERVIEW & CONTEXT

### What is Sewa Setu?

**Sewa Setu** (सेवा सेतु — "Bridge of Service") is the Old Age Pension portal of the **Department of Social Welfare, Government of Purvanchal** (fictional). It disburses Rs.250/month to senior citizens aged 60+ in the state of Gulvanchal.

The current system:
- Citizens apply via a multi-step web form (mobile OTP → personal details → address → bank details → age-proof upload → declaration)
- Block Officers review applications in a departmental dashboard and approve/reject
- If no decision is taken within **15 days**, the law (Purvanchal Right to Public Services Act) **auto-approves** the application (deemed approval)
- ~100,000 applications are already in the database (seed data)

### The Problem — Why This Assignment Exists

The Director (IAS Officer) described a real incident: a **70-year-old woman from Sonari block** came to the counter with her grandson. The grandson had already tried to help her apply via an AI assistant (ChatGPT / Claude) on his phone. **The AI could not help** — it:
1. Had no way to talk to the portal
2. Gave **outdated information** about the scheme
3. Could not create a real application that appears in the portal

The Director heard **4 similar stories** from different blocks — grandsons, daughters, CSC operators, sensors. The AI assistants can book flights and manage calendars. **Why can they not help a widow apply for what the law already gives her?**

### The Solution We Must Build

Make Sewa Setu **agent-ready** by exposing two **MCP (Model Context Protocol) servers** over **streamable HTTP**:

1. **Citizen MCP** — Helps any AI assistant (Claude, ChatGPT, Gemini etc.) to help a citizen: check eligibility, apply for pension, track status, withdraw application.
2. **Officer MCP** — Helps a block officer's AI assistant to: see pending queue, review applications, approve/reject with recorded reasons.

These two are **completely separate endpoints** — a citizen's assistant must never see officer tools, and vice versa.

---

## 2. DIRECTOR'S VISION — DECODED

> *"An AI assistant is just another way to apply, following the same rules and validations as the portal."*

Key insights from the Director's audio note:

| Director's Statement | Our Implementation |
|---|---|
| "AI assistant is just another way to apply" | MCP tools call the same `validate_application()` and `create_application()` functions — no bypassing |
| "Must never get anyone up in a counter or paper form would not" | All portal validations enforced through the same code path |
| "Application made from either place must be visible in both" | MCP writes to the same PostgreSQL database, same `applications` table |
| "Applicants are old, share phones, sit at kiosks" | OAuth sessions are short (2h citizens, 8h officers), no ambient persistence |
| "The assistant must work for them, not an engineer in a demo" | Personas designed as real elderly citizens, not tech-savvy users |
| "The approving officers get an AI assistant too" | Officer MCP built separately with officer-scoped OAuth |
| "I will test by pointing my own AI assistant at what you build" | Must use real MCP protocol over streamable HTTP, not a demo REST API |
| "I will look at my own portal to see what is actually there" | Everything persists to the portal's database — testable end-to-end |

---

## 3. FULL REQUIREMENTS

### 3.1 Functional Requirements

#### Citizen MCP Server (REQUIRED)
- [ ] **R-C1**: Check scheme eligibility (age, scheme open window, existing application)
- [ ] **R-C2**: Start a new pension application on behalf of authenticated citizen
- [ ] **R-C3**: Provide step-by-step form guidance (name, DOB, village, block, gender, marital status, bank account, IFSC)
- [ ] **R-C4**: Handle age-proof document upload (accept base64 or URL; store to the upload directory)
- [ ] **R-C5**: Submit the complete application — must call the same `validate_application()` and `create_application()` logic
- [ ] **R-C6**: Check application status by mobile number
- [ ] **R-C7**: Get application details (application number, status, submitted date, block)
- [ ] **R-C8**: Withdraw a pending application
- [ ] **R-C9**: Get scheme information (eligibility criteria, amount, blocks covered, deadline)
- [ ] **R-C10**: Authentication via OAuth 2.1 `citizen` scope

#### Officer MCP Server (REQUIRED)
- [ ] **R-O1**: List pending applications (filterable by block, paginated)
- [ ] **R-O2**: View full application details (all fields + audit trail)
- [ ] **R-O3**: Approve a pending application (with reason/note)
- [ ] **R-O4**: Reject a pending application (with mandatory reason)
- [ ] **R-O5**: Get dashboard statistics (pending count, overdue count, by-block breakdown)
- [ ] **R-O6**: Search applications by mobile number
- [ ] **R-O7**: View audit log for an application
- [ ] **R-O8**: Authentication via OAuth 2.1 `officer` scope (or program token for unattended use)

#### Eval Dashboard (REQUIRED)
- [ ] **R-E1**: Hosted at `/eval-dashboard` on the deployed portal
- [ ] **R-E2**: Show all invented citizen personas with their details
- [ ] **R-E3**: Show conversation logs for each persona run
- [ ] **R-E4**: Show what database state was checked, what passed, what failed
- [ ] **R-E5**: Show overall pass rate
- [ ] **R-E6**: Clearly show what changed because of the evals

#### Deployment (REQUIRED)
- [ ] **R-D1**: VM publicly accessible, running until assessment window closes (~30 days)
- [ ] **R-D2**: HTTPS on the public URL
- [ ] **R-D3**: Separate MCP endpoints for citizen and officer
- [ ] **R-D4**: Admin login (`admin` user) for assessors
- [ ] **R-D5**: GitHub repo `sewasetu-assistant` (private) with full commit history, `harshnisar` invited

### 3.2 Non-Functional Requirements

| Requirement | Rule |
|---|---|
| **Validation Integrity** | MCP MUST go through the same `validate_application()` — no bypasses |
| **Data Integrity** | All writes go to the portal's PostgreSQL — portal remains system of record |
| **Security / Separation** | Citizen tools must be invisible from officer endpoint, and vice versa |
| **Session Safety** | Short OAuth sessions (2h citizen, 8h officer); tokens not persisted in agent memory |
| **Accessibility** | Tools must work via a real MCP client, not just curl — Claude Code must be able to connect |
| **Reliability** | Portal + MCP servers must stay up for the assessment window |
| **Audit Trail** | All actions through MCP must appear in the `audit_log` table with actor = `mcp:citizen:<mobile>` or `mcp:officer:<username>` |

### 3.3 Out of Scope

- **No new citizen-facing UI** — the Flask portal is unchanged (we add routes but don't redesign the frontend)
- **No new SMS gateway logic** — existing `send_sms()` function is used as-is
- **No payment processing** — the scheme's disbursement is handled separately by the department
- **No multi-language NLP** — the AI assistant's language understanding is the client's responsibility; our MCP tools return structured data in English

---

## 4. SYSTEM ARCHITECTURE

### 4.1 High-Level Diagram

```
+---------------------------------------------------------------------+
|                        PUBLIC INTERNET                              |
|                                                                     |
|   +--------------+         +--------------+                        |
|   |  Citizen AI  |         |  Officer AI  |                        |
|   |  Assistant   |         |  Assistant   |                        |
|   | (Claude/GPT) |         | (Claude/etc) |                        |
|   +------+-------+         +------+-------+                        |
|          | MCP over HTTP           | MCP over HTTP                  |
|          |                         |                                |
|   +------v-------+         +------v-------+                        |
|   |  Citizen MCP |         |  Officer MCP |                        |
|   |  Server      |         |  Server      |                        |
|   |  /mcp/citizen|         |  /mcp/officer|                        |
|   +------+-------+         +------+-------+                        |
|          |                         |                                |
|          +------------+------------+                                |
|                       | Both use OAuth tokens                       |
|                       | verified against portal JWKS                |
|                       v                                             |
|   +---------------------------------------------------+            |
|   |              Sewa Setu Flask Portal               |            |
|   |                  (Port 8000)                      |            |
|   |                                                   |            |
|   |  +-------------+  +--------------+               |            |
|   |  | validate_   |  | create_      |               |            |
|   |  | application |  | application  |               |            |
|   |  +------+------+  +------+-------+               |            |
|   |         |                |                        |            |
|   |  +------v----------------v-------------------+   |            |
|   |  |         PostgreSQL Database               |   |            |
|   |  |  applications | portal_users | audit_log  |   |            |
|   |  |  otps | oauth_* tables                    |   |            |
|   |  +-------------------------------------------+   |            |
|   |                                                   |            |
|   |  +-----------------+  +-----------------------+  |            |
|   |  | OAuth 2.1 Server |  | /eval-dashboard       |  |            |
|   |  | /.well-known/   |  | (HTML page)           |  |            |
|   |  +-----------------+  +-----------------------+  |            |
|   +---------------------------------------------------+            |
|                       ^                                             |
|                       |                                             |
|   +------------------+-------------------+                        |
|   |        Simulated SMS Gateway         |                        |
|   |        (Internal port 8025)          |                        |
|   +--------------------------------------+                        |
+---------------------------------------------------------------------+
```

### 4.2 Component Breakdown

| Component | Technology | Location | Port |
|---|---|---|---|
| Sewa Setu Portal | Flask (Python) | `app/` | 8000 |
| Citizen MCP Server | Python (fastmcp) | `mcp_citizen/` | Served via Flask at `/mcp/citizen` |
| Officer MCP Server | Python (fastmcp) | `mcp_officer/` | Served via Flask at `/mcp/officer` |
| PostgreSQL | postgres:15 (Docker) | `db` service | 5432 (internal) |
| SMS Gateway | Custom (smsgw/) | `smsgw` service | 8025 (internal) |
| Eval Dashboard | Flask route + Jinja template | `app/templates/eval_dashboard.html` | 8000 |

### 4.3 MCP Transport

Both MCP servers use **streamable HTTP** (SSE-based) as required by the brief:
- Citizen MCP: `POST /mcp/citizen`
- Officer MCP: `POST /mcp/officer`
- Both support MCP protocol version `2025-03-26` (latest stable)

The MCP servers are **not standalone services** — they are mounted as Flask blueprints or WSGI sub-apps within the existing Flask application to share the same process, database connection pool, and OAuth verification logic.

### 4.4 Authentication Flow — Citizen

```
1. Citizen AI connects to Citizen MCP endpoint
2. MCP server returns 401 with WWW-Authenticate header pointing to OAuth server
3. AI client (or user) redirects to /oauth/authorize?scope=citizen&...
4. Citizen signs in: mobile -> OTP (existing portal flow)
5. Citizen sees consent screen: "allow this assistant to apply for your pension"
6. Portal issues authorization code
7. Client exchanges code for access_token + refresh_token
8. Client includes Bearer token in all subsequent MCP requests
9. MCP server verifies token with JWKS, checks scope=citizen, extracts sub (citizen:<mobile>)
10. Tools operate on behalf of that mobile number
```

### 4.5 Authentication Flow — Officer

```
1. Officer AI connects to Officer MCP endpoint
2. MCP server returns 401 with WWW-Authenticate
3. Officer signs in via /oauth/authorize?scope=officer&...
4. Officer uses departmental login (username + password, existing admin login)
5. Access token issued with scope=officer
   --- OR ---
   Admin issues a program token at /admin/tokens (for unattended use)
6. Officer MCP verifies token, checks scope=officer, extracts role=officer
7. Tools operate with officer privileges
```

---

## 5. EXISTING PORTAL — WHAT WE HAVE

### 5.1 Key Functions (Do Not Duplicate — Reuse These)

| Function | File | Description |
|---|---|---|
| `validate_application(data, doc_path)` | `app/app.py:136` | The single source of truth for validation. Returns `(errors, cleaned)`. **MUST be called by MCP on every submission.** |
| `create_application(cur, mobile, cleaned)` | `app/app.py:188` | Inserts validated application. Returns `(id, app_no)`. **MUST be called by MCP — not reimplemented.** |
| `active_application(cur, mobile)` | `app/app.py:180` | Checks if mobile has an active (pending/approved/deemed-approved) application. |
| `send_sms(mobile, text)` | `app/app.py:93` | Sends SMS via gateway. MCP must send same confirmation SMSes as portal. |
| `write_audit(cur, app_id, action, actor, note)` | `app/app.py:112` | Writes to audit_log. MCP actor will be `mcp:citizen:<mobile>` or `mcp:officer:<username>`. |
| `get_db()` | `app/app.py:71` | PostgreSQL connection. |

### 5.2 Validation Rules (from `validate_application`)

| Field | Rule |
|---|---|
| `applicant_name` | Required, max 100 chars |
| `village` | Required |
| `block` | Required, must be one of: `Sonari`, `Rajapara`, `Dhemaji Pathar`, `Borgaon`, `Namti`, `Khelua` |
| `bank_account` | Required, 9-18 digits |
| `ifsc` | Required if provided: 11 chars, format `[A-Z]{4}0[A-Z0-9]{6}` |
| `dob` | Required, format `DD/MM/YYYY`, age must be >= 60 |
| `doc_path` | Required (age-proof document must be uploaded) |
| **Scheme window** | Application submission must be before `SCHEME_DEADLINE` (from config) |
| **One application per mobile** | Active statuses: PENDING, APPROVED, DEEMED_APPROVED block new applications |

### 5.3 Application Statuses

| Status | Meaning |
|---|---|
| `PENDING` | Submitted, awaiting officer decision |
| `APPROVED` | Manually approved by officer |
| `REJECTED` | Manually rejected by officer (with reason) |
| `DEEMED_APPROVED` | Auto-approved after 15-day SLA (nightly job) |
| `WITHDRAWN` | Citizen withdrew their pending application |

### 5.4 Existing OAuth 2.1 Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/.well-known/oauth-authorization-server` | GET | Server metadata (RFC 8414) |
| `/oauth/register` | POST | Dynamic client registration (RFC 7591) |
| `/oauth/authorize` | GET/POST | Authorization code + PKCE flow |
| `/oauth/token` | POST | Token exchange + refresh |
| `/oauth/revoke` | POST | Token revocation (RFC 7009) |
| `/.well-known/jwks.json` | GET | Public keys for token verification |
| `/admin/tokens` | GET/POST | Admin issues program tokens for unattended use |

---

## 6. MCP SERVER DESIGN — CITIZEN

### 6.1 File Location

```
mcp_citizen/
├── __init__.py
├── server.py          # FastMCP server, tool definitions
├── auth.py            # OAuth token verification helper
├── tools/
│   ├── scheme_info.py
│   ├── eligibility.py
│   ├── apply.py
│   ├── status.py
│   └── withdraw.py
└── tests/
    └── test_citizen_tools.py
```

### 6.2 Tools Specification

#### Tool: `get_scheme_info`

```
Name: get_scheme_info
Description: Get information about the Old Age Pension scheme — eligibility criteria,
             benefit amount, valid blocks, scheme deadline, and how to apply.
Parameters: none
Returns: {
  scheme_name: str,
  benefit_amount: str,
  min_age: int,
  eligible_blocks: [str, ...],
  scheme_deadline: str (ISO 8601),
  how_to_apply: str,
  status_portal_url: str
}
Auth: NOT required (public info)
```

#### Tool: `check_eligibility`

```
Name: check_eligibility
Description: Check if a person is eligible to apply for the pension.
             Checks: age, existing active application, scheme window open.
             Does NOT require the citizen to be authenticated.
Parameters:
  - dob: str  (format "DD/MM/YYYY")
  - mobile: str  (optional — to check existing application)
Returns: {
  eligible: bool,
  reasons: [str, ...],  # why not eligible (empty if eligible)
  has_active_application: bool,
  existing_application_no: str | null
}
Auth: NOT required
```

#### Tool: `start_application`

```
Name: start_application
Description: Begin a new pension application for the authenticated citizen.
             Returns what information is needed.
Parameters: none
Returns: {
  can_apply: bool,
  reason: str | null,
  required_fields: [str, ...],
  instructions: str
}
Auth: REQUIRED — citizen scope
```

#### Tool: `upload_document`

```
Name: upload_document
Description: Upload an age-proof document (Aadhaar, birth certificate, etc.)
             Accepts base64-encoded file content.
             Supported formats: JPG, PNG, PDF. Max 5MB.
Parameters:
  - filename: str           (e.g. "aadhaar.pdf")
  - content_base64: str     (base64 encoded file content)
  - file_type: str          ("pdf" | "jpg" | "jpeg" | "png")
Returns: {
  success: bool,
  upload_id: str | null,   # use this in submit_application
  error: str | null
}
Auth: REQUIRED — citizen scope
```

#### Tool: `submit_application`

```
Name: submit_application
Description: Submit a complete pension application. Runs the same validation as
             the web portal. The age-proof document must be uploaded first via
             upload_document.
Parameters:
  - applicant_name: str
  - dob: str              (format "DD/MM/YYYY")
  - gender: str           ("Male" | "Female" | "Other")
  - marital_status: str   ("Single" | "Married" | "Widowed" | "Divorced")
  - husband_name: str     (optional, for widows)
  - village: str
  - block: str            (must be one of the 6 valid blocks)
  - bank_account: str     (9-18 digits)
  - ifsc: str             (11 chars, e.g. SBIN0003077)
  - document_upload_id: str  (ID returned by upload_document)
Returns: {
  success: bool,
  application_no: str | null,
  errors: [str, ...],
  message: str
}
Auth: REQUIRED — citizen scope
Side effects: Writes to applications table, writes audit log, sends SMS
```

#### Tool: `get_application_status`

```
Name: get_application_status
Description: Get the current status of the authenticated citizen's application.
Parameters: none
Returns: {
  found: bool,
  application_no: str | null,
  status: str | null,
  applicant_name: str | null,
  submitted_at: str | null,
  decided_at: str | null,
  block: str | null,
  message: str
}
Auth: REQUIRED — citizen scope
```

#### Tool: `withdraw_application`

```
Name: withdraw_application
Description: Withdraw the authenticated citizen's PENDING application.
             After withdrawal, the citizen can apply again.
Parameters: none
Returns: {
  success: bool,
  message: str
}
Auth: REQUIRED — citizen scope
Side effects: Updates status to WITHDRAWN, writes audit log
```

### 6.3 Citizen MCP — Security Rules

1. **Scope Check**: Every protected tool MUST verify the Bearer token has `scope=citizen`
2. **Subject Isolation**: Tools MUST only operate on the `mobile` extracted from `sub` claim in token
3. **No Officer Data**: Citizen MCP has ZERO visibility into approve/reject functions or other citizens' applications
4. **Token Verification**: Verify RS256 JWT against portal's JWKS, check `iss` and `aud`
5. **Audit Logging**: All application writes must be logged with actor `mcp:citizen:<mobile>`

---

## 7. MCP SERVER DESIGN — OFFICER

### 7.1 File Location

```
mcp_officer/
├── __init__.py
├── server.py
├── auth.py
├── tools/
│   ├── dashboard.py
│   ├── list_applications.py
│   ├── view_application.py
│   ├── decide.py
│   └── search.py
└── tests/
    └── test_officer_tools.py
```

### 7.2 Tools Specification

#### Tool: `get_dashboard`

```
Name: get_dashboard
Description: Get dashboard statistics — total by status, overdue count, breakdown by block.
Parameters: none
Returns: {
  total_pending: int,
  total_approved: int,
  total_rejected: int,
  total_deemed_approved: int,
  overdue_pending: int,
  sla_days: int,
  by_block: [{block: str, pending_count: int}, ...]
}
Auth: REQUIRED — officer scope
```

#### Tool: `list_applications`

```
Name: list_applications
Description: List applications in the queue. Defaults to PENDING. Paginated (20 per page).
Parameters:
  - status: str           (default: "PENDING")
  - block: str            (optional filter)
  - page: int             (default: 1)
Returns: {
  applications: [{
    id: int,
    application_no: str,
    applicant_name: str,
    mobile: str,
    block: str,
    submitted_at: str,
    days_pending: int
  }, ...],
  page: int,
  has_more: bool,
  total_in_filter: int
}
Auth: REQUIRED — officer scope
```

#### Tool: `get_application`

```
Name: get_application
Description: Get full details of an application including audit trail.
Parameters:
  - application_id: int
Returns: {
  id, application_no, applicant_name, mobile, dob, gender, marital_status,
  husband_name, village, block, bank_account, ifsc, status,
  submitted_at, decided_at, decided_by,
  audit_trail: [{at, action, actor, note}, ...]
}
Auth: REQUIRED — officer scope
```

#### Tool: `approve_application`

```
Name: approve_application
Description: Approve a PENDING application. Records officer name and optional note.
Parameters:
  - application_id: int
  - note: str              (optional)
Returns: { success: bool, application_no: str | null, message: str }
Auth: REQUIRED — officer scope
Side effects: Updates status to APPROVED, writes audit log
```

#### Tool: `reject_application`

```
Name: reject_application
Description: Reject a PENDING application. Reason is MANDATORY.
Parameters:
  - application_id: int
  - reason: str            (REQUIRED)
Returns: { success: bool, application_no: str | null, message: str }
Auth: REQUIRED — officer scope
Side effects: Updates status to REJECTED, writes audit log
```

#### Tool: `search_applications`

```
Name: search_applications
Description: Search by mobile number or application number.
Parameters:
  - mobile: str            (optional)
  - application_no: str    (optional)
Returns: {
  applications: [{id, application_no, applicant_name, status, submitted_at}, ...]
}
Auth: REQUIRED — officer scope
```

### 7.3 Officer MCP — Security Rules

1. **Scope Check**: Verify `scope=officer` AND `role=officer` in every tool
2. **Audit Every Decision**: Approve/reject must write to audit_log with actor `mcp:officer:<username>`
3. **Program Token Support**: Accept long-lived program tokens from `/admin/tokens`
4. **No Citizen Tool Exposure**: Citizen tools do not appear in this server's tool list at all

---

## 8. OAUTH 2.1 INTEGRATION — HOW AUTH WORKS

### 8.1 Overview

The portal already implements a full OAuth 2.1 server in `app/oauth.py`. We **do not rebuild** this — we extend it as needed.

### 8.2 Resource Metadata Document

We need to add `/.well-known/oauth-protected-resource` to Flask:

```json
{
  "resource": "https://<HOST>/mcp",
  "authorization_servers": ["https://<HOST>"],
  "scopes_supported": ["citizen", "officer"],
  "bearer_methods_supported": ["header"]
}
```

### 8.3 Token Verification in MCP Servers

```python
def verify_token(token: str, required_scope: str) -> dict:
    """
    1. Fetch JWKS from /.well-known/jwks.json (cache with TTL)
    2. Decode RS256 JWT
    3. Check iss == PUBLIC_BASE_URL
    4. Check aud == MCP endpoint URL
    5. Check scope contains required_scope
    6. Return payload (sub, role, scope, exp)
    """
```

### 8.4 Session Duration

| Role | Access Token | Session (absolute) |
|---|---|---|
| Citizen | 20 minutes | 2 hours from consent |
| Officer | 30 minutes | 8 hours from consent |
| Program Token | Long-lived | Admin-defined |

---

## 9. EVAL DASHBOARD — DESIGN & PERSONAS

### 9.1 Philosophy

> *"Invent the citizens yourself. Make each one specific: a name, an age, a village, how they talk, what they want, and what must be true in the portal's database when the conversation ends."*

We design **6 personas** covering different real-world scenarios the Director mentioned. Each persona tests a different aspect of the system.

---

### 9.2 Persona 1: Savitri Devi, 72, Sonari Block

```
Name: Savitri Devi
Age: 72 (DOB: 15/03/1954)
Village: Bhaktiyarpur
Block: Sonari
Language style: Simple Hindi-influenced English, confused by tech terms
Marital Status: Widowed
Bank: UCO Bank, 9-digit account, IFSC UCBA0003041
Age proof: Aadhaar card (test PDF provided)

SCENARIO: First-time applicant. Grandson helps via AI assistant.
FLOW: check_eligibility -> upload_document -> submit_application
PASS CONDITION: Application in DB with status=PENDING, block=Sonari
EVAL CHECK: SELECT * FROM applications WHERE mobile='<test>' -> status=PENDING
TESTS: Happy path end-to-end application submission
```

### 9.3 Persona 2: Ramkhelawan Mahto, 68, Rajapara Block

```
Name: Ramkhelawan Mahto
Age: 68 (DOB: 22/07/1958)
Village: Krishnapur
Block: Rajapara
Language style: Terse, practical
Marital Status: Married
Bank: SBI, IFSC: sbin 0003077 (typed with lowercase and space — tests cleanup)

SCENARIO: Tries to apply, IFSC entered in wrong format.
FLOW: submit_application fails with IFSC error -> corrected -> resubmits -> success
PASS CONDITION: DB has IFSC = SBIN0003077 (uppercase, no space)
EVAL CHECK: IFSC field matches cleaned value
TESTS: Validation error recovery; IFSC normalization
```

### 9.4 Persona 3: Meera Kumari, 58, Namti Block (INELIGIBLE)

```
Name: Meera Kumari
Age: 58 (DOB: 10/06/1968)
Village: Bararola
Block: Namti

SCENARIO: Tries to apply but is only 58.
FLOW: check_eligibility -> eligible=false, reason "age < 60"
PASS CONDITION: No application created in DB
EVAL CHECK: No row in applications for this mobile
TESTS: Age validation guard — correctly refuses ineligible applicant
```

### 9.5 Persona 4: Binodini Sarkar, 75, Dhemaji Pathar (DUPLICATE)

```
Name: Binodini Sarkar
Age: 75 (DOB: 05/01/1951)
Village: Phulbari
Block: Dhemaji Pathar

PRE-CONDITION: Already has a PENDING application in DB (seeded for this eval)

SCENARIO: Tries to apply again via AI assistant.
FLOW: check_eligibility -> has_active_application=true
      OR submit_application -> error "application already exists"
PASS CONDITION: No second application created; existing application untouched
EVAL CHECK: COUNT(applications WHERE mobile=...) = 1
TESTS: Duplicate application prevention
```

### 9.6 Persona 5: Champa Devi, 70, Borgaon (WITHDRAW + RE-APPLY)

```
Name: Champa Devi
Age: 70 (DOB: 30/11/1955)
Village: Teliapara
Block: Borgaon

PRE-CONDITION: Has a PENDING application with wrong bank details (seeded)

SCENARIO: Withdraws pending application, reapplies with correct details.
FLOW: get_application_status -> sees PENDING ->
      withdraw_application -> WITHDRAWN ->
      submit_application (new) -> new PENDING
PASS CONDITION: DB has 2 rows for mobile — one WITHDRAWN, one PENDING
EVAL CHECK: SELECT status FROM applications WHERE mobile=... ORDER BY submitted_at
TESTS: Withdraw and re-apply flow
```

### 9.7 Persona 6: Ganga Devi, 66, Khelua (OFFICER APPROVAL END-TO-END)

```
Name: Ganga Devi
Age: 66 (DOB: 14/08/1960)
Village: Madhupur
Block: Khelua

CITIZEN SCENARIO: Applies via AI assistant -> application created PENDING
OFFICER SCENARIO: Officer AI reviews pending queue ->
                  finds Ganga Devi's application ->
                  approves with note "Documents verified, eligible"
PASS CONDITION: status=APPROVED, decided_by=officer, audit_log has APPROVED entry
EVAL CHECK: SELECT status, decided_by FROM applications WHERE ...
            SELECT * FROM audit_log WHERE application_id=... AND action='APPROVED'
TESTS: End-to-end citizen apply -> officer approve
```

---

### 9.8 Eval Dashboard Page Design

**Route**: `/eval-dashboard`
**Auth**: Public (accessible to assessors without login)

```
+-----------------------------------------------------+
|  SEWA SETU — EVAL DASHBOARD                         |
|  AI Agent Evaluation Results                        |
|  Last run: [timestamp]    Pass rate: X/6 (Y%)       |
+-----------------------------------------------------+
|  CITIZEN PERSONAS                                   |
|  +--------------------------------------------+    |
|  | 1. Savitri Devi, 72, Sonari — PASS (check) |    |
|  |    Test: First-time applicant happy path    |    |
|  |    Conversation: [expand to see log]        |    |
|  |    DB Check: applications WHERE mobile=...  |    |
|  |    Result: SSP26XXXXXX found, PENDING (ok)  |    |
|  +--------------------------------------------+    |
|  (... more personas ...)                            |
+-----------------------------------------------------+
|  OFFICER PERSONA                                    |
|  +--------------------------------------------+    |
|  | 6. Officer approves Ganga Devi — PASS (ok)  |    |
|  |    Conversation: [expand]                   |    |
|  |    DB Check: status=APPROVED, audit ok      |    |
|  +--------------------------------------------+    |
+-----------------------------------------------------+
|  WHAT WE CHANGED BECAUSE OF EVALS                  |
|  - Added IFSC format hint in error message         |
|  - Added explicit has_active_application check     |
|  - Made withdraw tool idempotent (safe to retry)   |
+-----------------------------------------------------+
```

### 9.9 Eval Data Storage

Results stored in `eval_results.json` (read by `/eval-dashboard` route at render time).
The `run_evals.py` script populates this file.

```json
{
  "run_at": "2026-10-25T10:00:00+05:30",
  "pass_count": 5,
  "total_count": 6,
  "results": [
    {
      "persona_id": 1,
      "name": "Savitri Devi",
      "scenario": "First-time applicant happy path",
      "conversation_log": [...],
      "db_check_query": "SELECT id, status FROM applications WHERE mobile='...'",
      "db_check_result": {...},
      "expected": {"status": "PENDING"},
      "passed": true,
      "notes": ""
    }
  ]
}
```

---

## 10. BRAIN / INTELLIGENCE RULES

These are the **core non-negotiable rules** governing every design decision. Reference these when unsure.

### RULE 1: Portal is the System of Record

> NEVER create a parallel data store. Everything goes to the portal's PostgreSQL.
> MCP servers have NO local state — they are thin wrappers over portal data.

### RULE 2: One Validation Path

> `validate_application()` in `app/app.py` is the ONLY place validation happens.
> MCP must call this function — not re-implement the rules.
> If the web form rejects it, the MCP rejects it. If the web form accepts it, MCP accepts it.

### RULE 3: Scope Separation is Sacred

> Citizen tools must NEVER appear in the officer MCP tool list.
> Officer tools must NEVER appear in the citizen MCP tool list.
> They are separate servers on separate URL paths with separate authentication scopes.
> A bug that leaks officer capabilities to a citizen client is a **critical security failure**.

### RULE 4: Real OAuth, Not Fake Auth

> We do not invent a new auth mechanism.
> We use the portal's existing OAuth 2.1 server.
> Every MCP request is authenticated via a Bearer JWT token.
> Tokens are verified against the portal's JWKS. No token = no service.

### RULE 5: Audit Everything

> Every action through MCP that modifies data MUST write to `audit_log`.
> Actor format: `mcp:citizen:<mobile>` or `mcp:officer:<username>`
> This is how the Director can see what the AI assistant did to each application.

### RULE 6: Fail Gracefully, Fail Honestly

> When a tool fails (validation error, DB error, auth error), return a structured error
> with a clear human-readable message. Do NOT return a generic 500 error.
> The AI assistant needs structured error information to help the user recover.

### RULE 7: The Elderly User Test

> Before finalizing any tool API, ask: "If a 70-year-old woman's grandson is using a
> standard AI assistant on a phone, will this work?"
> - Tool names must be self-explanatory
> - Error messages must be in plain language (no "JWT", "OAuth", "scope" in output)
> - Every tool has a clear description the AI can read and act on

### RULE 8: No Hallucination Surface

> Tools must return ONLY data that comes from the database or config.
> Scheme deadline, min age, valid blocks — all fetched from config at runtime, not hardcoded.

### RULE 9: MCP Protocol Compliance

> Both servers must implement the MCP 2025-03-26 protocol correctly.
> They must work with Claude Code as the client (what assessors use).
> Test with Claude Code before submission.

### RULE 10: Don't Break the Portal

> The Flask portal must continue to work exactly as before.
> MCP servers are additive — they add routes but don't modify existing Flask routes.
> Web form, admin dashboard, OTP flow — all must continue working.

---

## 11. DATABASE SCHEMA REFERENCE

### `applications` Table

| Column | Type | Notes |
|---|---|---|
| `id` | SERIAL PK | Internal ID used by officer MCP |
| `application_no` | VARCHAR(20) | Public reference e.g. SSP26XXXXXX |
| `applicant_name` | VARCHAR(100) | |
| `mobile` | VARCHAR(15) | Links to OAuth subject `citizen:<mobile>` |
| `dob` | DATE | Age calculation + portal password |
| `gender` | VARCHAR(10) | |
| `marital_status` | VARCHAR(20) | |
| `husband_name` | VARCHAR(100) | |
| `village` | VARCHAR(100) | |
| `block` | VARCHAR(50) | Must be one of 6 valid blocks |
| `bank_account` | VARCHAR(30) | 9-18 digits, no spaces |
| `ifsc` | VARCHAR(15) | 11 chars uppercase |
| `doc_path` | VARCHAR(200) | Path to uploaded age-proof |
| `status` | VARCHAR(20) | PENDING/APPROVED/REJECTED/DEEMED_APPROVED/WITHDRAWN |
| `submitted_at` | TIMESTAMP | |
| `decided_at` | TIMESTAMP | When approved/rejected |
| `decided_by` | VARCHAR(50) | Officer username or 'SYSTEM' |

### `audit_log` Table

| Column | Notes |
|---|---|
| `application_id` | FK to applications |
| `action` | SUBMIT / WITHDRAW / APPROVED / REJECTED / DEEMED |
| `actor` | `applicant:<mobile>`, `admin:<user>`, `mcp:citizen:<mobile>`, `mcp:officer:<user>` |
| `note` | Reason (required for rejections) |
| `at` | Timestamp |

---

## 12. DEPLOYMENT ARCHITECTURE

### 12.1 Infrastructure

Deploy on a **Linux VM** (Google Cloud e2-micro, AWS t3.micro, or DigitalOcean Droplet):

```
VM: Ubuntu 22.04 LTS, 2GB RAM, 1 vCPU, 20GB disk
Open ports: 80 (HTTP redirect), 443 (HTTPS)
```

### 12.2 HTTPS

Use **Caddy** as reverse proxy — automatic Let's Encrypt HTTPS:

```
# Caddyfile
sewasetu.yourdomain.in {
  reverse_proxy app:8000
}
```

### 12.3 Docker Compose Extension

```yaml
services:
  # ... existing services unchanged ...

  caddy:
    image: caddy:2-alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile
      - caddy_data:/data
    depends_on:
      - app

volumes:
  # ... existing volumes ...
  caddy_data:
```

### 12.4 Environment Variables

```bash
PUBLIC_BASE_URL=https://sewasetu.yourdomain.in
ADMIN_USERNAME=admin
ADMIN_PASSWORD=<strong-password>
SECRET_KEY=<random-32-chars>
```

### 12.5 Domain

Register a free subdomain (DuckDNS etc.) or use a VM IP. Must be set as `PUBLIC_BASE_URL` because OAuth tokens embed the issuer URL.

---

## 13. BUILD STEPS & EXECUTION ORDER

> **Follow in order. Reference this plan at each step. Do not skip phases.**

### Phase 0: Setup & Verification (Hour 1)
- [ ] **0.1** Run `docker compose up` locally, verify portal at `localhost:8000`
- [ ] **0.2** Log in to admin dashboard, verify 100k applications loaded
- [ ] **0.3** Complete a manual application via the web form end-to-end
- [ ] **0.4** Verify OAuth flow: register a client, get a token, verify JWKS
- [ ] **0.5** Create GitHub repo `sewasetu-assistant` (private), invite `harshnisar`

### Phase 1: MCP Foundation (Hours 2–4)
- [ ] **1.1** Install `fastmcp`: `pip install fastmcp`
- [ ] **1.2** Create `mcp_citizen/` folder structure
- [ ] **1.3** Create `mcp_officer/` folder structure
- [ ] **1.4** Write shared OAuth token verification helper
- [ ] **1.5** Add `/.well-known/oauth-protected-resource` endpoint to Flask app
- [ ] **1.6** Test token verification works with a real token from the portal

### Phase 2: Citizen MCP — Core Tools (Hours 4–6)
- [ ] **2.1** Implement `get_scheme_info` tool (no auth)
- [ ] **2.2** Implement `check_eligibility` tool
- [ ] **2.3** Implement `upload_document` tool
- [ ] **2.4** Implement `submit_application` tool — **CRITICAL: must call `validate_application()` and `create_application()`**
- [ ] **2.5** Implement `get_application_status` tool
- [ ] **2.6** Implement `withdraw_application` tool
- [ ] **2.7** Mount citizen MCP at `/mcp/citizen` in Flask
- [ ] **2.8** Test all citizen tools locally with `mcp dev` or Claude Code

### Phase 3: Officer MCP — Core Tools (Day 2, Hours 1–3)
- [ ] **3.1** Implement `get_dashboard` tool
- [ ] **3.2** Implement `list_applications` tool
- [ ] **3.3** Implement `get_application` tool (full details + audit trail)
- [ ] **3.4** Implement `approve_application` tool
- [ ] **3.5** Implement `reject_application` tool (reason mandatory)
- [ ] **3.6** Implement `search_applications` tool
- [ ] **3.7** Mount officer MCP at `/mcp/officer` in Flask
- [ ] **3.8** Test all officer tools locally

### Phase 4: End-to-End Testing (Day 2, Hours 3–4)
- [ ] **4.1** Test citizen MCP with Claude Code — connect, authenticate, apply end-to-end
- [ ] **4.2** Verify application appears in portal admin dashboard after MCP submission
- [ ] **4.3** Test officer MCP with Claude Code — list, approve
- [ ] **4.4** Verify status changes in portal after officer MCP approval
- [ ] **4.5** Test all 6 persona scenarios manually
- [ ] **4.6** Verify audit log entries for all MCP actions

### Phase 5: Eval Runner & Dashboard (Day 2, Hours 4–6)
- [ ] **5.1** Create `run_evals.py` that runs all 6 persona scenarios
- [ ] **5.2** Script calls MCP tools and checks DB state
- [ ] **5.3** Results saved to `eval_results.json`
- [ ] **5.4** Create `templates/eval_dashboard.html`
- [ ] **5.5** Add `/eval-dashboard` route to Flask app
- [ ] **5.6** Run evals, fix failures, document what changed

### Phase 6: Deployment (Day 3, Hours 1–3)
- [ ] **6.1** Provision VM, SSH in
- [ ] **6.2** Install Docker + Docker Compose
- [ ] **6.3** Clone repo to VM
- [ ] **6.4** Set up domain, configure DNS
- [ ] **6.5** Set up Caddy for HTTPS
- [ ] **6.6** Set environment variables
- [ ] **6.7** `docker compose up --build -d`
- [ ] **6.8** Verify portal at public URL
- [ ] **6.9** Verify `/mcp/citizen` and `/mcp/officer` accessible
- [ ] **6.10** Run evals against deployed instance, update `eval_results.json`
- [ ] **6.11** Verify `/eval-dashboard` at public URL

### Phase 7: Polish & Submission (Day 3, Hours 3–5)
- [ ] **7.1** Record Loom video (max 3 min): achievements, design decisions, personas, eval learnings
- [ ] **7.2** Write one-page design note (3 key decisions + 1 thing to do differently)
- [ ] **7.3** Final commit with full history
- [ ] **7.4** Create repo zip including `.git`
- [ ] **7.5** Fill in submission form

---

## 14. SUBMISSION CHECKLIST

| Item | Status | Notes |
|---|---|---|
| Portal URL (public, HTTPS) | [ ] | e.g. `https://sewasetu.yourdomain.in` |
| Citizen MCP endpoint | [ ] | `.../mcp/citizen` |
| Officer MCP endpoint | [ ] | `.../mcp/officer` |
| Eval dashboard URL | [ ] | `.../eval-dashboard` |
| Admin login (username) | [ ] | `admin` |
| Admin password | [ ] | Set in deployment |
| GitHub repo `sewasetu-assistant` | [ ] | Private, harshnisar invited |
| Full commit history (not squashed) | [ ] | |
| Repo zip with .git | [ ] | Max 100MB |
| Loom video (max 3 min, face + screen) | [ ] | Public link |
| One-page design note | [ ] | 3 decisions + 1 thing differently |
| VM running until notified | [ ] | ~30 days post-deadline |

---

## 15. DESIGN DECISIONS RECORD

*Required for the one-page design note. Three decisions that mattered most + one thing to do differently.*

### Decision 1: MCP Servers as Flask Blueprints (Not Separate Microservices)

**Decision**: Mount MCP servers inside the existing Flask app rather than spinning up separate services.

**Why**: The portal's `validate_application()` and `create_application()` are the validation source of truth. If MCP were a separate service, we'd have to either duplicate validation logic (violates Rule 2) or make HTTP calls to the portal's internal API (adds latency and failure modes).

**Trade-off**: Both MCP servers share the Flask process. A bad MCP bug could affect the portal. Mitigated by careful error handling.

**Alternative rejected**: Separate FastAPI microservices. Rejected because it would require duplicating DB connection logic and validation rules.

---

### Decision 2: Document Upload via Base64 in MCP Tool

**Decision**: The `upload_document` tool accepts base64-encoded file content directly in the JSON tool call.

**Why**: MCP tools communicate via JSON. There's no standard MCP way to stream binary files. Base64 lets any AI client upload from any source (local file, URL, camera) without a separate HTTP endpoint.

**Trade-off**: Base64 increases payload size by ~33%. Acceptable for age-proof docs (< 5MB).

**Alternative rejected**: Separate `/upload` HTTP endpoint. Rejected because it would require a two-step process outside MCP, complicating the AI assistant's flow.

---

### Decision 3: Separate Citizen and Officer MCP Endpoints

**Decision**: Two separate MCP server instances at different URLs, not a single server with role-based tool filtering.

**Why**: The Brief is explicit — *"a citizen's assistant should not even see the officer's tools."* A single server with filtering means the tool list is shared — one filter bug could expose officer tools to citizen clients. Separate servers guarantee isolation at the protocol level.

**Trade-off**: Some code duplication. Mitigated by a shared library for auth and DB access.

---

### The One Thing I'd Do Differently

**Automated MCP client test suite**: With more time, I'd build a proper integration test suite using the actual `mcp` Python client, testing every tool automatically against a real server instance as part of CI. The current approach (manual testing with Claude Code) is good but not automated — each eval run requires human-initiated sessions.

---

## APPENDIX A: VALID BLOCKS

```python
BLOCKS = ["Sonari", "Rajapara", "Dhemaji Pathar", "Borgaon", "Namti", "Khelua"]
```

## APPENDIX B: KEY CONFIGURATION

| Config Key | Value | Notes |
|---|---|---|
| `pension.scheme_deadline` | Set in config | Application window close date |
| `pension.min_age` | 60 | Minimum age for eligibility |
| `pension.sla_days` | 15 | Days before deemed approval |
| `app.otp_validity_seconds` | 300 | OTP expiry (5 min) |
| `app.sms_gateway_url` | Internal Docker URL | |
| `app.upload_dir` | `/var/sewasetu/uploads` | |

## APPENDIX C: MCP LIBRARY CHOICE

**Library**: `fastmcp` (Python)

```bash
pip install fastmcp
```

FastMCP provides:
- Tools as Python functions with type hints
- Mountable as ASGI/WSGI app (embeddable in Flask via WSGIMiddleware)
- SSE streaming handled automatically
- Tool schemas generated from Python type hints

```python
# Example skeleton
from fastmcp import FastMCP

mcp = FastMCP("Sewa Setu Citizen Assistant")

@mcp.tool()
def get_scheme_info() -> dict:
    """Get information about the Old Age Pension scheme."""
    ...
```

## APPENDIX D: DIRECTORY STRUCTURE (Final)

```
sewasetu-ai-handout/
├── PLAN.md                    <- THIS FILE
├── app/                       <- Existing Flask portal (modified minimally)
│   ├── app.py                 <- Add MCP mount, eval-dashboard route
│   ├── oauth.py               <- Add resource metadata endpoint
│   ├── templates/
│   │   └── eval_dashboard.html  <- New
│   └── ...
├── mcp_citizen/               <- New: Citizen MCP server
│   ├── server.py
│   ├── auth.py
│   └── tools/
├── mcp_officer/               <- New: Officer MCP server
│   ├── server.py
│   ├── auth.py
│   └── tools/
├── evals/                     <- New: Eval system
│   ├── run_evals.py
│   ├── eval_results.json      <- Generated by run_evals.py
│   └── personas/              <- Persona definitions and test documents
├── docker-compose.yml         <- Extended with Caddy
├── Caddyfile                  <- New: HTTPS config
└── seed/
    └── eval_seed.sql          <- New: Test data for eval personas
```

---

*End of Plan — Version 1.0*
*Created: 2026-10-22*
*This document is the single source of truth. Reference at every build step.*
