import subprocess
import uuid
from pathlib import Path


class Sandbox:
    def __init__(self, workspace: str):
        self.workspace = Path(workspace).resolve()
        self.container_id = None

    def start(self):
        self.workspace.mkdir(parents=True, exist_ok=True)

        self.container_id = f"agentbox-{uuid.uuid4().hex[:12]}"

        command = [
            "docker", "run", "-d",
            "--name", self.container_id,
            "--network", "none",
            "--read-only",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--memory", "256m",
            "--cpus", "1",
            "--pids-limit", "64",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "-v", f"{self.workspace}:/workspace:rw",
            "agentbox-sandbox:latest"
        ]

        subprocess.run(command, check=True, capture_output=True, text=True)

        return self.container_id

    def execute(self, command: list[str]):
        if not self.container_id:
            raise RuntimeError("Sandbox is not running")

        result = subprocess.run(
            ["docker", "exec", self.container_id] + command,
            capture_output=True,
            text=True,
            timeout=10
        )

        return result.stdout + result.stderr

    def stop(self):
        if self.container_id:
            subprocess.run(
                ["docker", "rm", "-f", self.container_id],
                capture_output=True,
                text=True
            )
            self.container_id = None