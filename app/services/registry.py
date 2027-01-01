"""Registry receipt and docket metadata orchestration."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from app.adapters import OAGRegistryAdapter
from app.db import load_case, save_case, transaction
from app.db import handoff as handoff_db
from app.db import registry as registry_db
from app.domain.audit import append_audit_event
from app.domain.registry import (
    FormLanguage,
    IntakeChannel,
    RegistryIntakeError,
    RegistryReceipt,
)
from app.domain.state_machine import Role
from app.services import complaints
from app.services.errors import ServiceError

REGISTRY_ROLES = frozenset({Role.REGISTRY})

_REMEDY_LABELS = {
    "RETURN_FILE": "Return requested documents or file",
    "IMPROVE_COMMUNICATION": "Improve communication with the advocate",
    "IMPROVE_SERVICE": "Improve the service provided",
    "APOLOGY": "Receive an apology",
    "RESOLVE_FEES": "Resolve the fee dispute",
    "RESOLVE_DISPUTE": "Resolve the dispute with the advocate",
}


def _check_registry_role(actor_role: Role) -> None:
    if actor_role not in REGISTRY_ROLES:
        raise ServiceError(403, f"role {actor_role.value} cannot record Registry intake")


def _name_from_parts(name: dict) -> str:
    return " ".join(
        value.strip()
        for key in ("first_name", "other_names", "surname")
        if (value := name.get(key)) and value.strip()
    )


def _map_help_form_to_complaint(
    complaint: dict,
    form: dict,
    *,
    filed_on_behalf: bool,
) -> dict:
    mapped = dict(complaint)
    filer = form.get("filer", {})
    represented = form.get("represented_person", {})

    if filed_on_behalf:
        mapped["complainant_name"] = (
            represented.get("full_name") or mapped["complainant_name"]
        )
        mapped["complainant_email"] = None
        mapped["complainant_phone"] = None
    else:
        filer_name = _name_from_parts(filer.get("name", {}))
        mapped["complainant_name"] = filer_name or mapped["complainant_name"]
        contacts = filer.get("contacts", {})
        mapped["complainant_email"] = contacts.get("email")
        mapped["complainant_phone"] = (
            contacts.get("mobile") or contacts.get("office") or contacts.get("home")
        )

    advocate = form.get("respondent_advocate", {})
    advocate_name = _name_from_parts(advocate.get("name", {}))
    mapped["respondent_advocate"] = advocate_name or mapped["respondent_advocate"]
    mapped["respondent_firm"] = advocate.get("firm_name") or ""
    mapped["grounds"] = []
    mapped["summary"] = (
        form.get("complaint_description") or mapped["summary"]
    )
    remedies = form.get("requested_remedies", [])
    if not remedies:
        raise ServiceError(400, "at least one requested remedy is required")
    unknown_remedies = set(remedies) - set(_REMEDY_LABELS) - {"OTHER"}
    if unknown_remedies:
        raise ServiceError(400, "help form contains an unsupported requested remedy")
    remedy_labels = [_REMEDY_LABELS[remedy] for remedy in remedies if remedy in _REMEDY_LABELS]
    other_remedy_details = form.get("other_remedy_details") or ""
    if "OTHER" in remedies and other_remedy_details.strip():
        remedy_labels.append(other_remedy_details.strip())
    if "OTHER" in remedies and not other_remedy_details.strip():
        raise ServiceError(400, "details are required for the other requested remedy")
    mapped["remedy_requested"] = "; ".join(remedy_labels)
    mapped["requested_amount"] = None
    return mapped


def receive_complaint(
    connection: sqlite3.Connection,
    *,
    complaint: dict,
    receipt: dict,
    actor_id: str,
    actor_role: Role,
    help_form: dict | None = None,
) -> dict:
    _check_registry_role(actor_role)
    try:
        registry_receipt = RegistryReceipt(
            channel=IntakeChannel(receipt["channel"]),
            received_at=receipt["received_at"],
            form_language=FormLanguage(receipt["form_language"]),
            form_signed=receipt["form_signed"],
            filed_on_behalf=receipt["filed_on_behalf"],
            authorization_received=receipt["authorization_received"],
            documents_received=tuple(receipt["documents_received"]),
            file_reference_number=receipt["file_reference_number"],
            tracking_number=receipt["tracking_number"],
            physical_docket_location=receipt["physical_docket_location"],
            received_by=actor_id,
        )
        registry_receipt.validate()
    except (KeyError, RegistryIntakeError, ValueError, TypeError) as exc:
        raise ServiceError(400, str(exc)) from exc

    try:
        with transaction(connection):
            case_id = complaints.generate_case_id(registry_receipt.received_at)
            complaint_data = (
                _map_help_form_to_complaint(
                    complaint,
                    help_form,
                    filed_on_behalf=registry_receipt.filed_on_behalf,
                )
                if help_form is not None
                else complaint
            )
            case, complaint_record = complaints.create_complaint_record(
                connection,
                case_id=case_id,
                require_ground=help_form is None,
                allow_missing_contact=help_form is not None,
                **complaint_data,
            )
            registry_db.save_receipt(connection, case_id, registry_receipt)
            handoff_db.save_assignment(
                connection,
                case_id,
                Role.REGISTRY.value,
                actor_id,
            )
            if help_form is not None:
                registry_db.save_help_form(connection, case_id, help_form)
            audit = append_audit_event(
                case,
                action="registry_intake_received",
                actor_id=actor_id,
                actor_role=actor_role.value,
                at=datetime.now(timezone.utc),
                details={
                    "channel": registry_receipt.channel.value,
                    "received_at": registry_receipt.received_at.isoformat(),
                    "file_reference_number": registry_receipt.file_reference_number,
                    "tracking_number": registry_receipt.tracking_number,
                    "assigned_division": Role.REGISTRY.value,
                    "receipt_status": (
                        "ACTION_REQUIRED" if registry_receipt.completion_gaps
                        else "READY_FOR_REVIEW"
                    ),
                },
            )
            save_case(connection, case)
            outbox_id = OAGRegistryAdapter(connection).emit(
                case_id,
                "registry_intake_received",
                {
                    "case_id": case_id,
                    "channel": registry_receipt.channel.value,
                    "received_at": registry_receipt.received_at.isoformat(),
                    "assigned_division": Role.REGISTRY.value,
                },
            )
    except sqlite3.IntegrityError as exc:
        raise ServiceError(
            409, "File Reference Number or Tracking Number is already in use"
        ) from exc

    return {
        "id": case.id,
        "state": case.state.value,
        "required_documents": complaint_record.required_documents(),
        **registry_receipt.as_dict(),
        "help_form_schema_version": (
            help_form.get("schema_version") if help_form is not None else None
        ),
        "audit_seq": audit["seq"],
        "outbox_id": outbox_id,
    }


def get_receipt(
    connection: sqlite3.Connection,
    case_id: str,
    actor_role: Role,
) -> dict:
    _check_registry_role(actor_role)
    if load_case(connection, case_id) is None:
        raise ServiceError(404, "case not found")
    receipt = registry_db.receipt_for_case(connection, case_id)
    if receipt is None:
        raise ServiceError(404, "Registry receipt not found")
    receipt["help_form"] = registry_db.help_form_for_case(connection, case_id)
    return receipt
