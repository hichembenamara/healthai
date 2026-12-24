"""Tests de caractérisation de l'authentification (JWT).

Objectif : verrouiller le comportement AVANT/APRÈS la migration du JWT maison
vers PyJWT, et prouver qu'un token déjà émis par l'ancienne implémentation
reste décodable (compatibilité ascendante). Ces tests ne touchent pas la base.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.core.config import get_settings
from app.core.errors import ApiError
from app.core.security import create_token, decode_token


def _legacy_token(payload: dict) -> str:
    """Reproduit l'ancienne implémentation maison (HS256) pour tester la compat."""
    settings = get_settings()

    def b64(raw: bytes) -> str:
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    header = {"alg": settings.jwt_algorithm, "typ": "JWT"}
    signing_input = (
        b64(json.dumps(header, separators=(",", ":")).encode("utf-8"))
        + "."
        + b64(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    )
    signature = hmac.new(
        settings.jwt_secret_key.encode("utf-8"),
        signing_input.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{signing_input}.{b64(signature)}"


def test_round_trip_preserves_subject_and_role():
    token = create_token("42", "access", timedelta(minutes=5), {"role": "ADMIN"})
    payload = decode_token(token, "access")
    assert payload["sub"] == "42"
    assert payload["role"] == "ADMIN"
    assert payload["type"] == "access"


def test_expired_token_is_rejected():
    token = create_token("1", "access", timedelta(minutes=-5))
    with pytest.raises(ApiError) as exc:
        decode_token(token, "access")
    assert exc.value.status_code == 401


def test_wrong_token_type_is_rejected():
    token = create_token("1", "access", timedelta(minutes=5))
    with pytest.raises(ApiError) as exc:
        decode_token(token, "refresh")
    assert exc.value.status_code == 401


def test_tampered_signature_is_rejected():
    token = create_token("1", "access", timedelta(minutes=5))
    head, payload, sig = token.split(".")
    tampered = f"{head}.{payload}.{sig[:-2]}xx"
    with pytest.raises(ApiError) as exc:
        decode_token(tampered, "access")
    assert exc.value.status_code == 401


def test_missing_exp_claim_is_rejected():
    token = _legacy_token({"sub": "1", "type": "access"})  # pas d'exp
    with pytest.raises(ApiError) as exc:
        decode_token(token, "access")
    assert exc.value.status_code == 401


def test_legacy_token_still_decodes():
    """Un token émis par l'ancienne implémentation maison reste valide sous PyJWT."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "7",
        "type": "access",
        "role": "UTILISATEUR",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
    }
    legacy = _legacy_token(payload)
    decoded = decode_token(legacy, "access")
    assert decoded["sub"] == "7"
    assert decoded["role"] == "UTILISATEUR"
