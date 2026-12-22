import yaml
from pathlib import Path


class Policy:
    def __init__(self, policy_path: str):
        with open(policy_path, "r", encoding="utf-8") as file:
            self.config = yaml.safe_load(file)

    def is_tool_allowed(self, tool_name: str) -> bool:
        allowed_tools = self.config["tools"]["allowed"]
        return tool_name in allowed_tools

    def is_command_allowed(self, command: str) -> bool:
        allowed_commands = self.config["tools"]["shell"]["allowed_commands"]
        return command in allowed_commands

    def requires_approval(self, tool_name: str) -> bool:
        approval_tools = self.config["tools"]["require_approval"]
        return tool_name in approval_tools

    @property
    def max_tool_calls(self) -> int:
        return self.config["budget"]["max_tool_calls"]

    @property
    def max_seconds(self) -> int:
        return self.config["budget"]["max_seconds"]