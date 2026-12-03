
import argparse
import asyncio
import json
import re

from config import (
    RUNS_DIR,
    MODELS,
    MAX_CONCURRENCY,
    TASK_TIMEOUT_SECONDS
)

from workflow import TASKS

from graph import validate_graph

from agents import load_repository_context

from state import (
    StateStore,
    workflow_fingerprint
)

from orchestrator import Orchestrator


def parse_arguments():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--run-id",
        required=True
    )

    parser.add_argument(
        "--mock",
        action="store_true"
    )

    parser.add_argument(
        "--resume",
        action="store_true"
    )

    parser.add_argument(
        "--concurrency",
        type=int,
        default=MAX_CONCURRENCY
    )

    parser.add_argument(
        "--fail-once"
    )

    parser.add_argument(
        "--fail-always"
    )

    parser.add_argument(
        "--timeout-task"
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=TASK_TIMEOUT_SECONDS
    )

    return parser.parse_args()


async def main():

    args = parse_arguments()

    if not re.fullmatch(
        r"[A-Za-z0-9_-]+",
        args.run_id
    ):

        raise ValueError("Invalid run ID")

    if args.timeout <= 0:

        raise ValueError(
            "Timeout must be positive"
        )

    validate_graph(TASKS)

    valid_ids = {
        task.id
        for task in TASKS
    }

    for injected_task in [
        args.fail_once,
        args.fail_always,
        args.timeout_task
    ]:

        if (
            injected_task
            and injected_task not in valid_ids
        ):

            raise ValueError(
                f"Unknown task: {injected_task}"
            )

    repository_context = (
        load_repository_context()
    )

    fingerprint = workflow_fingerprint(
        TASKS,
        repository_context,
        args.mock,
        MODELS
    )

    run_dir = RUNS_DIR / args.run_id

    store = StateStore(
        run_dir=run_dir,
        tasks=TASKS,
        fingerprint=fingerprint,
        resume=args.resume
    )

    store.data["mode"] = (
        "MOCK" if args.mock else "LIVE"
    )

    store.save()

    orchestrator = Orchestrator(
        tasks=TASKS,
        store=store,
        repository_context=repository_context,
        concurrency=args.concurrency,
        mock=args.mock,
        fail_once=args.fail_once,
        fail_always=args.fail_always,
        timeout_task=args.timeout_task,
        timeout=args.timeout
    )

    print("\n--- WORKFLOW CONFIGURATION ---")

    print(f"Run ID: {args.run_id}")

    print(f"Mode: {store.data['mode']}")

    print(f"Concurrency: {args.concurrency}")

    print(f"Resume: {args.resume}")

    elapsed = await orchestrator.run()

    print("\n--- WORKFLOW SUMMARY ---")

    for task in TASKS:

        result = store.task(task.id)

        print(
            f"{task.id} | "
            f"{task.agent:28} | "
            f"{result['status']:10} | "
            f"Attempts: {result['attempts']}"
        )

    completed = sum(
        store.task(task.id)["status"]
        == "COMPLETED"
        for task in TASKS
    )

    total_cost = sum(
        store.task(task.id)["cost"]
        for task in TASKS
    )

    unknown_cost = any(
        store.task(task.id)["cost_unknown"]
        for task in TASKS
    )

    print(
        f"\nCompleted tasks: "
        f"{completed}/{len(TASKS)}"
    )

    print(
        f"Current execution time: "
        f"{elapsed:.3f}s"
    )

    print(
        f"Known cumulative cost: "
        f"${total_cost:.6f}"
    )

    if unknown_cost:

        print(
            "Warning: Failed or interrupted "
            "attempts may have unrecorded costs."
        )

    report_path = run_dir / "final-report.json"

    final_task = store.task("T07")

    if final_task["status"] == "COMPLETED":

        report_path.write_text(
            json.dumps(
                final_task["output"],
                indent=2
            ),
            encoding="utf-8"
        )

        print(
            f"Final report: {report_path}"
        )

    else:

        print(
            "Final report unavailable: "
            "workflow incomplete"
        )

    print(
        f"Checkpoint: {store.path}"
    )

    return (
        0
        if completed == len(TASKS)
        else 1
    )


if __name__ == "__main__":

    try:

        raise SystemExit(
            asyncio.run(main())
        )

    except KeyboardInterrupt:

        print(
            "\nWorkflow interrupted. "
            "Use --resume with the same run ID."
        )

        raise SystemExit(130)
