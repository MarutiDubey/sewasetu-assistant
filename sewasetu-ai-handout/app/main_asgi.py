# -*- coding: utf-8 -*-
"""
Sewa Setu — Unified ASGI Application
Model Context Protocol (MCP) + Flask Portal

Serves:
  - /mcp/citizen     -> Streamable HTTP MCP Server for Citizens (FastMCP)
  - /mcp/citizen/    -> Streamable HTTP MCP Server for Citizens
  - /mcp/officer     -> Streamable HTTP MCP Server for Officers (FastMCP)
  - /mcp/officer/    -> Streamable HTTP MCP Server for Officers
  - /eval-dashboard  -> Eval Dashboard (Flask)
  - /*               -> Portal Web UI, Admin Dashboard, OAuth 2.1 Server (Flask WSGI)

PLAN.md Rule 3: Strict scope separation — citizen and officer servers are isolated.
"""

import os
import sys
from contextlib import asynccontextmanager

# Ensure paths
_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_CURRENT_DIR)

for p in [_CURRENT_DIR, _PARENT_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

for pkg in ["mcp_citizen", "mcp_officer", "mcp_shared"]:
    for base in [_CURRENT_DIR, _PARENT_DIR]:
        pkg_path = os.path.join(base, pkg)
        if os.path.isdir(pkg_path) and pkg_path not in sys.path:
            sys.path.insert(0, pkg_path)

from starlette.applications import Starlette
from starlette.middleware.wsgi import WSGIMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.routing import Route, Mount

from mcp_citizen.server import mcp as citizen_mcp
from mcp_officer.server import mcp as officer_mcp
import app as portal

# FastMCP Starlette apps configured with their respective base paths
citizen_asgi_app = citizen_mcp.http_app(path="/mcp/citizen")
officer_asgi_app = officer_mcp.http_app(path="/mcp/officer")

citizen_handler = citizen_asgi_app.routes[0].endpoint
officer_handler = officer_asgi_app.routes[0].endpoint

@asynccontextmanager
async def lifespan(app):
    """Run FastMCP StreamableHTTP session managers for both servers."""
    async with citizen_asgi_app.lifespan(citizen_asgi_app):
        async with officer_asgi_app.lifespan(officer_asgi_app):
            yield

# Combine into root Starlette application
routes = [
    # Citizen MCP endpoints (with and without trailing slash)
    Route("/mcp/citizen", endpoint=citizen_handler, methods=["GET", "POST", "DELETE", "OPTIONS"]),
    Route("/mcp/citizen/", endpoint=citizen_handler, methods=["GET", "POST", "DELETE", "OPTIONS"]),
    
    # Officer MCP endpoints (with and without trailing slash)
    Route("/mcp/officer", endpoint=officer_handler, methods=["GET", "POST", "DELETE", "OPTIONS"]),
    Route("/mcp/officer/", endpoint=officer_handler, methods=["GET", "POST", "DELETE", "OPTIONS"]),
    
    # All portal pages, admin dashboard, OAuth server, SMS gateway proxy, and eval-dashboard
    Mount("/", WSGIMiddleware(portal.app)),
]

app = Starlette(
    routes=routes,
    lifespan=lifespan,
)

# Allow CORS for external AI agents/tools
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["mcp-session-id", "content-type"],
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main_asgi:app", host="0.0.0.0", port=8000, reload=False)
