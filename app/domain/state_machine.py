"""Case state machine with role and human-sign-off guards."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
import hashlib
import json


NOTICE_RESPONSE_DAYS = 14
APPEAL_WINDOW_DAYS = 14


class State(str, Enum):
    SUBMITTED = "SUBMITTED"
    REGISTERED = "REGISTERED"
    REDIRECTED = "REDIRECTED"
    NOTICE_ISSUED = "NOTICE_ISSUED"
    UNDER_INVESTIGATION = "UNDER_INVESTIGATION"
    ADR = "ADR"
    CLOSED_SETTLED = "CLOSED_SETTLED"
    CHARGES_FILED = "CHARGES_FILED"
    PLEA_HEARING = "PLEA_HEARING"
    DETERMINED = "DETERMINED"
    APPEAL_WINDOW = "APPEAL_WINDOW"
    CLOSED = "CLOSED"


class Role(str, Enum):
    COMPLAINANT = "COMPLAINANT"
    REGISTRY = "REGISTRY"
    INVESTIGATOR = "INVESTIGATOR"
    ADR_OFFICER = "ADR_OFFICER"
    PROSECUTOR = "PROSECUTOR"
    TRIBUNAL = "TRIBUNAL"
    ENFORCEMENT = "ENFORCEMENT"
    SUPERADMIN = "SUPERADMIN"


@dataclass(frozen=True)
class Transition:
    to: State
    roles: frozenset[Role]
    requires: tuple[str, ...] = ()


def transition(to: State, roles: list[Role], *requires: str) -> Transition:
    return Transition(to, frozenset(roles), tuple(requires))


TRANSITIONS: dict[State, dict[str, Transition]] = {
    State.SUBMITTED: {
        "register": transition(State.REGISTERED, [Role.REGISTRY], "jurisdiction_confirmed_by_human"),
        "redirect": transition(State.REDIRECTED, [Role.REGISTRY], "jurisdiction_confirmed_by_human"),
    },
    State.REGISTERED: {
        "issue_notice": transition(State.NOTICE_ISSUED, [Role.INVESTIGATOR], "notice_approved"),
    },
    State.NOTICE_ISSUED: {
        "begin_investigation": transition(State.UNDER_INVESTIGATION, [Role.INVESTIGATOR]),
    },
    State.UNDER_INVESTIGATION: {
        "refer_adr": transition(State.ADR, [Role.INVESTIGATOR, Role.ADR_OFFICER],
                                "adr_suitability_confirmed_by_human"),
        "file_charges": transition(State.CHARGES_FILED, [Role.PROSECUTOR],
                                   "ledger_reviewed", "no_unverified_figures",
                                   "charges_approved", "affidavit_sworn"),
    },
    State.ADR: {
        "settle": transition(State.CLOSED_SETTLED, [Role.ADR_OFFICER], "settlement_terms_recorded"),
        "adr_failed": transition(State.UNDER_INVESTIGATION, [Role.ADR_OFFICER]),
    },
    State.CHARGES_FILED: {
        "take_plea": transition(State.PLEA_HEARING, [Role.TRIBUNAL], "plea_recorded"),
    },
    State.PLEA_HEARING: {
        "determine": transition(State.DETERMINED, [Role.TRIBUNAL], "ruling_signed"),
    },
    State.DETERMINED: {
        "open_appeal_window": transition(State.APPEAL_WINDOW, [Role.ENFORCEMENT, Role.TRIBUNAL]),
    },
    State.APPEAL_WINDOW: {
        "close": transition(State.CLOSED, [Role.ENFORCEMENT]),
    },
}


class TransitionError(Exception):
    pass


@dataclass
class Case:
    id: str
    state: State = State.SUBMITTED
    flags: set[str] = field(default_factory=set)
    audit: list[dict] = field(default_factory=list)
    deadlines: dict[str, datetime] = field(default_factory=dict)

    def apply(
        self,
        action: str,
        actor_id: str,
        actor_role: Role,
        at: datetime | None = None,
    ) -> State:
        at = at or datetime.now(timezone.utc)
        transition = TRANSITIONS.get(self.state, {}).get(action)
        if transition is None:
            raise TransitionError(f"action {action!r} is not allowed from {self.state.value}")
        if actor_role not in transition.roles:
            raise TransitionError(f"role {actor_role.value} cannot perform {action}")
        missing = [guard for guard in transition.requires if guard not in self.flags]
        if missing:
            raise TransitionError("missing required flags: " + ", ".join(missing))

        previous_state = self.state
        self.state = transition.to

        if action == "issue_notice":
            self.deadlines["advocate_response"] = at + timedelta(days=NOTICE_RESPONSE_DAYS)
        if action == "open_appeal_window":
            self.deadlines["appeal_deadline"] = at + timedelta(days=APPEAL_WINDOW_DAYS)

        payload = {
            "seq": len(self.audit) + 1,
            "case_id": self.id,
            "action": action,
            "from": previous_state.value,
            "to": self.state.value,
            "actor_id": actor_id,
            "actor_role": actor_role.value,
            "at": at.isoformat(),
            "guards": sorted(self.flags),
        }
        payload["prev_hash"] = self.audit[-1]["hash"] if self.audit else "0" * 64
        payload["hash"] = self._hash(payload)
        self.audit.append(payload)
        return self.state

    @staticmethod
    def _hash(payload: dict) -> str:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def verify_audit(self) -> bool:
        expected_prev = "0" * 64
        for index, entry in enumerate(self.audit, start=1):
            if entry.get("seq") != index or entry.get("prev_hash") != expected_prev:
                return False
            digest = dict(entry)
            actual_hash = digest.pop("hash", None)
            if actual_hash != self._hash(digest):
                return False
            expected_prev = actual_hash
        return True
