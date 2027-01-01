"""Mock local integration adapters emitting structured outbox events."""
from __future__ import annotations

from sqlite3 import Connection

from app.db import enqueue_outbox


class BaseAdapter:
    name = "BaseAdapter"

    def __init__(self, connection: Connection):
        self.connection = connection

    def emit(self, case_id: str, event_type: str, payload: dict) -> int:
        return enqueue_outbox(self.connection, case_id, self.name, event_type, payload)

    def deliver(self, *, event_id: int, event_type: str, payload: dict) -> None:
        """Acknowledge locally in the prototype; no external agency is contacted.

        Production adapters must override this with idempotent delivery using
        ``event_id`` as the receiver's idempotency key.
        """


class ECitizenAdapter(BaseAdapter):
    name = "ECitizenAdapter"


class OAGRegistryAdapter(BaseAdapter):
    name = "OAGRegistryAdapter"


class LSKAdvocatesRollAdapter(BaseAdapter):
    name = "LSKAdvocatesRollAdapter"


class JudiciaryCTSAdapter(BaseAdapter):
    name = "JudiciaryCTSAdapter"
