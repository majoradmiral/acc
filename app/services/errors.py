"""Shared service errors translated to HTTP responses by the API layer."""
from __future__ import annotations


class ServiceError(Exception):
    """An expected failure carrying an HTTP status code and public detail."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
