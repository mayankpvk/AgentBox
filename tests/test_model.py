from agentbox.model import ScriptedModel


def test_get_next_turn():
    script = [
        {"text": "Hello"},
        {
            "tool_call": {
                "name": "read_file",
                "args": {"path": "hello.txt"}
            }
        }
    ]

    model = ScriptedModel(script)

    assert model.get_next_turn() == {"text": "Hello"}
    assert model.get_next_turn() == script[1]


def test_script_exhaustion():
    model = ScriptedModel([{"text": "Hello"}])

    model.get_next_turn()

    assert model.get_next_turn() is None


def test_empty_script():
    model = ScriptedModel([])

    assert model.get_next_turn() is None