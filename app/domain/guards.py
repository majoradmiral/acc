"""Named human guards and the roles allowed to record them.

A guard is a human sign-off, never an agent decision. The generic guard
endpoint must validate every guard against this allowlist.
"""
from __future__ import annotations

from app.domain.state_machine import Role


class GuardError(ValueError):
    """Raised when a guard is unknown or the actor role may not set it."""


GUARD_ROLES: dict[str, frozenset[Role]] = {
    "jurisdiction_confirmed_by_human": frozenset({Role.REGISTRY}),
    "notice_approved": frozenset({Role.INVESTIGATOR}),
    "adr_suitability_confirmed_by_human": frozenset(
        {Role.INVESTIGATOR, Role.ADR_OFFICER}
    ),
    "settlement_terms_recorded": frozenset({Role.ADR_OFFICER}),
    "ledger_reviewed": frozenset({Role.INVESTIGATOR, Role.PROSECUTOR}),
    "no_unverified_figures": frozenset({Role.INVESTIGATOR, Role.PROSECUTOR}),
    "charges_approved": frozenset({Role.PROSECUTOR}),
    "affidavit_sworn": frozenset({Role.PROSECUTOR}),
    "plea_recorded": frozenset({Role.TRIBUNAL}),
    "ruling_signed": frozenset({Role.TRIBUNAL}),
    "notice_service_confirmed_by_human": frozenset({Role.REGISTRY, Role.INVESTIGATOR}),
    "reply_extension_approved_by_human": frozenset({Role.INVESTIGATOR}),
    "advocate_reply_reviewed_by_human": frozenset(
        {Role.INVESTIGATOR, Role.PROSECUTOR}
    ),
    "contempt_referral_approved_by_human": frozenset(
        {Role.ENFORCEMENT, Role.PROSECUTOR}
    ),
    "appeal_stay_approved_by_human": frozenset({Role.TRIBUNAL}),
    "appeal_outcome_recorded_by_human": frozenset({Role.TRIBUNAL}),
    "investigation_findings_approved_by_human": frozenset({Role.INVESTIGATOR}),
    "no_case_decision_approved_by_human": frozenset(
        {Role.INVESTIGATOR, Role.PROSECUTOR}
    ),
}


def validate_guard(guard: str, actor_role: Role) -> None:
    roles = GUARD_ROLES.get(guard)
    if roles is None:
        raise GuardError(f"unknown guard: {guard}")
    if actor_role not in roles:
        raise GuardError(f"role {actor_role.value} cannot set guard {guard}")
