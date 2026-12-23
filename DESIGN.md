# AgentBox — Design Document

## 1. Architecture

AgentBox is a sandboxed runtime for executing AI agents with controlled tool access. It enforces security policies, execution budgets, workspace isolation and audit logging.

The system consists of the following components:

- **CLI:** Provides commands to run agents, execute red-team tests and replay execution traces.
- **Runtime:** Controls the execution loop, tool calls, approvals and execution budgets.
- **Model:** Defines the model interface and provides a scripted implementation.
- **Policy:** Loads YAML configuration and evaluates tool permissions.
- **Tool Executor:** Validates and dispatches tool requests.
- **Workspace:** Restricts file operations to an agent's assigned workspace.
- **Sandbox:** Manages isolated Docker containers for shell execution.
- **Trace:** Records execution events.
- **Replay:** Validates and displays previously recorded traces without repeating operations.

### Execution flow

1. The CLI loads the task and policy configuration.
2. A dedicated workspace and Docker sandbox are created.
3. The runtime requests the next turn from the model.
4. Text responses are recorded in the trace.
5. Tool requests are checked against policies and execution budgets.
6. Permitted operations are executed through the tool executor.
7. Policy decisions and tool results are recorded.
8. Execution continues until the scripted model finishes or a budget is exceeded.
9. The trace is saved and the sandbox is stopped.

AgentBox currently uses a `ScriptedModel` that reads predefined turns from a JSON task file. It supports two turn formats:

- Text response: `{"text": "..."}`
- Tool request: `{"tool_call": {"name": "...", "args": {...}}}`

Each subsequent turn is taken from the predefined script rather than being generated dynamically from tool results. A text response does not automatically end execution; the script continues until it is exhausted or a runtime budget is exceeded.

The `Model` protocol separates model interaction from runtime execution, allowing a real LLM-backed implementation to be introduced later.

The runtime exposes three tools: `read_file(path)`, `write_file(path, content)` and `shell(command)`. Shell commands are parsed into arguments and executed without invoking a shell interpreter. Tool failures are returned as errors rather than crashing the entire agent run.

AgentBox supports concurrent execution through Python's `ThreadPoolExecutor`. Each agent receives its own model instance, workspace, Docker container and execution trace.

Execution events are stored in structured JSON traces. The trace records:

- `llm`: Model outputs.
- `tool_call`: Requested tool and arguments.
- `policy_decision`: Whether a request was allowed, blocked or required approval.
- `tool_result`: The result or error returned by a tool.

Each event includes a sequential step number and timestamp. The optional Replay component validates a saved trace and displays its events in chronological order. It is available through the CLI:

```bash
./agentbox replay --trace trace.json
```

Replay is read-only: it does not execute tools again, re-evaluate policies or modify the original trace.

## 2. Isolation

AgentBox uses workspace-level separation and Docker sandboxing to isolate agent operations.

Each agent receives a separate workspace directory. File paths are resolved relative to the workspace root. Absolute paths are rejected, and resolved paths must remain inside the assigned workspace.

This prevents ordinary path traversal attempts, including references to parent directories or other agents' workspaces.

For shell execution, each agent receives a dedicated Docker container. The container uses the following restrictions:

| Configuration | Purpose |
|---|---|
| `--network none` | Disables container networking |
| `--read-only` | Makes the container root filesystem read-only |
| `--cap-drop ALL` | Removes Linux capabilities |
| `--security-opt no-new-privileges` | Prevents privilege escalation |
| `--memory 256m` | Limits memory usage |
| `--cpus 1` | Limits CPU usage |
| `--pids-limit 64` | Limits process creation |
| Non-root user | Avoids running agent commands as root |
| Restricted writable mounts | Limits writable storage to the assigned workspace and temporary filesystem |

Each container receives only its corresponding workspace as a writable host mount. This prevents agents from accessing one another's files through the normal container mount configuration.

The container is removed when execution finishes, while the host workspace remains available unless separately cleaned up.

These protections provide multiple layers of isolation, but depend on correct Docker daemon and host filesystem configuration.

## 3. Policy enforcement

Security policies are defined in YAML and enforced by the runtime and tool executor rather than relying on model instructions.

The policy controls:

- Allowed tools.
- Allowed shell commands.
- Tools requiring approval.
- Maximum number of tool calls.
- Maximum execution duration.

Before a tool is executed, the runtime checks whether the request is permitted.

Disallowed tools, invalid arguments and workspace path violations are rejected. The runtime records the policy decision and returns an error so that execution can continue when appropriate. Missing files and shell execution failures are also returned as tool errors. Unexpected execution failures are recorded in the trace rather than silently ignored. Invalid or malformed replay traces are rejected by the Replay component.

If a tool requires approval but no interactive approval mechanism is available, the request is not executed. The runtime records a `needs_approval` decision and explains why the operation was not performed.

The runtime tracks the number of tool calls and elapsed wall-clock time. Blocked tool requests also consume the tool-call budget.

When a configured budget is exceeded, execution stops and the trace records the budget exhaustion.

The wall-clock budget is checked between model turns. Individual sandbox commands also have their own execution timeout. Therefore, the runtime budget does not guarantee immediate interruption of an operation already in progress.

Execution traces record model outputs, tool calls, policy decisions and tool results, providing an auditable record of runtime behavior.

## 4. Known weaknesses

AgentBox provides layered isolation and policy enforcement, but it is not designed to defend against a compromised Docker daemon or host operating system.

The main limitations are:

- **Trusted infrastructure:** Docker and the host kernel remain part of the trusted security boundary.
- **Filesystem race conditions:** Workspace path validation is not, by itself, race-free against concurrent filesystem changes such as symlink replacement.
- **Docker configuration:** Bind-mount isolation depends on correct host and daemon configuration.
- **Shell restrictions:** Command parsing and allowlisting reduce risk but are not a complete security boundary.
- **Scripted model:** The current implementation cannot dynamically adapt its next response to tool results.
- **Approval workflow:** Human approval is recorded as required, but an interactive approval mechanism is not implemented.
- **Execution budgets:** Wall-clock limits are checked between model turns and cannot guarantee immediate interruption of an active operation.
- **Trace integrity:** Replay validates and displays recorded events but does not guarantee that a trace has not been modified.
- **Cross-platform testing:** Windows development environments cannot reproduce every aspect of the target Ubuntu execution environment.

These limitations are documented rather than treated as solved security problems.

## 5. What I would do next

The next improvements would focus on stronger security guarantees, more flexible model interaction and better observability.

1. **Real LLM integration:** Implement a provider-backed model using the existing `Model` protocol, while keeping security enforcement inside the runtime.
2. **Interactive approvals:** Introduce a human approval workflow for sensitive tool operations.
3. **Stronger filesystem isolation:** Improve protection against symlink races and concurrent filesystem changes.
4. **Improved execution control:** Add stronger cancellation and resource-management mechanisms for long-running operations.
5. **Enhanced replay:** Add event filtering, search and structured inspection of execution traces.
6. **Expanded adversarial testing:** Add more red-team scenarios and strengthen testing across supported environments.
7. **Additional sandbox backends:** Explore alternative isolation mechanisms while retaining the existing tool and policy interfaces.

The central design principle of AgentBox is that the model proposes actions, but the runtime and tool executor decide whether those actions can execute. This separation keeps security decisions outside the model's control while making agent behavior observable, testable and auditable.