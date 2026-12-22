# AgentBox

**A sandboxed runtime for executing AI agents with controlled tool access, policy enforcement, and execution tracing.**

AgentBox provides an isolated environment where AI agents can execute tools while enforcing security policies and resource limits.

The project is built with Python and Docker and supports concurrent agent execution, workspace isolation, and automated red-team testing.

## Features

- **Sandboxed execution:** Runs shell commands inside restricted Docker containers.
- **Workspace isolation:** Gives each agent its own workspace.
- **Policy enforcement:** Controls available tools and shell commands through YAML configuration.
- **Approval handling:** Blocks operations requiring approval when no approval mechanism is available.
- **Execution budgets:** Limits tool calls and execution time.
- **Audit tracing:** Records model responses, tool calls, policy decisions, and results.
- **Concurrent agents:** Supports running multiple isolated agents simultaneously.
- **Red-team testing:** Executes adversarial scenarios to evaluate security boundaries.

## Architecture

AgentBox consists of the following components:

| Component | Responsibility |
|---|---|
| CLI | Starts agent runs and red-team tests |
| Runtime | Controls execution and enforces budgets |
| Model | Provides scripted model responses through a common interface |
| Policy | Loads security rules from YAML |
| Tool Executor | Validates and executes tool requests |
| Workspace | Restricts file operations to an agent workspace |
| Sandbox | Manages Docker containers |
| Trace | Records structured execution events |

See [DESIGN.md](DESIGN.md) for the detailed architecture and design decisions.

## Requirements

- Python 3.12 or later
- Docker Engine
- Docker Compose plugin (if used by your environment)
- Git

## Installation

Clone the repository:

```bash
git clone <https://github.com/mayankpvk/AgentBox>
cd AgentBox
```

Run the setup script:

```bash
./setup.sh
```

The setup script will install the Python dependencies, install AgentBox, and build the Docker sandbox image.

## Running an Agent

Run an agent using a task file and policy configuration:

```bash
./agentbox run --task examples/task.json --policy examples/policy.yaml --out trace.json
```

Run multiple agents concurrently:

```bash
./agentbox run --task examples/task.json --policy examples/policy.yaml --out trace.json --agents 3
```

Each agent produces its own execution trace.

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

The current test suite includes attacks targeting:

1. Workspace traversal.
2. Network access from the sandbox.
3. Host-file access and data exfiltration.

See [REDTEAM.md](REDTEAM.md) for attack descriptions, observed results, evidence, and limitations.

## Running Tests

Activate the virtual environment if necessary, then run:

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
├── pyproject.toml
├── requirements.txt
├── DESIGN.md
├── REDTEAM.md
└── README.md
```

## Current Status

AgentBox currently implements:

- Scripted model execution.
- Three runtime tools.
- YAML-based policy enforcement.
- Docker-based shell isolation.
- Per-agent workspaces.
- Execution budgets.
- Structured execution traces.
- Concurrent agent execution.
- Three red-team scenarios.

Additional validation and improvements are ongoing.

## Documentation

- [Design Document](DESIGN.md)
- [Red-Team Assessment](REDTEAM.md)

## License

This project was developed as part of a technical assignment.