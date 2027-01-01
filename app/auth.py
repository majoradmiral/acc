"""Simulation-only local identities for the prototype workbench."""
from __future__ import annotations

from dataclasses import dataclass
import secrets
import time
from typing import Protocol

from app.domain.state_machine import Role


@dataclass(frozen=True)
class Principal:
    subject: str
    role: Role


class IdentityProvider(Protocol):
    def authenticate(self, token: str) -> Principal | None:
        """Resolve a bearer token into a trusted principal."""
        ...


class DemoIdentityProvider:
    """Issue expiring, in-memory sessions for explicitly selectable demo roles."""

    def __init__(self, lifetime_seconds: int = 8 * 60 * 60) -> None:
        self._lifetime_seconds = lifetime_seconds
        self._sessions: dict[str, tuple[Principal, float]] = {}

    @property
    def lifetime_seconds(self) -> int:
        return self._lifetime_seconds

    def create_session(self, role: Role) -> tuple[str, Principal]:
        now = time.monotonic()
        self._sessions = {
            token: session
            for token, session in self._sessions.items()
            if session[1] > now
        }
        principal = Principal(subject=f"demo:{role.value.lower()}", role=role)
        token = secrets.token_urlsafe(32)
        self._sessions[token] = (principal, now + self._lifetime_seconds)
        return token, principal

    def authenticate(self, token: str) -> Principal | None:
        session = self._sessions.get(token)
        if session is None:
            return None
        principal, expires_at = session
        if time.monotonic() >= expires_at:
            del self._sessions[token]
            return None
        return principal


demo_identity_provider = DemoIdentityProvider()
identity_provider: IdentityProvider = demo_identity_provider
