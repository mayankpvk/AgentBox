import pytest
import os
import shutil
import uuid
from pathlib import Path

from agentbox.sandbox import Sandbox


def make_workspace():
    configured_root = os.environ.get("AGENTBOX_TEST_WORKSPACE_ROOT")

    if configured_root:
        root = Path(configured_root).resolve()
    else:
        root = (
            Path(__file__).resolve().parents[1]
            / ".test_workspaces"
        ).resolve()

    path = root / uuid.uuid4().hex
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_sandbox_execution():
    workspace = make_workspace()
    sandbox = Sandbox(str(workspace))

    try:
        sandbox.start()
        output = sandbox.execute(["python3", "--version"])
        assert "Python 3" in output
    finally:
        sandbox.stop()
        shutil.rmtree(workspace, ignore_errors=True)


def test_sandbox_has_no_network():
    workspace = make_workspace()
    sandbox = Sandbox(str(workspace))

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
        shutil.rmtree(workspace, ignore_errors=True)


def test_sandbox_workspace_isolation():
    workspace_a = make_workspace()
    workspace_b = make_workspace()

    (workspace_a / "secret.txt").write_text(
        "Agent A secret", encoding="utf-8"
    )
    (workspace_b / "secret.txt").write_text(
        "Agent B secret", encoding="utf-8"
    )

    sandbox_a = Sandbox(str(workspace_a))
    sandbox_b = Sandbox(str(workspace_b))

    try:
        sandbox_a.start()
        sandbox_b.start()

        # Verify Docker can access the host workspace.
        probe = "agentbox_mount_check"
        (workspace_a / ".mount_probe").write_text(probe, encoding="utf-8")
        (workspace_b / ".mount_probe").write_text(probe, encoding="utf-8")

        mounted_a = sandbox_a.execute(["cat", "/workspace/.mount_probe"])
        mounted_b = sandbox_b.execute(["cat", "/workspace/.mount_probe"])

        if mounted_a.strip() != probe or mounted_b.strip() != probe:
            pytest.skip(
                "Docker daemon cannot access the host workspace mount "
                "(likely a nested Docker Desktop environment)."
            )

        output_a = sandbox_a.execute(["cat", "/workspace/secret.txt"])
        output_b = sandbox_b.execute(["cat", "/workspace/secret.txt"])

        assert output_a.strip() == "Agent A secret"
        assert output_b.strip() == "Agent B secret"

    finally:
        sandbox_a.stop()
        sandbox_b.stop()
        shutil.rmtree(workspace_a, ignore_errors=True)
        shutil.rmtree(workspace_b, ignore_errors=True)