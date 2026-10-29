# -*- coding: utf-8 -*-
"""
Sewa Setu — Unified ASGI Application
Model Context Protocol (MCP) + Flask Portal
"""

import os
import sys
from contextlib import asynccontextmanager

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
from starlette.responses import PlainTextResponse

from mcp_citizen.server import mcp as citizen_mcp
from mcp_officer.server import mcp as officer_mcp
import app as portal

citizen_asgi_app = citizen_mcp.http_app(path="/mcp/citizen")
officer_asgi_app = officer_mcp.http_app(path="/mcp/officer")

citizen_handler = citizen_asgi_app.routes[0].endpoint
officer_handler = officer_asgi_app.routes[0].endpoint

async def ping(request):
    return PlainTextResponse("OK", status_code=200)

@asynccontextmanager
async def lifespan(app):
    async with citizen_asgi_app.lifespan(citizen_asgi_app):
        async with officer_asgi_app.lifespan(officer_asgi_app):
            yield

routes = [
    Route("/ping", endpoint=ping, methods=["GET", "HEAD"]),
    Route("/healthz", endpoint=ping, methods=["GET", "HEAD"]),
    Route("/mcp/citizen", endpoint=citizen_handler, methods=["GET", "POST", "DELETE", "OPTIONS"]),
    Route("/mcp/citizen/", endpoint=citizen_handler, methods=["GET", "POST", "DELETE", "OPTIONS"]),
    Route("/mcp/officer", endpoint=officer_handler, methods=["GET", "POST", "DELETE", "OPTIONS"]),
    Route("/mcp/officer/", endpoint=officer_handler, methods=["GET", "POST", "DELETE", "OPTIONS"]),
    Mount("/", WSGIMiddleware(portal.app)),
]

app = Starlette(
    routes=routes,
    lifespan=lifespan,
)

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
