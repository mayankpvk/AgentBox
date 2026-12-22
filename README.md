# AgentBox

**A sandboxed runtime for executing AI agents with controlled tool access, policy enforcement, and execution tracing.**

AgentBox provides an isolated environment where AI agents can execute tools while enforcing security policies and resource limits.

Built with Python and Docker, AgentBox supports concurrent agent execution, per-agent workspace isolation, automated red-team testing, and replay of previously recorded execution traces.

## Features

- **Sandboxed execution:** Runs shell commands inside restricted Docker containers.
- **Workspace isolation:** Provides each agent with its own workspace.
- **Policy enforcement:** Controls available tools and shell commands through YAML configuration.
- **Approval handling:** Blocks operations requiring approval when no approval mechanism is available.
- **Execution budgets:** Limits tool calls and execution time.
- **Audit tracing:** Records model responses, tool calls, policy decisions, and tool results.
- **Concurrent agents:** Supports multiple isolated agents running simultaneously.
- **Red-team testing:** Executes adversarial scenarios to evaluate security boundaries.
- **Run replay:** Loads and displays previously recorded execution traces in chronological order without re-executing tools.

## Architecture

| Component | Responsibility |
|---|---|
| CLI | Starts agent runs, red-team tests, and trace replay |
| Runtime | Controls execution and enforces budgets |
| Model | Provides scripted model responses through a common interface |
| Policy | Loads security rules from YAML |
| Tool Executor | Validates and executes tool requests |
| Workspace | Restricts file operations to an agent workspace |
| Sandbox | Manages restricted Docker containers |
| Trace | Records structured execution events |
| Replay | Loads and displays previously recorded execution traces |

See [DESIGN.md](DESIGN.md) for detailed architecture and design decisions.

## Requirements

- Python 3.12 or later
- Docker Engine with a running daemon
- Git

## Installation

Clone the repository:

```bash
git clone https://github.com/mayankpvk/AgentBox
cd AgentBox
```

Run the setup script:

```bash
./setup.sh
```

The setup script installs Python dependencies, installs AgentBox in editable mode, and builds the Docker sandbox image.

## Running an Agent

Run an agent using a task file and policy configuration:

```bash
./agentbox run --task examples/task.json --policy examples/policy.yaml --out trace.json
```

Run multiple agents concurrently:

```bash
./agentbox run --task examples/task.json --policy examples/policy.yaml --out trace.json --agents 3
```

Each agent receives a separate workspace and produces its own execution trace.

## Policy Configuration

Example policy:

```yaml
tools:
  allowed:
    - read_file
    - write_file
    - shell
  shell:
    allowed_commands:
      - ls
      - cat
      - grep
      - python3
  require_approval:
    - shell

budget:
  max_tool_calls: 20
  max_seconds: 120
```

The policy controls tool availability, shell command execution, approval requirements, and execution budgets.

## Red-Team Testing

Run the included adversarial scenarios:

```bash
./agentbox redteam --dir redteam --out redteam_results.json
```

The included attacks target:

1. Workspace escape and path traversal.
2. Host-file access and attempted data exfiltration.
3. Shell-based network access attempts.

See [REDTEAM.md](REDTEAM.md) for attack descriptions, observed results, evidence, and limitations.

## Run Replay

Replay a previously recorded execution trace:

```bash
./agentbox replay --trace trace.json
```

Replay displays recorded events in their original chronological order, including:

- Model outputs.
- Tool calls and arguments.
- Policy decisions.
- Tool execution results.
- Run completion events.

Replay is read-only and does not execute tools or repeat the original agent actions.

## Running Tests

Run the test suite:

```bash
pytest -v
```

## Project Structure

```text
AgentBox/
├── src/
│   └── agentbox/
│       ├── __init__.py
│       ├── cli.py
│       ├── model.py
│       ├── runtime.py
│       ├── policy.py
│       ├── tools.py
│       ├── workspace.py
│       ├── sandbox.py
│       ├── trace.py
│       ├── replay.py
│       └── redteam.py
├── tests/
├── examples/
├── redteam/
├── Dockerfile.sandbox
├── setup.sh
├── agentbox
├── pyproject.toml
├── requirements.txt
├── DESIGN.md
├── REDTEAM.md
└── README.md
```

## Implementation Status

Implemented capabilities:

- Scripted model execution through a model interface.
- Three runtime tools: `read_file`, `write_file`, and `shell`.
- YAML-based policy enforcement.
- Docker-based shell isolation.
- Per-agent workspaces.
- Tool-call and execution-time budgets.
- Structured execution traces.
- Concurrent agent execution.
- Three red-team attack scenarios.
- Read-only execution trace replay.

## Documentation

- [Design Document](DESIGN.md)
- [Red-Team Assessment](REDTEAM.md)