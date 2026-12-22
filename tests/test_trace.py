import json
from agentbox.trace import Trace


def test_record_event():
    trace = Trace()

    trace.record("llm", {"text": "Hello"})
    trace.record("tool_call", {"name": "read_file"})

    assert len(trace.steps) == 2
    assert trace.steps[0]["type"] == "llm"
    assert trace.steps[1]["type"] == "tool_call"


def test_save_trace(tmp_path):
    trace = Trace()
    trace.record("llm", {"text": "Hello"})

    output = tmp_path / "trace.json"
    trace.save(str(output))

    assert output.exists()

    with open(output, "r", encoding="utf-8") as file:
        data = json.load(file)

    assert len(data) == 1
    assert data[0]["data"]["text"] == "Hello"