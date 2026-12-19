"""Passwort-Policy (customised): nur Mindestlänge 12 Zeichen. Die
Klassen-Helfer werden weiter einzeln getestet, aber nicht mehr erzwungen.
Greift auf jedem „neuen" Passwort (Setup, Self-Change,
Admin-Create, Admin-Reset) — Login-Passwort bleibt absichtlich ungeprüft,
damit das Backend keinen Hinweis leakt, was am Input formal falsch war."""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pydantic_core import PydanticCustomError

from app import schemas

from .conftest import TEST_PASSWORD

# ── Reine Validator-Funktion ──────────────────────────────────────────────


@pytest.mark.parametrize(
    "value",
    [
        "Valid-password-2026",  # Standard-Happy-Case
        "MixedCase123!",  # genau die vier Klassen
        "Pässwörter-für-2026",  # Umlaute zählen als Buchstaben, ß auch
        "AaaaaaaaaaaaaaaA1!",  # exakt 12+ inkl. doppelter Buchstabenklassen
    ],
)
def test_validate_password_complexity_accepts_valid(value):
    assert schemas.validate_password_complexity(value) == value


@pytest.mark.parametrize(
    "value, missing",
    [
        ("nur-kleinbuchstaben-1!", "upper"),
        ("NUR-GROSSBUCHSTABEN-1!", "lower"),
        ("Ohne-Zahl-Wirklich!", "digit"),
        ("OhneSonderzeichen1234", "special"),
    ],
)
def test_validate_password_complexity_rejects_missing_class(value, missing):
    # Stable machine code + missing-class codes in context (no German prose),
    # so the frontend can translate the 422.
    with pytest.raises(PydanticCustomError) as exc:
        schemas.validate_password_complexity(value)
    assert exc.value.type == "password_complexity"
    assert missing in str(exc.value)


def test_validate_password_complexity_lists_all_missing_classes():
    """Wenn mehrere Klassen fehlen, nennt der Kontext alle Klassen-Codes —
    das Frontend kann daraus die passende Meldung bauen."""
    with pytest.raises(PydanticCustomError) as exc:
        schemas.validate_password_complexity("abcdefghijkl")
    msg = str(exc.value)
    assert "upper" in msg
    assert "digit" in msg
    assert "special" in msg


# ── Schema-Integration: NewPassword (customised policy: length only) ─────


@pytest.mark.parametrize(
    "value", ["abcdefghijkl", "nur-kleinbuchstaben", "123456789012", "simple-password"]
)
def test_setup_request_accepts_any_password_of_min_length(value):
    req = schemas.SetupRequest(username="ok", password=value)
    assert req.password == value


def test_setup_request_rejects_password_too_short_with_clear_error():
    with pytest.raises(ValidationError) as exc:
        schemas.SetupRequest(username="ok", password="Ab1!xyz-abc")
    assert "12" in str(exc.value) or "short" in str(exc.value).lower()


def test_change_password_request_only_checks_length():
    req = schemas.ChangePasswordRequest(
        current_password=TEST_PASSWORD, new_password="simple-password"
    )
    assert req.new_password == "simple-password"
    with pytest.raises(ValidationError):
        schemas.ChangePasswordRequest(
            current_password=TEST_PASSWORD, new_password="short"
        )


def test_admin_user_create_only_checks_length():
    assert (
        schemas.AdminUserCreate(username="newone", password="simple-password").password
        == "simple-password"
    )
    with pytest.raises(ValidationError):
        schemas.AdminUserCreate(username="newone", password="12345678901")


def test_admin_password_reset_only_checks_length():
    reset = schemas.AdminPasswordReset(new_password="simple-password")
    assert reset.new_password == "simple-password"
    with pytest.raises(ValidationError):
        schemas.AdminPasswordReset(new_password="12345678901")


def test_password_max_length_still_enforced():
    with pytest.raises(ValidationError):
        schemas.SetupRequest(
            username="ok", password="a" * (schemas.MAX_PASSWORD_LENGTH + 1)
        )


# ── HTTP-Endpoint sieht das auch ──────────────────────────────────────────


def test_setup_endpoint_returns_422_on_short_password(app, db_session):
    """The Pydantic validator rejects too-short passwords on the wire."""
    from app import models

    # Setup-Modus aktivieren — alle User löschen.
    db_session.query(models.User).delete()
    db_session.commit()

    fresh = TestClient(app)
    res = fresh.post(
        "/api/auth/setup",
        json={
            "username": f"admin-{uuid.uuid4().hex[:8]}",
            "password": "abc",
        },
    )
    assert res.status_code == 422
