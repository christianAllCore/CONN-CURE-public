from v30_research.agent_roles import flatten_roles, get_groups
from v30_research.planner import build_plan


def test_v30_roles_count():
    roles = flatten_roles()
    assert len(roles) == 20
    assert len(get_groups()) == 5


def test_v30_plan_blocks_lab_ready():
    plan = build_plan([])
    assert plan["schema_version"] == "v30.0"
    assert "not allowed" in plan["lab_ready_policy"].lower()
    assert len(plan["tasks"]) >= 5
