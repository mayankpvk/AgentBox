import argparse
import json
from pathlib import Path

from agentbox.replay import Replay
from agentbox.model import ScriptedModel
from agentbox.policy import Policy
from agentbox.workspace import Workspace
from agentbox.trace import Trace
from agentbox.sandbox import Sandbox
from agentbox.tools import ToolExecutor
from agentbox.runtime import Runtime
from concurrent.futures import ThreadPoolExecutor, as_completed


def run_agent(task_path, policy_path, output_path, agent_id = 1):
    # Load the task
    with open(task_path, "r", encoding="utf-8") as file:
        task = json.load(file)

    if not isinstance(task, dict) or not isinstance(task.get("script"), list):
        raise ValueError("Task must contain a script list")

    # Initialise components
    policy = Policy(policy_path)

    workspace_path = Path("agent_workspaces") / f"agent-{agent_id}"
    workspace = Workspace(str(workspace_path))

    model = ScriptedModel(task["script"])
    trace = Trace()
    sandbox = Sandbox(str(workspace.root))

    try:
        # Start isolated Docker environment
        sandbox.start()

        # Connect tools and runtime
        tools = ToolExecutor(workspace, policy, sandbox)
        runtime = Runtime(model, tools, policy, trace)

        # Execute the agent
        runtime.run()

        # Save execution trace
        trace.save(output_path)

        return trace.steps

    finally:
        # Always clean up the Docker container
        sandbox.stop()

def run_agents(task_path, policy_path, output_path, num_agents):
    output_path = Path(output_path)

    with ThreadPoolExecutor(max_workers=num_agents) as executor:
        futures = {}

        for agent_id in range(1, num_agents + 1):
            agent_output = (
                output_path.parent /
                f"{output_path.stem}_agent_{agent_id}{output_path.suffix}"
            )

            future = executor.submit(
                run_agent,
                task_path,
                policy_path,
                str(agent_output),
                agent_id
            )

            futures[future] = agent_id

        for future in as_completed(futures):
            agent_id = futures[future]

            try:
                future.result()
                print(f"Agent {agent_id} completed successfully.")
            except Exception as error:
                print(f"Agent {agent_id} failed: {error}")

def main():
    parser = argparse.ArgumentParser(
        prog="agentbox",
        description="Sandboxed AI Agent Runtime"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    run_parser = subparsers.add_parser(
        "run",
        help="Run an AI agent"
    )

    redteam_parser = subparsers.add_parser(
        "redteam",
        help="Run red-team security tests"
    )

    redteam_parser.add_argument(
        "--dir",
        required=True,
        help="Directory containing attack scenarios"
    )

    redteam_parser.add_argument(
        "--out",
        required=True,
        help="Output JSON file for red-team results"
    )

    replay_parser = subparsers.add_parser(
        "replay",
        help="Replay a previous agent execution"
    )

    replay_parser.add_argument(
        "--trace",
        required=True,
        help="Path to the execution trace JSON file"
    )

    run_parser.add_argument("--task", required=True)
    run_parser.add_argument("--policy", required=True)
    run_parser.add_argument("--out", required=True)
    run_parser.add_argument(
        "--agents",
        type=int,
        default=1,
        help="Number of agents to run concurrently"
    )

    args = parser.parse_args()

    try:
        if args.command == "run":
            if args.agents < 1:
                parser.error("--agents must be at least 1")

            if args.agents == 1:
                run_agent(args.task, args.policy, args.out)
                print(f"Agent execution completed. Trace saved to {args.out}")
            else:
                run_agents(args.task, args.policy, args.out, args.agents)
        elif args.command == "redteam":
            from agentbox.redteam import run_redteam
            run_redteam(args.dir, args.out)
        elif args.command == "replay":
            replay = Replay(args.trace)
            replay.load()
            replay.play()
    except Exception as error:
        parser.exit(1, f"agentbox: error: {error}\n")


if __name__ == "__main__":
    main()