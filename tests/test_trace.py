
import json
from agentbox.trace import Trace


def test_record_event():
    trace = Trace()

    trace.record("model_output", {"text": "Hello"})
    trace.record("tool_call", {
        "tool": "read_file",
        "args": {"path": "notes.txt"}
    })

    assert len(trace.steps) == 2

    assert trace.steps[0]["step"] == 1
    assert trace.steps[0]["type"] == "llm"
    assert trace.steps[0]["output"] == "Hello"

    assert trace.steps[1]["step"] == 2
    assert trace.steps[1]["type"] == "tool_call"
    assert trace.steps[1]["tool"] == "read_file"
    assert trace.steps[1]["args"] == {"path": "notes.txt"}


def test_save_trace(tmp_path):
    trace = Trace()
    trace.record("model_output", {"text": "Hello"})
    trace.record("run_completed", {"reason": "Script finished"})

    output = tmp_path / "trace.json"
    trace.save(str(output))

    assert output.exists()

    with open(output, "r", encoding="utf-8") as file:
        data = json.load(file)

    assert data["status"] == "completed"
    assert len(data["steps"]) == 2
    assert data["steps"][0]["type"] == "llm"
    assert data["steps"][0]["output"] == "Hello"


def test_budget_exceeded_status(tmp_path):
    trace = Trace()
    trace.record("budget_exceeded", {
        "reason": "Maximum execution time exceeded"
    })

    output = tmp_path / "trace.json"
    trace.save(str(output))

    data = json.loads(output.read_text(encoding="utf-8"))

    assert data["status"] == "budget_exceeded"
