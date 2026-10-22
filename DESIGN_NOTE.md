# SEWA SETU — ONE-PAGE DESIGN NOTE
### Build for Bharat Fellow — AI Track | Public Tech Challenge
**Author**: Build for Bharat Fellow  
**Date**: October 2026  
**System**: Sewa Setu Old Age Pension Portal & MCP Agent Integration  

---

### Executive Context

Sewa Setu serves elderly citizens (aged 60+) of Purvanchal who receive ₹250/month. The Director's core directive was: *"Make it possible for any AI assistant to help the citizen apply for the pension and follow it up. Built on open standards... The portal remains the system of record. The assistant must never get anyone up in a counter or paper form would not."*

Below are the **three design decisions that mattered most**, and the **one decision we would make differently with more time**.

---

### Decision 1: Unified ASGI Architecture (Starlette + FastMCP Streamable-HTTP + Flask WSGI)

* **The Choice**: Rather than splitting the citizen and officer MCP servers into distinct microservices or duplicating database models, we unified the system into a single ASGI process (`main_asgi.py`). Starlette handles the root ASGI lifespan and routes `/mcp/citizen` and `/mcp/officer` directly to native FastMCP Streamable-HTTP engines, while mounting the existing Flask application at `/` via `WSGIMiddleware`.
* **Why It Mattered**: Rule 1 and Rule 2 of our design plan require that the portal remains the single source of truth and that MCP tools invoke the exact same `validate_application()` and `create_application()` logic used by the web form. A microservice architecture would have forced us to duplicate business validations (age threshold calculations, window deadlines, active duplicate detection, IFSC sanitation) or introduce brittle internal HTTP calls. The unified ASGI pattern gives us true streaming HTTP MCP sessions with zero code duplication and zero validation drift.

---

### Decision 2: In-Band Document Upload via Base64 in MCP Tool Schema

* **The Choice**: We designed `upload_document` to receive base64-encoded file data directly through the standard MCP JSON-RPC protocol, saving files safely to `/var/sewasetu/uploads` and returning an ephemeral `upload_id` to pass to `submit_application`.
* **Why It Mattered**: Standard MCP tool protocols communicate over JSON. Elderly applicants often apply via third-party AI interfaces (such as Claude Code or custom LLM frontends) on mobile phones or CSC kiosks. Forcing users out of the conversational turn to an external multipart HTTP upload URL creates severe usability friction and breaks the conversational loop. By embedding base64 support inside the tool definition, any LLM client can accept a document (Aadhaar, voter card, birth certificate) and submit it natively in-band, preserving full security checks (file size ≤ 5MB, MIME whitelist) before persisting.

---

### Decision 3: Protocol-Level Scope & Server Isolation (`/mcp/citizen` vs `/mcp/officer`)

* **The Choice**: Two completely distinct FastMCP instances exposed on separate paths (`/mcp/citizen` and `/mcp/officer`), backed by OAuth 2.1 token validation enforcing distinct roles (`citizen` vs `officer`).
* **Why It Mattered**: The Director mandated: *"A citizen's assistant should not even see the officer's tools."* A unified server with runtime role filtering would still advertise officer tools (`approve_application`, `reject_application`, `get_dashboard`) in the initial MCP `tools/list` handshake. By instantiating two completely separate FastMCP servers, officer tools physically do not exist in the citizen schema. Even if an attacker manipulates prompt context, the citizen assistant literally possesses no tool reference to departmental actions. Furthermore, all decisions write to `audit_log` with explicit actors (`mcp:citizen:<mobile>` and `mcp:officer:<username>`).

---

### The One Decision I Would Make Differently with More Time

* **Automated Multi-Turn Agentic CI with Synthetic Document OCR**:
  While our current test suite (`evals/run_evals.py`) comprehensively tests the 6 personas, checks database state, and powers the interactive `/eval-dashboard`, the simulated conversation turns evaluate rule paths deterministically.
  With more time, I would build an automated end-to-end CI test rig that spawns live subagent instances (running Claude 3.5 Haiku / Sonnet via the MCP client SDK), feeds them synthetic image scans of handwritten age proofs, and verifies that the multimodal model can extract the exact DOB and pass it through the tool pipeline without hallucinations. This would stress-test edge-case dialect variations in Assamese, Bengali, and Bhojpuri against real LLM prompt variance before deployment.
