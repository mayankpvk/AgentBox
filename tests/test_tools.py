import pytest
from agentbox.sandbox import Sandbox
from agentbox.tools import ToolExecutor
from agentbox.workspace import Workspace
from agentbox.policy import Policy

@pytest.fixture
def policy():
    return Policy("examples/policy.yaml")

def test_write_file(tmp_path, policy):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace, policy)

    result = tools.execute(
        "write_file",
        {"path": "hello.txt", "content": "Hello AgentBox"}
    )

    assert result == "File written successfully"
    assert workspace.read_file("hello.txt") == "Hello AgentBox"


def test_read_file(tmp_path, policy):
    workspace = Workspace(str(tmp_path))
    workspace.create_file("hello.txt", "Hello AgentBox")

    tools = ToolExecutor(workspace, policy)

    result = tools.execute(
        "read_file",
        {"path": "hello.txt"}
    )

    assert result == "Hello AgentBox"


def test_unknown_tool(tmp_path, policy):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace, policy)

    with pytest.raises(PermissionError):
        tools.execute("delete_file", {})

def test_shell_requires_sandbox(tmp_path):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace, policy)

    with pytest.raises(RuntimeError):
        tools.shell("ls")


def test_shell_blocks_unknown_command(tmp_path, policy):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace, policy, sandbox=object())

    with pytest.raises(PermissionError):
        tools.shell("rm -rf /")


def test_shell_blocks_command_chaining(tmp_path, policy):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace, policy, sandbox=object())

    with pytest.raises(PermissionError):
        tools.shell("ls; cat secret.txt")


def test_shell_rejects_empty_command(tmp_path):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace, policy, sandbox=object())

    with pytest.raises(ValueError):
        tools.shell("")


def test_shell_executes_inside_docker():
    import shutil
    from pathlib import Path
    import uuid

    workspace = (
        Path(__file__).resolve().parents[1]
        / ".test_workspaces"
        / f"shell-{uuid.uuid4().hex}"
    ).resolve()

    workspace.mkdir(parents=True, exist_ok=True)

    (workspace / "hello.txt").write_text(
        "Hello from Docker",
        encoding="utf-8"
    )

    sandbox = Sandbox(str(workspace))

    try:
        sandbox.start()

        # Verify Docker can access the host workspace.
        probe = "agentbox_mount_check"
        (workspace / ".mount_probe").write_text(probe, encoding="utf-8")

        mounted = sandbox.execute(["cat", "/workspace/.mount_probe"])

        if mounted.strip() != probe:
            pytest.skip(
                "Docker daemon cannot access the host workspace mount "
                "(likely a nested Docker Desktop environment)."
            )

        policy = Policy("examples/policy.yaml")
        executor = ToolExecutor(
            Workspace(str(workspace)),
            policy,
            sandbox
        )

        output = executor.execute(
            "shell",
            {"command": "cat hello.txt"}
        )

        assert output.strip() == "Hello from Docker"

    finally:
        sandbox.stop()
        shutil.rmtree(workspace, ignore_errors=True)


def test_shell_respects_policy(tmp_path):
    policy_file = tmp_path / "custom_policy.yaml"

    policy_file.write_text(
        """
tools:
  allowed:
    - read_file
    - write_file
    - shell
  shell:
    allowed_commands:
      - ls
  require_approval:
    - shell
budget:
  max_tool_calls: 20
  max_seconds: 120
""",
        encoding="utf-8"
    )

    policy = Policy(str(policy_file))

    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace, policy, sandbox=object())

    with pytest.raises(PermissionError):
        tools.shell("cat hello.txt")