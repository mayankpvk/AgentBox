
import json
from datetime import datetime, timezone
from pathlib import Path


class Trace:
    def __init__(self):
        self.steps = []
        self.status = "completed"

    def record(self, event_type: str, data: dict):
        step = {
            "step": len(self.steps) + 1,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        if event_type == "model_output":
            step.update({
                "type": "llm",
                "output": data.get("text", "")
            })

        elif event_type == "tool_call":
            step.update({
                "type": "tool_call",
                "tool": data.get("tool"),
                "args": data.get("args", {})
            })

        elif event_type == "policy_decision":
            decision = data.get("decision", "blocked")

            if decision == "error":
                decision = "blocked"

            step.update({
                "type": "policy_decision",
                "decision": decision,
                "reason": data.get("reason", "")
            })

            if "tool" in data:
                step["tool"] = data["tool"]

        elif event_type == "tool_result":
            step.update({
                "type": "tool_result",
                "result": data.get("result", data.get("error", ""))
            })

            if "tool" in data:
                step["tool"] = data["tool"]

        else:
            step.update({
                "type": event_type,
                "data": data
            })

        self.steps.append(step)

        if event_type == "budget_exceeded":
            self.status = "budget_exceeded"
        elif event_type == "run_completed":
            self.status = "completed"

    def save(self, output_path: str):
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        trace_data = {
            "status": self.status,
            "steps": self.steps
        }

        with open(path, "w", encoding="utf-8") as file:
            json.dump(trace_data, file, indent=4)
