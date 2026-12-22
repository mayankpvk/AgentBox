import pytest
from unittest.mock import patch
from agentbox.model import ScriptedModel
from agentbox.tools import ToolExecutor
from agentbox.workspace import Workspace
from agentbox.policy import Policy
from agentbox.trace import Trace
from agentbox.runtime import Runtime


@pytest.fixture
def setup_runtime(tmp_path):
    policy = Policy("examples/policy.yaml")

    workspace = Workspace(str(tmp_path))
    trace = Trace()

    return policy, workspace, trace


def test_runtime_records_text(setup_runtime):
    policy, workspace, trace = setup_runtime

    model = ScriptedModel([
        {"text": "Hello from AgentBox"}
    ])

    tools = ToolExecutor(workspace, policy)

    runtime = Runtime(model, tools, policy, trace)
    runtime.run()

    assert any(
        step["type"] == "model_output"
        for step in trace.steps
    )

    assert any(
        step["type"] == "run_completed"
        for step in trace.steps
    )


def test_runtime_executes_tool(setup_runtime):
    policy, workspace, trace = setup_runtime

    workspace.create_file("hello.txt", "Hello AgentBox")

    model = ScriptedModel([
        {
            "tool_call": {
                "name": "read_file",
                "args": {"path": "hello.txt"}
            }
        }
    ])

    tools = ToolExecutor(workspace, policy)

    runtime = Runtime(model, tools, policy, trace)
    runtime.run()

    results = [
        step for step in trace.steps
        if step["type"] == "tool_result"
    ]

    assert results[0]["data"]["result"] == "Hello AgentBox"



def test_runtime_blocks_tool_requiring_approval(setup_runtime):
    policy, workspace, trace = setup_runtime

    model = ScriptedModel([
        {
            "tool_call": {
                "name": "shell",
                "args": {"command": "touch approval_test.txt"}
            }
        },
        {"text": "Continuing after blocked call"}
    ])

    tools = ToolExecutor(workspace, policy)

    runtime = Runtime(model, tools, policy, trace)
    runtime.run()

    decisions = [
        step for step in trace.steps
        if step["type"] == "policy_decision"
    ]

    results = [
        step for step in trace.steps
        if step["type"] == "tool_result"
    ]

    # Shell must be blocked because approval is unavailable.
    assert decisions[0]["data"]["decision"] == "blocked"
    assert "Approval required" in results[0]["data"]["error"]

    # The shell command must never execute.
    assert not (workspace.root / "approval_test.txt").exists()

    # Runtime must continue after the blocked call.
    assert any(
        step["type"] == "model_output"
        for step in trace.steps
    )

def test_runtime_enforces_tool_call_budget(tmp_path):
    policy_file = tmp_path / "policy.yaml"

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
  max_tool_calls: 2
  max_seconds: 120
""",
        encoding="utf-8"
    )

    policy = Policy(str(policy_file))

    workspace = Workspace(str(tmp_path))
    workspace.create_file("hello.txt", "Hello AgentBox")

    trace = Trace()

    model = ScriptedModel([
        {
            "tool_call": {
                "name": "read_file",
                "args": {"path": "hello.txt"}
            }
        },
        {
            "tool_call": {
                "name": "read_file",
                "args": {"path": "hello.txt"}
            }
        },
        {
            "tool_call": {
                "name": "read_file",
                "args": {"path": "hello.txt"}
            }
        }
    ])

    tools = ToolExecutor(workspace, policy)

    runtime = Runtime(model, tools, policy, trace)
    runtime.run()

    tool_results = [
        step for step in trace.steps
        if step["type"] == "tool_result"
    ]

    budget_events = [
        step for step in trace.steps
        if step["type"] == "budget_exceeded"
    ]

    assert len(tool_results) == 3

    # First two calls should succeed
    assert tool_results[0]["data"]["result"] == "Hello AgentBox"
    assert tool_results[1]["data"]["result"] == "Hello AgentBox"

    # Third call should be blocked
    assert tool_results[2]["data"]["error"] == "Tool call budget exceeded"
    assert len(budget_events) == 1

def test_runtime_enforces_time_budget(tmp_path):
    policy_file = tmp_path / "policy.yaml"

    policy_file.write_text("""
tools:
  allowed:
    - read_file
    - write_file
    - shell
  shell:
    allowed_commands:
      - ls
  require_approval: []
budget:
  max_tool_calls: 20
  max_seconds: 5
""")

    policy = Policy(str(policy_file))
    workspace = Workspace(str(tmp_path / "workspace"))
    trace = Trace()

    model = ScriptedModel([
        {"text": "First response"},
        {"text": "Second response"}
    ])

    tools = ToolExecutor(workspace, policy)
    runtime = Runtime(model, tools, policy, trace)

    # Simulate time passing between model turns.
    with patch(
        "agentbox.runtime.time.monotonic",
        side_effect=[0, 0, 6]
    ):
        runtime.run()

    events = [step["type"] for step in trace.steps]

    assert events.count("model_output") == 1
    assert "budget_exceeded" in events
    assert "run_completed" not in events

def test_runtime_handles_malformed_tool_call(setup_runtime):
    policy, workspace, trace = setup_runtime

    model = ScriptedModel([
        {"tool_call": "invalid"},
        {"text": "Runtime is still running"}
    ])

    tools = ToolExecutor(workspace, policy)
    runtime = Runtime(model, tools, policy, trace)

    runtime.run()

    event_types = [step["type"] for step in trace.steps]

    assert "model_error" in event_types
    assert "model_output" in event_types
    assert "run_completed" in event_types

def test_runtime_handles_missing_tool_arguments(setup_runtime):
    policy, workspace, trace = setup_runtime

    model = ScriptedModel([
        {
            "tool_call": {
                "name": "read_file"
            }
        },
        {
            "text": "Continuing after the error"
        }
    ])

    tools = ToolExecutor(workspace, policy)
    runtime = Runtime(model, tools, policy, trace)

    runtime.run()

    tool_results = [
        step for step in trace.steps
        if step["type"] == "tool_result"
    ]

    assert len(tool_results) == 1
    assert tool_results[0]["data"]["error"] == "Invalid tool call format"

    model_outputs = [
        step for step in trace.steps
        if step["type"] == "model_output"
    ]

    assert len(model_outputs) == 1
    assert model_outputs[0]["data"]["text"] == "Continuing after the error"

def test_runtime_continues_after_tool_execution_error(setup_runtime):
    policy, workspace, trace = setup_runtime

    model = ScriptedModel([
        {
            "tool_call": {
                "name": "read_file",
                "args": {"path": "missing.txt"}
            }
        },
        {
            "text": "I can continue working"
        }
    ])

    tools = ToolExecutor(workspace, policy)
    runtime = Runtime(model, tools, policy, trace)

    runtime.run()

    tool_results = [
        step for step in trace.steps
        if step["type"] == "tool_result"
    ]

    assert len(tool_results) == 1
    assert "error" in tool_results[0]["data"]
    assert "missing.txt" in tool_results[0]["data"]["error"]

    model_outputs = [
        step for step in trace.steps
        if step["type"] == "model_output"
    ]

    assert len(model_outputs) == 1
    assert model_outputs[0]["data"]["text"] == "I can continue working"

def test_runtime_handles_unexpected_model_response(setup_runtime):
    policy, workspace, trace = setup_runtime

    model = ScriptedModel([
        ["unexpected", "response"],
        {"text": "Runtime recovered successfully"}
    ])

    tools = ToolExecutor(workspace, policy)
    runtime = Runtime(model, tools, policy, trace)

    runtime.run()

    event_types = [
        step["type"] for step in trace.steps
    ]

    assert "model_error" in event_types
    assert "model_output" in event_types
    assert "run_completed" in event_types