# -*- coding: utf-8 -*-
"""
Shared OAuth 2.1 token verification for Sewa Setu MCP servers.

Both the Citizen MCP and Officer MCP use this module to verify Bearer tokens
issued by the portal's OAuth server. Tokens are RS256 JWTs; public keys are
fetched from the portal's JWKS endpoint and cached.

Usage:
    from mcp_shared.auth import require_citizen_token, require_officer_token

    claims = require_citizen_token(request_headers)
    mobile = claims["mobile"]   # extracted from sub claim "citizen:<mobile>"
"""

import os
import time
import threading
import logging

import jwt
import requests as http
from jwt.algorithms import RSAAlgorithm

logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------
# JWKS cache — fetched once, refreshed every 10 minutes
# -----------------------------------------------------------------------

_JWKS_LOCK = threading.Lock()
_JWKS_CACHE: dict = {}          # kid -> public key object
_JWKS_FETCHED_AT: float = 0.0
_JWKS_TTL = 600                 # seconds

ISSUER = os.environ.get("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")


def _fetch_jwks() -> None:
    """Fetch JWKS from the portal and repopulate _JWKS_CACHE."""
    global _JWKS_FETCHED_AT
    url = ISSUER + "/.well-known/jwks.json"
    try:
        resp = http.get(url, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        new_cache = {}
        for jwk in data.get("keys", []):
            kid = jwk["kid"]
            pub = RSAAlgorithm.from_jwk(jwk)
            new_cache[kid] = pub
        with _JWKS_LOCK:
            _JWKS_CACHE.clear()
            _JWKS_CACHE.update(new_cache)
            _JWKS_FETCHED_AT = time.time()
        logger.info("JWKS refreshed — %d key(s)", len(new_cache))
    except Exception as exc:
        logger.error("Failed to fetch JWKS from %s: %s", url, exc)


def _get_public_key(kid: str):
    """Return the RSA public key for `kid`, refreshing JWKS if needed."""
    now = time.time()
    if now - _JWKS_FETCHED_AT > _JWKS_TTL or kid not in _JWKS_CACHE:
        _fetch_jwks()
    with _JWKS_LOCK:
        return _JWKS_CACHE.get(kid)


# -----------------------------------------------------------------------
# Token verification
# -----------------------------------------------------------------------

class AuthError(Exception):
    """Raised when a token is missing, expired, or has wrong scope/role."""
    def __init__(self, message: str, status_code: int = 401):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def _decode_token(token: str, audience: str) -> dict:
    """
    Decode and verify an RS256 JWT from the portal.

    Raises AuthError on any problem.
    Returns the full claims dict on success.
    """
    # Peek at the header to find kid without full verification
    try:
        header = jwt.get_unverified_header(token)
    except jwt.DecodeError as exc:
        raise AuthError("Malformed token: %s" % exc)

    kid = header.get("kid")
    if not kid:
        raise AuthError("Token has no kid header")

    public_key = _get_public_key(kid)
    if public_key is None:
        raise AuthError("Unknown signing key kid=%s" % kid)

    try:
        claims = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=audience,
            issuer=ISSUER,
            options={"require": ["exp", "iat", "sub", "scope", "role"]},
        )
    except jwt.ExpiredSignatureError:
        raise AuthError("Token has expired — please sign in again")
    except jwt.InvalidAudienceError:
        raise AuthError("Token audience mismatch")
    except jwt.InvalidIssuerError:
        raise AuthError("Token issuer mismatch")
    except jwt.PyJWTError as exc:
        raise AuthError("Token verification failed: %s" % exc)

    return claims


def verify_citizen_token(token: str, mcp_url: str) -> dict:
    """
    Verify a citizen Bearer token.

    Returns extended claims dict with convenience key `mobile`.
    Raises AuthError if invalid or wrong scope.
    """
    claims = _decode_token(token, audience=mcp_url)
    scope = claims.get("scope", "")
    if "citizen" not in scope.split():
        raise AuthError("Token scope '%s' does not include 'citizen'" % scope, 403)
    if claims.get("role") != "citizen":
        raise AuthError("Token role is not 'citizen'", 403)

    # sub is "citizen:<mobile>"
    sub = claims.get("sub", "")
    if not sub.startswith("citizen:"):
        raise AuthError("Unexpected subject format: %s" % sub, 403)
    claims["mobile"] = sub.split(":", 1)[1]
    return claims


def verify_officer_token(token: str, mcp_url: str) -> dict:
    """
    Verify an officer Bearer token (OAuth session or program token).

    Returns extended claims dict with convenience key `username`.
    Raises AuthError if invalid or wrong scope/role.
    """
    claims = _decode_token(token, audience=mcp_url)
    scope = claims.get("scope", "")
    role = claims.get("role", "")

    if role != "officer":
        raise AuthError("Token role '%s' is not 'officer'" % role, 403)
    if "officer" not in scope.split():
        raise AuthError("Token scope '%s' does not include 'officer'" % scope, 403)

    # sub is "officer:<username>" for session tokens, or username for program tokens
    sub = claims.get("sub", "")
    if sub.startswith("officer:"):
        claims["username"] = sub.split(":", 1)[1]
    else:
        claims["username"] = sub
    return claims


def extract_bearer_token(authorization_header: str | None) -> str:
    """
    Extract Bearer token string from 'Authorization: Bearer <token>' header.
    Raises AuthError if missing or malformed.
    """
    if not authorization_header:
        raise AuthError("Missing Authorization header")
    parts = authorization_header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthError("Authorization header must be 'Bearer <token>'")
    return parts[1]
