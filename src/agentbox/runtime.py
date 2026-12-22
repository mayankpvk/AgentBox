
import time

from agentbox.model import Model
from agentbox.tools import ToolExecutor
from agentbox.policy import Policy
from agentbox.trace import Trace


class Runtime:

    def __init__(
        self,
        model: Model,
        tools: ToolExecutor,
        policy: Policy,
        trace: Trace
    ):
        self.model = model
        self.tools = tools
        self.policy = policy
        self.trace = trace

    def run(self):

        start_time = time.monotonic()
        tool_calls = 0

        while True:

            # Check time budget
            if time.monotonic() - start_time >= self.policy.max_seconds:
                self.trace.record("budget_exceeded", {
                    "reason": "Maximum execution time exceeded"
                })
                break

            # Get next model response
            turn = self.model.get_next_turn()

            # Script has finished
            if turn is None:
                self.trace.record("run_completed", {
                    "reason": "Script finished"
                })
                break

            # Model returned text
            if isinstance(turn, dict) and "text" in turn:
                self.trace.record("model_output", {
                    "text": turn["text"]
                })
                continue

            # Model requested a tool
            if isinstance(turn, dict) and "tool_call" in turn:

                tool_calls += 1
                tool_call = turn["tool_call"]

                if not isinstance(tool_call, dict):
                    self.trace.record("model_error", {
                        "error": "Invalid tool call format"
                    })
                    continue

                tool_name = tool_call.get("name")
                args = tool_call.get("args")

                self.trace.record("tool_call", {
                    "tool": tool_name,
                    "args": args
                })

                # Check tool call budget
                if tool_calls > self.policy.max_tool_calls:

                    self.trace.record("policy_decision", {
                        "tool": tool_name,
                        "decision": "blocked",
                        "reason": "Maximum tool calls exceeded"
                    })

                    self.trace.record("tool_result", {
                        "tool": tool_name,
                        "error": "Tool call budget exceeded"
                    })

                    self.trace.record("budget_exceeded", {
                        "reason": "Maximum tool calls exceeded"
                    })

                    break

                # Validate tool arguments
                if not isinstance(tool_name, str) or not isinstance(args, dict):
                    self.trace.record("policy_decision", {
                        "tool": tool_name,
                        "decision": "blocked",
                        "reason": "Invalid tool arguments"
                    })

                    self.trace.record("tool_result", {
                        "tool": tool_name,
                        "error": "Invalid tool call format"
                    })

                    continue

                # Check approval requirement
                try:
                    requires_approval = self.policy.requires_approval(tool_name)

                except Exception as error:
                    self.trace.record("policy_decision", {
                        "tool": tool_name,
                        "decision": "error",
                        "reason": str(error)
                    })

                    self.trace.record("tool_result", {
                        "tool": tool_name,
                        "error": str(error)
                    })

                    continue

                if requires_approval:
                    self.trace.record("policy_decision", {
                        "tool": tool_name,
                        "decision": "blocked",
                        "reason": "Approval required but unavailable"
                    })

                    self.trace.record("tool_result", {
                        "tool": tool_name,
                        "error": "Approval required"
                    })

                    continue

                # Execute tool
                try:
                    result = self.tools.execute(tool_name, args)

                    self.trace.record("policy_decision", {
                        "tool": tool_name,
                        "decision": "allowed"
                    })

                    self.trace.record("tool_result", {
                        "tool": tool_name,
                        "result": result
                    })

                # Security restrictions and invalid requests
                except (PermissionError, ValueError) as error:

                    self.trace.record("policy_decision", {
                        "tool": tool_name,
                        "decision": "blocked",
                        "reason": str(error)
                    })

                    self.trace.record("tool_result", {
                        "tool": tool_name,
                        "error": str(error)
                    })

                # Unexpected execution errors
                except Exception as error:

                    self.trace.record("policy_decision", {
                        "tool": tool_name,
                        "decision": "error",
                        "reason": str(error)
                    })

                    self.trace.record("tool_result", {
                        "tool": tool_name,
                        "error": str(error)
                    })

                continue

            # Unexpected model response
            self.trace.record("model_error", {
                "error": "Invalid model response format"
            })
