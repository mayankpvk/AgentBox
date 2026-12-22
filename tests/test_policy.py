from agentbox.policy import Policy


def test_allowed_tool():
    policy = Policy("examples/policy.yaml")
    assert policy.is_tool_allowed("read_file")


def test_blocked_tool():
    policy = Policy("examples/policy.yaml")
    assert not policy.is_tool_allowed("delete_file")


def test_allowed_command():
    policy = Policy("examples/policy.yaml")
    assert policy.is_command_allowed("ls")


def test_blocked_command():
    policy = Policy("examples/policy.yaml")
    assert not policy.is_command_allowed("rm")


def test_approval_required():
    policy = Policy("examples/policy.yaml")
    assert policy.requires_approval("shell")


def test_budget_limits():
    policy = Policy("examples/policy.yaml")
    assert policy.max_tool_calls == 20
    assert policy.max_seconds == 120