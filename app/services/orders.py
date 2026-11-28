"""Direct-order validation and persistence orchestration."""
from __future__ import annotations

import sqlite3

from app.db import add_order, load_case, orders_for_case, transaction
from app.domain.complaints import (
    COMPENSATION_LIMIT,
    Order,
    OrderValidationError,
    utc_now,
)
from app.services.errors import ServiceError


def issue_order(
    connection: sqlite3.Connection,
    case_id: str,
    *,
    order_type,
    rationale: str,
    issued_by: str,
    actor_role,
    amount,
) -> dict:
    with transaction(connection):
        if load_case(connection, case_id) is None:
            raise ServiceError(404, "case not found")
        order = Order(
            case_id=case_id,
            order_type=order_type,
            rationale=rationale,
            issued_by=issued_by,
            amount=amount,
            issued_at=utc_now(),
        )
        try:
            order.validate(actor_role)
        except OrderValidationError as exc:
            raise ServiceError(400, str(exc)) from exc
        order_id = add_order(connection, order)
    return {
        "id": order_id,
        "case_id": case_id,
        "order_type": order.order_type.value,
        "amount": None if order.amount is None else str(order.amount),
        "issued_at": order.issued_at,
        "compensation_limit": str(COMPENSATION_LIMIT),
    }


def list_orders(connection: sqlite3.Connection, case_id: str) -> list[dict]:
    if load_case(connection, case_id) is None:
        raise ServiceError(404, "case not found")
    return orders_for_case(connection, case_id)
