# AgentBox

**A sandboxed runtime for executing AI agents with controlled tool access, policy enforcement, and execution tracing.**

AgentBox provides an isolated environment where AI agents can execute tools while enforcing security policies and resource limits.

Built with Python and Docker, AgentBox supports concurrent agent execution, per-agent workspace isolation, and automated red-team testing.

## Features

- **Sandboxed execution:** Runs shell commands inside restricted Docker containers.
- **Workspace isolation:** Provides each agent with its own workspace.
- **Policy enforcement:** Controls available tools and shell commands through YAML configuration.
- **Approval handling:** Blocks operations requiring approval when no approval mechanism is available.
- **Execution budgets:** Limits tool calls and execution time.
- **Audit tracing:** Records model responses, tool calls, policy decisions, and tool results.
- **Concurrent agents:** Supports multiple isolated agents running simultaneously.
- **Red-team testing:** Executes adversarial scenarios to evaluate security boundaries.

## Architecture

| Component | Responsibility |
|---|---|
| CLI | Starts agent runs and red-team tests |
| Runtime | Controls execution and enforces budgets |
| Model | Provides scripted model responses through a common interface |
| Policy | Loads security rules from YAML |
| Tool Executor | Validates and executes tool requests |
| Workspace | Restricts file operations to an agent workspace |
| Sandbox | Manages restricted Docker containers |
| Trace | Records structured execution events |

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

## Documentation

- [Design Document](DESIGN.md)
- [Red-Team Assessment](REDTEAM.md)