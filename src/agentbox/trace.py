import json
from datetime import datetime, timezone
from pathlib import Path


class Trace:
    def __init__(self):
        self.steps = []

    def record(self, event_type: str, data: dict):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "type": event_type,
            "data": data
        }

        self.steps.append(entry)

    def save(self, output_path: str):
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", encoding="utf-8") as file:
            json.dump(self.steps, file, indent=4)