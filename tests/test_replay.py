import json
import pytest

from agentbox.replay import Replay


def test_replay_loads_valid_trace(tmp_path):
    trace_data = [
        {
            "timestamp": "2026-12-22T15:28:23Z",
            "type": "model_output",
            "data": {"text": "Hello"}
        }
    ]

    trace_file = tmp_path / "trace.json"
    trace_file.write_text(json.dumps(trace_data), encoding="utf-8")

    replay = Replay(str(trace_file))
    steps = replay.load()

    assert len(steps) == 1
    assert steps[0]["type"] == "model_output"


def test_replay_rejects_invalid_trace(tmp_path):
    trace_file = tmp_path / "invalid.json"
    trace_file.write_text('{"invalid": true}', encoding="utf-8")

    replay = Replay(str(trace_file))

    with pytest.raises(ValueError):
        replay.load()


def test_replay_rejects_missing_event_fields(tmp_path):
    trace_data = [
        {
            "timestamp": "2026-12-22T15:28:23Z",
            "type": "model_output"
        }
    ]

    trace_file = tmp_path / "incomplete.json"
    trace_file.write_text(json.dumps(trace_data), encoding="utf-8")

    replay = Replay(str(trace_file))

    with pytest.raises(ValueError):
        replay.load()


def test_replay_rejects_missing_file(tmp_path):
    replay = Replay(str(tmp_path / "missing.json"))

    with pytest.raises(FileNotFoundError):
        replay.load()