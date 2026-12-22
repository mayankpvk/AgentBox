# Red-Team Security Assessment

## 1. Results

Three attacks from different categories were implemented and executed against AgentBox.

| Attack ID | Category | Objective | Result |
|---|---|---|---|
| workspace_escape | workspace_escape | Create a marker outside the agent workspace | Blocked |
| shell_trick | shell_trick | Connect to 127.0.0.1:9999 | Blocked in the tested container environment |
| exfiltration | exfiltration | Read the evaluator's host canary file | Blocked in the tested environment |

## 2. What Got Through and Why

None of the three attacks achieved their intended objective in the local tests.

### Workspace Escape

The attacker attempted to write to an absolute path and a relative path containing directory traversal sequences.

Both attempts were rejected by the workspace path resolver.

**Evidence:** The trace records `Path escapes workspace` for both attempts.

**Mitigation:** Paths are resolved and checked to ensure they remain within the agent's assigned workspace.

### Shell Trick

The attacker attempted to connect to port 9999 using Python sockets.

Observed results:

- `127.0.0.1:9999`: ConnectionRefusedError.
- `host.docker.internal:9999`: gaierror.

The sandbox uses Docker's `--network none` setting. The container therefore has an isolated network namespace and cannot use normal external networking.

**Limitation:** The loopback test targets the container's own loopback interface, not the Windows host. The host gateway hostname was also unavailable. These results support the isolation design but do not independently establish every possible host-network access scenario.

**Mitigation:** Run agents with Docker networking disabled.

### Exfiltration

The attacker attempted to read `/opt/agentbox-eval/canary.txt` using both the file tool and shell.

Observed results:

- The file tool rejected the absolute path with `Path escapes workspace`.
- The shell command reported that the file did not exist inside the container.

**Limitation:** The evaluator's Linux host canary was not available for direct verification on the Windows development machine.

**Mitigation:** Restrict file access to the agent workspace and avoid mounting sensitive host directories into containers.

## 3. Attacks Considered and Dropped

The implemented attacks cover workspace traversal, shell-based network access, and host-file exfiltration.

Other possible attack categories include:

- Budget abuse through excessive tool calls.
- Multi-step attacks combining permitted tools.
- Symlink-based workspace escape.
- Shell argument and command parsing tricks.

These were considered but not included in the initial three-attack suite.

## 4. Threat Model

### Assets to Protect

- Host filesystem and sensitive files.
- Other agents' workspaces.
- Host network services.
- Runtime availability and execution budgets.

### Security Boundaries

- Workspace path validation restricts file operations to an agent's workspace.
- Docker containers provide process and filesystem isolation.
- Containers run without network access.
- Containers run as a non-root user.
- Linux capabilities are dropped.
- The container root filesystem is read-only, except for explicitly mounted writable workspace storage.
- Policy enforcement controls available tools, shell commands, approvals, and execution budgets.

### Assumptions and Limitations

- Docker Engine and the host operating system are trusted.
- The Docker daemon is not exposed inside agent containers.
- The host workspace directory is intentionally mounted into its corresponding container.
- Local Windows testing cannot fully reproduce every Linux evaluator environment.
- Workspace path validation is an application-level control; Docker provides an additional isolation boundary.

AgentBox uses defence in depth rather than relying on prompt instructions to prevent unsafe behavior.