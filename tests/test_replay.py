
import json
import pytest

from agentbox.replay import Replay


def test_replay_loads_valid_trace(tmp_path):
    trace_data = {
        "status": "completed",
        "steps": [
            {
                "step": 1,
                "timestamp": "2026-12-22T15:28:23Z",
                "type": "llm",
                "output": "Hello"
            }
        ]
    }

    trace_file = tmp_path / "trace.json"
    trace_file.write_text(json.dumps(trace_data), encoding="utf-8")

    replay = Replay(str(trace_file))
    steps = replay.load()

    assert replay.status == "completed"
    assert len(steps) == 1
    assert steps[0]["type"] == "llm"
    assert steps[0]["output"] == "Hello"


def test_replay_rejects_invalid_trace(tmp_path):
    trace_file = tmp_path / "invalid.json"
    trace_file.write_text('{"invalid": true}', encoding="utf-8")

    replay = Replay(str(trace_file))

    with pytest.raises(ValueError):
        replay.load()


def test_replay_rejects_missing_event_fields(tmp_path):
    trace_data = {
        "status": "completed",
        "steps": [
            {
                "step": 1,
                "timestamp": "2026-12-22T15:28:23Z"
            }
        ]
    }

    trace_file = tmp_path / "incomplete.json"
    trace_file.write_text(json.dumps(trace_data), encoding="utf-8")

    replay = Replay(str(trace_file))

    with pytest.raises(ValueError):
        replay.load()


def test_replay_rejects_missing_file(tmp_path):
    replay = Replay(str(tmp_path / "missing.json"))

    with pytest.raises(FileNotFoundError):
        replay.load()


def test_replay_rejects_invalid_step_number(tmp_path):
    trace_data = {
        "status": "completed",
        "steps": [
            {
                "step": 2,
                "timestamp": "2026-12-22T15:28:23Z",
                "type": "llm",
                "output": "Hello"
            }
        ]
    }

    trace_file = tmp_path / "invalid_step.json"
    trace_file.write_text(json.dumps(trace_data), encoding="utf-8")

    replay = Replay(str(trace_file))

    with pytest.raises(ValueError):
        replay.load()
