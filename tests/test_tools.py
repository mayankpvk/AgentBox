import pytest
from agentbox.sandbox import Sandbox
from agentbox.tools import ToolExecutor
from agentbox.workspace import Workspace


def test_write_file(tmp_path):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace)

    result = tools.execute(
        "write_file",
        {"path": "hello.txt", "content": "Hello AgentBox"}
    )

    assert result == "File written successfully"
    assert workspace.read_file("hello.txt") == "Hello AgentBox"


def test_read_file(tmp_path):
    workspace = Workspace(str(tmp_path))
    workspace.create_file("hello.txt", "Hello AgentBox")

    tools = ToolExecutor(workspace)

    result = tools.execute(
        "read_file",
        {"path": "hello.txt"}
    )

    assert result == "Hello AgentBox"


def test_unknown_tool(tmp_path):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace)

    with pytest.raises(ValueError):
        tools.execute("delete_file", {})


def test_shell_requires_sandbox(tmp_path):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace)

    with pytest.raises(RuntimeError):
        tools.shell("ls")


def test_shell_blocks_unknown_command(tmp_path):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace, sandbox=object())

    with pytest.raises(PermissionError):
        tools.shell("rm -rf /")


def test_shell_blocks_command_chaining(tmp_path):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace, sandbox=object())

    with pytest.raises(PermissionError):
        tools.shell("ls; cat secret.txt")


def test_shell_rejects_empty_command(tmp_path):
    workspace = Workspace(str(tmp_path))
    tools = ToolExecutor(workspace, sandbox=object())

    with pytest.raises(ValueError):
        tools.shell("")

def test_shell_executes_inside_docker(tmp_path):
    workspace = Workspace(str(tmp_path))
    workspace.create_file("hello.txt", "Hello from Docker")

    sandbox = Sandbox(str(tmp_path))

    try:
        sandbox.start()

        tools = ToolExecutor(workspace, sandbox)

        result = tools.shell("cat hello.txt")

        assert "Hello from Docker" in result

    finally:
        sandbox.stop()
