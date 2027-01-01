import pytest

from app.control_plane.ora_guard import authorize_ora_task
from app.db import connect, save_case, transaction
from app.db.handoff import save_assignment
from app.domain.state_machine import Case, Role
from app.services.errors import ServiceError


@pytest.fixture
def assigned_case(database_path):
    connection = connect(database_path)
    with transaction(connection):
        save_case(connection, Case("C-ORA"))
        save_assignment(
            connection,
            "C-ORA",
            Role.INVESTIGATOR.value,
            "officer:assigned",
        )
    try:
        yield connection
    finally:
        connection.close()


def test_ora_guard_allows_only_assigned_investigator_and_fixed_task(assigned_case):
    scope = authorize_ora_task(
        assigned_case,
        case_id="C-ORA",
        task="ledger_explanation",
        actor_id="officer:assigned",
        actor_role=Role.INVESTIGATOR,
    )

    assert scope.case_id == "C-ORA"
    assert scope.task == "ledger_explanation"
    assert scope.actor_id == "officer:assigned"


@pytest.mark.parametrize(
    ("task", "actor_id", "actor_role", "status_code"),
    [
        ("run_sql", "officer:assigned", Role.INVESTIGATOR, 422),
        ("case_summary", "officer:other", Role.INVESTIGATOR, 403),
        ("case_summary", "officer:assigned", Role.SUPERADMIN, 403),
    ],
)
def test_ora_guard_rejects_unbounded_tasks_and_unassigned_actors(
    assigned_case, task, actor_id, actor_role, status_code
):
    with pytest.raises(ServiceError) as exc_info:
        authorize_ora_task(
            assigned_case,
            case_id="C-ORA",
            task=task,
            actor_id=actor_id,
            actor_role=actor_role,
        )

    assert exc_info.value.status_code == status_code


def test_ora_guard_rejects_invalid_or_unassigned_case(assigned_case):
    with pytest.raises(ServiceError) as invalid_case:
        authorize_ora_task(
            assigned_case,
            case_id="../C-ORA",
            task="case_summary",
            actor_id="officer:assigned",
            actor_role=Role.INVESTIGATOR,
        )
    assert invalid_case.value.status_code == 422

    with transaction(assigned_case):
        save_case(assigned_case, Case("C-UNASSIGNED"))

    with pytest.raises(ServiceError) as unassigned:
        authorize_ora_task(
            assigned_case,
            case_id="C-UNASSIGNED",
            task="case_summary",
            actor_id="officer:assigned",
            actor_role=Role.INVESTIGATOR,
        )
    assert unassigned.value.status_code == 403


def test_ora_guard_never_allows_case_mutation():
    from app.control_plane.ora_guard import ORA_TASK_TOOLS
    from app.control_plane.tool_broker import ToolBrokerError, check
    from app.services.agent_scope import AUTHORIZED_ORA_TASKS

    assert set(ORA_TASK_TOOLS) == AUTHORIZED_ORA_TASKS
    assert all(
        tool.startswith("GET ")
        for tools in ORA_TASK_TOOLS.values()
        for tool in tools
    )

    with pytest.raises(ToolBrokerError):
        check("ORA", "POST /cases/{id}/transitions")
    with pytest.raises(ToolBrokerError):
        check("ORA", "POST /cases/{id}/orders")
