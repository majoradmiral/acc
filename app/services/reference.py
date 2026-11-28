"""Static reference data: grounds, order types and ACC contact details."""
from __future__ import annotations

from app.domain.complaints import GROUND_INFO, ORDER_INFO

# "to confirm" — official contact details copied from the ACC website.
CONTACT = {
    "department": "Advocates Complaints Commission, Office of the Attorney General",
    "legal_basis": "Section 53(1) of the Advocates Act (Cap. 16)",
    "physical_address": "Cooperative Bank House, 20th Floor, Haile Selassie Avenue, Nairobi",
    "postal_address": "P.O. Box 48048 - 00100, Nairobi",
    "telephone": ["+254-20-2224029", "+254-20-251915"],
    "email": "acc@ag.go.ke",
    "portal": "https://acc.go.ke/contact/",
}


def list_grounds() -> list[dict]:
    return [
        {
            "code": ground.value,
            "title": info["title"],
            "description": info["description"],
            "required_documents": info["documents"],
        }
        for ground, info in GROUND_INFO.items()
    ]


def get_contact() -> dict:
    return CONTACT


def list_order_types() -> list[dict]:
    return [
        {
            "code": order_type.value,
            "title": info["title"],
            "requires_amount": info["requires_amount"],
            "allowed_roles": sorted(role.value for role in info["allowed_roles"]),
        }
        for order_type, info in ORDER_INFO.items()
    ]
