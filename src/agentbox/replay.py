import json
from pathlib import Path


class Replay:
    def __init__(self, trace_path: str):
        self.trace_path = Path(trace_path)
        self.steps = []

    def load(self):
        """Load and validate a previously recorded execution trace."""

        if not self.trace_path.is_file():
            raise FileNotFoundError(
                f"Trace file not found: {self.trace_path}"
            )

        with open(self.trace_path, "r", encoding="utf-8") as file:
            steps = json.load(file)

        if not isinstance(steps, list):
            raise ValueError("Invalid trace: expected a list of events")

        for index, step in enumerate(steps):
            if not isinstance(step, dict):
                raise ValueError(
                    f"Invalid trace event at index {index}"
                )

            if not all(key in step for key in ("timestamp", "type", "data")):
                raise ValueError(
                    f"Incomplete trace event at index {index}"
                )

            if not isinstance(step["type"], str):
                raise ValueError(
                    f"Invalid event type at index {index}"
                )

            if not isinstance(step["data"], dict):
                raise ValueError(
                    f"Invalid event data at index {index}"
                )

        self.steps = steps
        return self.steps

    def play(self):
        """Replay recorded events in their original order."""

        if not self.steps:
            self.load()

        print("\n========== AGENTBOX RUN REPLAY ==========\n")

        for index, step in enumerate(self.steps, start=1):
            event_type = step["type"]
            data = step["data"]
            timestamp = step["timestamp"]

            print(f"[{index}] {timestamp}")
            print(f"Event: {event_type}")

            for key, value in data.items():
                print(f"  {key}: {value}")

            print("-" * 45)

        print("\n========== REPLAY COMPLETED ==========")
        print(f"Total events replayed: {len(self.steps)}")
