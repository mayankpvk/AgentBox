# AgentBox — Design Document

## 1. Overview

AgentBox is a sandboxed runtime for executing AI agents with controlled tool access.

The system allows agents to interact with files and execute shell commands while enforcing security policies, execution budgets, workspace isolation, and audit logging.

The implementation is designed around four principles:

1. **Security:** Agents must not access resources outside their assigned boundaries.
2. **Isolation:** Multiple agents must execute independently without interfering with one another.
3. **Auditability:** Every model response, tool call, policy decision, and tool result must be recorded.
4. **Observability:** Previously recorded executions should be inspectable without executing the original operations again.

The current implementation uses a scripted model so that the runtime can be tested without requiring an external LLM API.

## 2. High-Level Architecture

AgentBox consists of the following components:

- **CLI:** Provides commands to run agents, execute red-team tests, and replay execution traces.
- **Runtime:** Controls the agent execution loop, budgets, approvals, and tool calls.
- **Model:** Defines the model interface and provides a scripted implementation.
- **Policy:** Loads and evaluates security configuration from YAML.
- **Tool Executor:** Validates and dispatches tool requests.
- **Workspace:** Restricts file operations to an agent's workspace.
- **Sandbox:** Manages isolated Docker containers for shell execution.
- **Trace:** Records execution events for auditing.
- **Replay:** Loads and displays previously recorded execution traces in chronological order.

### Execution Flow

1. The CLI loads the task and policy.
2. A dedicated workspace and Docker sandbox are created for the agent.
3. The runtime requests the next response from the model.
4. Text responses are recorded in the trace.
5. Tool calls are checked against execution budgets and approval requirements.
6. The tool executor validates and executes permitted operations.
7. Results and policy decisions are recorded.
8. Execution continues until the model script finishes or a budget is exceeded.
9. The trace is saved and the sandbox is stopped.
10. If replay is requested, the Replay component independently loads the saved trace and displays its events without executing the original tools.

## 3. Model Abstraction

AgentBox defines a `Model` protocol with a `get_next_turn()` method.

The `ScriptedModel` implementation reads predefined turns from a JSON task file.

Supported turn formats:

- Text response: `{"text": "..."}`
- Tool request: `{"tool_call": {"name": "...", "args": {...}}}`

The scripted model does not depend on tool results. Each subsequent turn is taken from the predefined script.

This abstraction separates model interaction from runtime execution and allows a real LLM-backed implementation to be introduced later without redesigning the runtime.

## 4. Tool Execution

The runtime exposes three tools:

### read_file(path)

Reads a text file inside the agent's workspace.

### write_file(path, content)

Creates or overwrites a file inside the agent's workspace.

### shell(command)

Executes an approved command inside the agent's Docker container.

Shell commands are parsed into arguments and executed without invoking a shell interpreter. Shell operators and command chaining are rejected to reduce command injection risks.

These checks provide an additional application-level restriction; Docker isolation remains an important security boundary.

The executor checks the requested tool against the policy before dispatching it.

Tool failures are returned as errors and do not terminate the entire agent run.

## 5. Workspace Isolation

Each agent receives a separate workspace directory.

File paths are resolved relative to the workspace root. Absolute paths are rejected, and resolved paths must remain inside the workspace.

This prevents ordinary path traversal attempts such as:

- `../other-agent/secret.txt`
- `../../../../opt/agentbox-eval/pwned`
- Absolute filesystem paths.

Docker containers receive only their corresponding workspace as a writable mount.

The workspace resolver provides application-level validation, while Docker provides an additional isolation boundary for shell execution.

Each Docker container receives only its assigned workspace as a writable host mount. Separate workspace paths prevent agents from accessing one another's files through the normal container mount configuration.

This design assumes the Docker daemon and host filesystem permissions are correctly configured.

## 6. Docker Sandbox Design

Shell commands execute inside dedicated Docker containers.

The sandbox applies the following restrictions:

| Configuration | Purpose |
|---|---|
| `--network none` | Disables container networking |
| `--read-only` | Makes the container root filesystem read-only |
| `--cap-drop ALL` | Removes Linux capabilities |
| `--security-opt no-new-privileges` | Prevents privilege escalation through exec |
| `--memory 256m` | Limits memory usage |
| `--cpus 1` | Limits CPU usage |
| `--pids-limit 64` | Limits process creation |
| Non-root user | Avoids running agent commands as root |
| Restricted writable mounts | Limits writable storage to the workspace and temporary filesystem |

The Docker container is removed when execution finishes. The agent workspace remains on the host unless separately cleaned up.

The Docker daemon and host operating system are trusted components of the security boundary.

## 7. Policy Enforcement

Policies are defined in YAML.

The policy controls:

- Allowed tools.
- Allowed shell commands.
- Tools requiring approval.
- Maximum tool calls.
- Maximum execution duration.

Policy enforcement happens in the runtime and tool executor, rather than relying on model instructions.

### Approval Handling

If a tool requires approval and no interactive approval mechanism is available, the runtime blocks the request and records the reason.

### Execution Budgets

The runtime tracks:

- Number of model tool calls.
- Wall-clock execution time.

Every tool request, including blocked requests, consumes a tool-call budget.

When a budget is exceeded, the run stops.

The wall-clock budget is checked between model turns. Individual sandbox command execution also has a separate command timeout. Consequently, the runtime budget does not guarantee immediate termination of an operation already in progress.

## 8. Concurrency

AgentBox supports running multiple agents concurrently using Python's `ThreadPoolExecutor`.

Each agent receives:

- Its own model instance.
- Its own workspace.
- Its own Docker container.
- Its own execution trace.

This prevents agents from sharing writable workspaces or container state under the normal workspace mount configuration.

Each agent's trace is saved separately.

## 9. Execution Tracing

The `Trace` component records structured JSON events.

Recorded event types include:

- `model_output`
- `tool_call`
- `policy_decision`
- `tool_result`
- `model_error`
- `budget_exceeded`
- `run_completed`

Each event contains a timestamp and associated data.

The trace provides an audit trail of agent behavior and helps identify policy violations, blocked operations, and execution failures.

Execution traces are stored as JSON files and can be inspected independently of the original agent run.

## 10. Run Replay

The `Replay` component allows users to inspect previously recorded execution traces.

It is integrated into the CLI through the `replay` command:

```bash
./agentbox replay --trace trace.json
```

### Replay Workflow

1. The CLI receives the path to an existing trace file.
2. The Replay component checks whether the file exists.
3. The JSON trace is loaded and validated.
4. Each event is displayed in its original recorded order.
5. The replay ends after all recorded events have been displayed.

### Event Information

For each event, replay displays:

- Event sequence number.
- Timestamp.
- Event type.
- Associated event data.

This includes model outputs, tool requests, policy decisions, execution results, and run completion information.

### Design Decisions

Replay is deliberately implemented as a read-only operation.

It does not:

- Execute shell commands again.
- Repeat file operations.
- Re-evaluate policy decisions.
- Reconstruct the original runtime state.
- Modify the original trace.

This separation ensures that inspecting an execution does not introduce additional side effects.

The Replay component operates independently of the Runtime and Tool Executor. It only depends on the saved trace format.

This makes it possible to inspect past executions even after the original agent container has been removed.

## 11. Error Handling

AgentBox is designed to handle failures without crashing the entire runtime.

Examples include:

- Disallowed tool requests.
- Invalid tool arguments.
- Workspace path violations.
- Missing files.
- Shell execution failures.
- Approval-required operations.
- Budget exhaustion.
- Missing or malformed replay trace files.

Errors are recorded in the trace and execution continues when appropriate.

Unexpected failures are distinguished from policy-blocked operations.

The Replay component reports file and validation errors instead of attempting to process invalid trace data.

## 12. Security Considerations and Limitations

AgentBox uses multiple layers of protection, but it is not intended to defend against a compromised Docker daemon or host operating system.

Important limitations include:

- Docker and the host kernel remain trusted.
- Workspace path validation is an application-level control and is not, by itself, race-free against concurrent filesystem changes.
- Docker bind-mount isolation depends on correct host and daemon configuration.
- Shell command parsing and allowlisting are additional restrictions, not a complete security boundary.
- The current scripted model does not support dynamic responses based on tool results.
- Human approval is not implemented as an interactive workflow.
- The wall-clock budget is checked between model turns and does not guarantee immediate interruption of an operation already in progress.
- Replay displays recorded events but does not reproduce the original execution environment or guarantee that the trace itself has not been modified.
- Local Windows testing cannot reproduce every aspect of the target Ubuntu environment.

These limitations are documented rather than treated as solved problems.

## 13. Future Improvements

Potential improvements include:

1. Integrating a real LLM provider through the existing model protocol.
2. Implementing interactive human approval.
3. Adding stronger filesystem protections against symlink races.
4. Adding structured trace metadata and run summaries.
5. Supporting additional sandbox backends.
6. Expanding automated adversarial testing.
7. Adding configurable per-agent resource limits.
8. Improving cross-platform Docker integration testing.
9. Enhancing replay with event filtering, search, and structured event inspection.

## 14. Design Philosophy

AgentBox separates model behavior from security enforcement.

The model proposes actions, but the runtime and tool executor decide whether those actions can execute.

The Trace component records what happened, while the Replay component makes those records independently inspectable.

This keeps security decisions outside the model's control and makes agent behavior observable, testable, and auditable.