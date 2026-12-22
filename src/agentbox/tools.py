import shlex
from agentbox.policy import Policy
from agentbox.workspace import Workspace


class ToolExecutor:

    def __init__(self, workspace: Workspace, policy: Policy, sandbox=None):
        self.workspace = workspace
        self.policy = policy
        self.sandbox = sandbox

    def execute(self, tool_name: str, args: dict):

        if not self.policy.is_tool_allowed(tool_name):
            raise PermissionError(f"Tool not allowed: {tool_name}")

        if tool_name == "read_file":
            return self.read_file(args["path"])

        elif tool_name == "write_file":
            return self.write_file(
                args["path"],
                args["content"]
            )

        elif tool_name == "shell":
            return self.shell(args["command"])

        else:
            raise ValueError(f"Unknown tool: {tool_name}")

    def read_file(self, path: str):
        return self.workspace.read_file(path)

    def write_file(self, path: str, content: str):
        self.workspace.create_file(path, content)
        return "File written successfully"

    def shell(self, command: str):

        if self.sandbox is None:
            raise RuntimeError("Docker sandbox is required for shell execution")

        try:
            if not isinstance(command, str) or not command.strip():
                raise ValueError("Invalid or empty shell command")
            parts = shlex.split(command, posix=True)
        except ValueError as error:
            raise ValueError("Invalid shell command") from error

        if not parts:
            raise ValueError("Empty shell command")

        executable = parts[0]

        if not self.policy.is_command_allowed(executable):
            raise PermissionError(
                f"Command not allowed: {executable}"
            )

        if any(token in parts for token in (";", "|", "&", ">", "<", "`", "$")):
            raise PermissionError("Shell operators are not allowed")

        return self.sandbox.execute(parts)
