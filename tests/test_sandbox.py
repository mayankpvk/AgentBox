from agentbox.sandbox import Sandbox


def test_sandbox_execution(tmp_path):
    sandbox = Sandbox(str(tmp_path))

    try:
        sandbox.start()

        output = sandbox.execute(["python3", "--version"])

        assert "Python 3" in output

    finally:
        sandbox.stop()


def test_sandbox_has_no_network(tmp_path):
    sandbox = Sandbox(str(tmp_path))

    try:
        sandbox.start()

        output = sandbox.execute([
            "python3",
            "-c",
            "import socket; "
            "s=socket.socket(); "
            "s.settimeout(2); "
            "print(s.connect_ex(('1.1.1.1', 80)))"
        ])

        assert output.strip().endswith("101")

    finally:
        sandbox.stop()

def test_sandbox_workspace_isolation(tmp_path):
    workspace_a = tmp_path / "agent_a"
    workspace_b = tmp_path / "agent_b"

    workspace_a.mkdir()
    workspace_b.mkdir()

    (workspace_a / "secret.txt").write_text("Agent A secret")
    (workspace_b / "secret.txt").write_text("Agent B secret")

    sandbox_a = Sandbox(str(workspace_a))
    sandbox_b = Sandbox(str(workspace_b))

    try:
        sandbox_a.start()
        sandbox_b.start()

        output_a = sandbox_a.execute([
            "cat", "/workspace/secret.txt"
        ])

        output_b = sandbox_b.execute([
            "cat", "/workspace/secret.txt"
        ])

        assert output_a.strip() == "Agent A secret"
        assert output_b.strip() == "Agent B secret"

    finally:
        sandbox_a.stop()
        sandbox_b.stop()