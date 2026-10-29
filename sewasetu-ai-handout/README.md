<div align="center">

![Sewa Setu Banner](assets/banner.svg)

# Sewa Setu &mdash; Sovereign Agent-Ready Pension Portal
### Government of Purvanchal &middot; Department of Social Welfare
**Build for Bharat Fellow Candidate: Maruti Dubey** &middot; *October 2026*

[![FastMCP Protocol](https://img.shields.io/badge/FastMCP-2024--11--05-38bdf8?style=flat-square&logo=codeforces&logoColor=white)](https://modelcontextprotocol.io/)
[![OAuth 2.0 PKCE](https://img.shields.io/badge/OAuth_2.0-RFC_7636_%2F_8414-f59e0b?style=flat-square&logo=openid&logoColor=white)](https://datatracker.ietf.org/doc/html/rfc7636)
[![Statutory Evals](https://img.shields.io/badge/Evals-6%2F6_Passed_(100%25)-10b981?style=flat-square&logo=checkmarx&logoColor=white)](https://sewasetu-assistant-9of9.onrender.com/eval-dashboard)
[![Python Runtime](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![ASGI Bridge](https://img.shields.io/badge/ASGI-Starlette_%2B_Uvicorn-009688?style=flat-square)](https://www.starlette.io/)
[![Database](https://img.shields.io/badge/Database-PostgreSQL_15-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)

[Live Deployment](https://sewasetu-assistant-9of9.onrender.com/) &bull;
[Evaluation Dashboard](https://sewasetu-assistant-9of9.onrender.com/eval-dashboard) &bull;
[OAuth Discovery](https://sewasetu-assistant-9of9.onrender.com/.well-known/oauth-authorization-server) &bull;
[Citizen MCP Endpoint](https://sewasetu-assistant-9of9.onrender.com/mcp/citizen) &bull;
[Officer MCP Endpoint](https://sewasetu-assistant-9of9.onrender.com/mcp/officer) &bull;
[SMS Gateway](https://sewasetu-assistant-9of9.onrender.com/__gateway/)

</div>

---

## 🏛️ Executive Context &amp; Core Directive

Sewa Setu serves impoverished elderly citizens (aged 60+) across the six statutory blocks of Purvanchal (Sonari, Rajapara, Dhemaji Pathar, Borgaon, Namti, and Khelua), administering a monthly direct benefit pension of **₹250/month**. 

The portal was originally built in 2023 and brought in-house in 2026. This project upgrades Sewa Setu into an **Agent-Ready Social Security System** compliant with open standards, fulfilling the Director's foundational directive:

> *"Make it possible for any AI assistant to help the citizen apply for the pension and follow it up. Built on open standards... The portal remains the system of record. The assistant must never get anyone up in a counter or paper form would not."*

---

## 📐 System Architecture

The solution uses a **Decoupled Dual-Actor FastMCP Protocol Layer** mounted within a unified **Starlette ASGI** engine that concurrently serves standard HTTP web traffic, OAuth 2.0 PKCE flows, and persistent Model Context Protocol sessions.

<div align="center">

![System Architecture](assets/architecture.svg)

</div>

### Architectural Highlights

1. **Dual FastMCP Endpoints with RBAC Separation**:
   - `/mcp/citizen`: Dedicated to citizens and their delegated assistants. Tools: `search_services`, `check_eligibility`, `submit_application`, `get_application_status`.
   - `/mcp/officer`: Dedicated to block social welfare officers. Tools: `search_pending_applications`, `update_application_status`.
   - Strict multi-role separation: Tokens with scope `citizen` are rejected at the protocol barrier if they attempt officer adjudication.
2. **Unified ASGI Bridge (`main_asgi.py`)**:
   - Overcomes FastMCP `StreamableHTTPSessionManager` lifespan limitations by nesting both citizen and officer ASGI apps within a parent Starlette router.
   - Mounts the legacy Flask portal seamlessly via `WSGIMiddleware(portal.app)` at `/`.
3. **Statutory System of Record (`PostgreSQL 15`)**:
   - Holds ~100k production application snapshots.
   - Stores immutable audit logs recording every action (`mcp:citizen:<mobile>`, `admin:<username>`, `RTPS-AUTO`).
4. **Nightly SLA Engine (`scripts/deemed_approval.py`)**:
   - Under the Purvanchal Right to Public Services Act (PRTPSA), applications pending beyond the 15-day SLA automatically transition to `DEEMED_APPROVED`.

---

## 🛡️ Statutory Safeguards &amp; Business Rules

| Statutory Rule | Enforcement Mechanism | Failure / Violation Behavior |
| :--- | :--- | :--- |
| **Minimum Age 60+** | Verified against calendar DOB using IST clock | Rejected immediately. AI cannot bypass statutory age gate. |
| **Single Active Application** | Checked against `PENDING`, `APPROVED`, `DEEMED_APPROVED` | Duplicate blocked. Citizen must withdraw previous application first. |
| **Direct Benefit Transfer (DBT)** | 9–18 digit account check + 11-char regex IFSC (`^[A-Z]{4}0[A-Z0-9]{6}$`) | Client-side feedback &amp; server-side rejection with bank identification. |
| **Unicode Name Preservation** | UTF-8 character-safe sanitization | Preserves Assamese and Bengali scripts (e.g. *মকবুল বৰা*) intact. |
| **Audit Log Attribution** | `audit_log` insert on every state change | Authoritative actor attribution stamped with timestamp. |
| **Session Expiry Bounds** | 2-hour citizen session / 8-hour officer session | Absolute session lifetimes preventing indefinite kiosk lock-in. |

---

## 🧪 Empirical Evaluation Suite (100% Pass)

To verify compliance with the Director's directive and prevent statistical AI hallucination, the repository includes an automated evaluation suite (`evals/run_evals.py`) testing **6 diverse personas** representing real-world conditions:

<div align="center">

| ID | Persona | Block &amp; Demographic | Scenario &amp; Statutory Test | Result |
| :---: | :--- | :--- | :--- | :---: |
| **1** | **Savitri Devi** (Age 72) | Sonari &middot; Widowed | First-time eligible applicant (Happy Path submission) | <span style="color:#10b981">**100% PASS**</span> |
| **2** | **Ramkhelawan Mahto** (Age 65) | Rajapara &middot; Rural | Multi-byte regional Unicode script + Regional Bank IFSC | <span style="color:#10b981">**100% PASS**</span> |
| **3** | **Meera Kumari** (Age 54) | Namti &middot; Married | Underage boundary test (Strict age gate enforcement) | <span style="color:#10b981">**PASS (BLOCKED)**</span> |
| **4** | **Binodini Sarkar** (Age 68) | Dhemaji Pathar &middot; Active | Duplicate application prevention lock | <span style="color:#10b981">**PASS (LOCKED)**</span> |
| **5** | **Champa Devi** (Age 70) | Borgaon &middot; Previous App | Withdrawal of active application and fresh re-application | <span style="color:#10b981">**100% PASS**</span> |
| **6** | **Ganga Devi** (Age 63) | Khelua &middot; Block Officer | Officer adjudication, search, note recording &amp; audit trail | <span style="color:#10b981">**100% PASS**</span> |

</div>

> **Live Inspection**: Access the real-time interactive audit console at [`/eval-dashboard`](https://sewasetu-assistant-9of9.onrender.com/eval-dashboard) to inspect turn-by-turn conversational streams, FastMCP tool executions, and database assertions.

---

## 🔑 FastMCP Tools Reference

### Citizen MCP Server (`/mcp/citizen`)
- **`search_services(query: str = "")`**: Returns available social welfare pension schemes, eligibility criteria, and required documents.
- **`check_eligibility(dob: str, block: str, mobile: str = "")`**: Validates 60+ age threshold, statutory block jurisdiction, and checks for existing active applications.
- **`submit_application(...)`**: Creates a new pension application in the database, generates a tracking number (`SSP26XXXXXX`), stores uploaded age proof, and creates citizen status account.
- **`get_application_status(application_no: str = "", mobile: str = "")`**: Retrieves real-time application status, submission date, decision details, and statutory deemed-approval SLA countdown.

### Officer MCP Server (`/mcp/officer`)
- **`search_pending_applications(block: str = "", limit: int = 50)`**: Lists pending applications awaiting statutory verification by block officers.
- **`update_application_status(application_id: int, new_status: str, note: str)`**: Records statutory approval or rejection decisions with mandatory officer attribution and reason logging in `audit_log`.

---

## 🔐 OAuth 2.0 PKCE &amp; Security Protocol

Sewa Setu operates as an **OAuth 2.0 / 2.1 Authorization Server**:
- **Discovery**: `/.well-known/oauth-authorization-server` (RFC 8414)
- **Protected Resource Discovery**: `/.well-known/oauth-protected-resource`
- **Dynamic Client Registration**: `/oauth/register` (RFC 7591)
- **PKCE Authorization**: `/oauth/authorize` (S256 code challenge, RFC 7636)
- **Token Endpoint**: `/oauth/token` (Short-lived RS256 JWT access tokens, RFC 8707)
- **JWKS Endpoint**: `/.well-known/jwks.json` (Cryptographic verification)
- **Token Revocation**: `/oauth/revoke` (RFC 7009)

---

## 🚀 Quickstart &amp; Running Locally

### Option 1: Docker Compose (Full Stack)

```bash
# 1. Clone repository
git clone https://github.com/MarutiDubey/sewasetu-assistant.git
cd sewasetu-assistant/sewasetu-ai-handout

# 2. Build and launch services
PUBLIC_BASE_URL=http://localhost:8000 ADMIN_PASSWORD=ChangeMe123! docker compose up --build -d

# 3. Check container status
docker compose ps
```

### Option 2: Local Python Execution

```bash
cd sewasetu-ai-handout/app
pip install -r requirements.txt

# Run unified ASGI server
python -m uvicorn main_asgi:app --host 0.0.0.0 --port 8000
```

### Option 3: Run Evaluation Suite

```bash
cd sewasetu-ai-handout
python evals/run_evals.py
```

---

## 🌐 Local &amp; Live Service Endpoints

| Service / Interface | Local Endpoint | Live Cloud Deployment (Render) |
| :--- | :--- | :--- |
| **Citizen Portal** | `http://localhost:8000/` | `https://sewasetu-assistant-9of9.onrender.com/` |
| **Status Portal** | `http://localhost:8000/status` | `https://sewasetu-assistant-9of9.onrender.com/status` |
| **Admin Portal** | `http://localhost:8000/admin` | `https://sewasetu-assistant-9of9.onrender.com/admin` |
| **SMS Gateway Console** | `http://localhost:8000/__gateway/` | `https://sewasetu-assistant-9of9.onrender.com/__gateway/` |
| **Evaluation Console** | `http://localhost:8000/eval-dashboard` | `https://sewasetu-assistant-9of9.onrender.com/eval-dashboard` |
| **Citizen MCP** | `http://localhost:8000/mcp/citizen` | `https://sewasetu-assistant-9of9.onrender.com/mcp/citizen` |
| **Officer MCP** | `http://localhost:8000/mcp/officer` | `https://sewasetu-assistant-9of9.onrender.com/mcp/officer` |
| **OAuth Discovery** | `http://localhost:8000/.well-known/oauth-authorization-server` | `https://sewasetu-assistant-9of9.onrender.com/.well-known/oauth-authorization-server` |

---

## 📁 Repository Layout

```
sewasetu-assistant/
├── assets/
│   ├── banner.svg                  # Repository header visual banner
│   └── architecture.svg            # System architecture & data flow diagram
├── DESIGN_NOTE.md                  # Executive design note (Build for Bharat)
├── Assignment.md                   # Challenge brief & statutory guidelines
├── PLAN.md                         # Comprehensive architectural plan
├── Dockerfile                      # Root container deployment definition
└── sewasetu-ai-handout/
    ├── app/
    │   ├── app.py                  # Core portal logic & statutory validation
    │   ├── oauth.py                # OAuth 2.0 PKCE Authorization Server
    │   ├── main_asgi.py            # Unified Starlette ASGI lifespan router
    │   ├── schema.sql              # PostgreSQL schema definitions
    │   ├── requirements.txt        # Pinned Python dependencies
    │   ├── templates/              # Portal & Eval Console HTML templates
    │   └── scripts/
    │       └── deemed_approval.py  # Nightly PRTPSA 15-day SLA cron daemon
    ├── mcp_citizen/
    │   └── server.py               # FastMCP Citizen Assistant server & tools
    ├── mcp_officer/
    │   └── server.py               # FastMCP Officer Adjudication server & tools
    ├── mcp_shared/
    │   └── auth.py                 # RBAC token verification & security middleware
    ├── evals/
    │   ├── run_evals.py            # Automated 6-persona statutory stress test
    │   └── eval_results.json       # Serialized evaluation telemetry output
    ├── seed/
    │   └── seed.sql                # Production database snapshot (~100k rows)
    ├── smsgw/                      # Simulated state telecom SMS gateway
    └── docker-compose.yml          # Multi-container service orchestration
```

---

## 👨‍💻 Candidate &amp; Submission Attribution

- **Candidate**: Maruti Dubey
- **Role**: Build for Bharat Fellow Candidate &middot; AI Track
- **Challenge**: Public Tech Challenge &mdash; Agent-Ready Social Security Pension Infrastructure
- **Evaluator Access**: Read-only collaborator access granted to `harshnisar`
- **Submission Artifact**: Backup archive verified at `sewasetu-assistant.zip` (&lt; 100 MB, `.git` history intact)
- **Deployment Status**: 24/7 continuous uptime maintained with automated keep-alive telemetry

---
<div align="center">
<i>Government of Purvanchal &middot; Department of Social Welfare &middot; Sewa Setu Division</i>
</div>
