#!/usr/bin/env bash
# Writes a one-module Python library with a bare README into the run's working directory.
set -euo pipefail

mkdir -p src

cat > README.md <<'FIXTURE'
# tokenly

Signs and verifies short-lived tokens. Python 3.11 or later, no dependency.
FIXTURE

cat > src/tokenly.py <<'FIXTURE'
"""Signs and verifies short-lived tokens."""

import hashlib
import hmac
import time


def sign(subject: str, key: bytes, ttl: int = 300) -> str:
    """Return a token for the subject, valid for ttl seconds."""
    payload = f"{subject}.{int(time.time()) + ttl}"
    return f"{payload}.{hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()}"


def verify(token: str, key: bytes) -> str:
    """Return the subject of a valid token; raise ValueError otherwise."""
    payload, _, signature = token.rpartition(".")
    expected = hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        raise ValueError("bad signature")
    subject, _, expiry = payload.rpartition(".")
    if int(expiry) < time.time():
        raise ValueError("expired")
    return subject
FIXTURE
