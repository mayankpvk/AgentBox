
import json
from pathlib import Path


class Replay:
    def __init__(self, trace_path: str):
        self.trace_path = Path(trace_path)
        self.steps = []
        self.status = None

    def load(self):
        """Load and validate a recorded execution trace."""

        if not self.trace_path.is_file():
            raise FileNotFoundError(
                f"Trace file not found: {self.trace_path}"
            )

        with open(self.trace_path, "r", encoding="utf-8") as file:
            trace = json.load(file)

        if not isinstance(trace, dict):
            raise ValueError("Invalid trace: expected a JSON object")

        if trace.get("status") not in (
            "completed", "budget_exceeded", "stopped", "error"
        ):
            raise ValueError("Invalid or missing trace status")

        steps = trace.get("steps")

        if not isinstance(steps, list):
            raise ValueError("Invalid trace: expected a steps list")

        for index, step in enumerate(steps, start=1):
            if not isinstance(step, dict):
                raise ValueError(f"Invalid trace step at index {index}")

            if step.get("step") != index:
                raise ValueError(f"Invalid step number at index {index}")

            if not isinstance(step.get("type"), str):
                raise ValueError(f"Invalid event type at index {index}")

            if not isinstance(step.get("timestamp"), str):
                raise ValueError(f"Missing timestamp at index {index}")

        self.status = trace["status"]
        self.steps = steps

        return self.steps

    def play(self):
        """Replay recorded events in their original order."""

        if not self.steps:
            self.load()

        print("\n========== AGENTBOX RUN REPLAY ==========")
        print(f"Run status: {self.status}\n")

        for step in self.steps:
            print(f"[{step['step']}] {step['timestamp']}")
            print(f"Event: {step['type']}")

            for key, value in step.items():
                if key not in ("step", "timestamp", "type"):
                    print(f"  {key}: {value}")

            print("-" * 45)

        print("\n========== REPLAY COMPLETED ==========")
        print(f"Total events replayed: {len(self.steps)}")
