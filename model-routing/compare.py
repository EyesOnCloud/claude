import argparse
import time

from tasks import TASKS
from router import select_model

from runner import (
    run_task,
    estimate_max_cost
)

from adaptive_router import (
    execute_with_escalation
)


parser = argparse.ArgumentParser()

parser.add_argument(
    "--budget",
    type=float,
    default=0.50
)

args = parser.parse_args()


def execute_strategy(strategy, budget):

    start = time.perf_counter()

    total_cost = 0.0
    completed = 0
    attempts = 0

    for task in TASKS:

        if strategy == "adaptive":

            result = execute_with_escalation(
                task,
                budget - total_cost,
                economy=True
            )

            total_cost += result["cost"]
            attempts += len(result["attempts"])

            if result["status"] == "COMPLETED":
                completed += 1

        else:

            model = (
                "opus"
                if strategy == "fixed-opus"
                else select_model(task)
            )

            estimated = estimate_max_cost(
                task,
                model
            )

            if total_cost + estimated > budget:
                continue

            result = run_task(
                task,
                model,
                strategy
            )

            total_cost += result["cost_usd"]
            attempts += 1

            if result["passed"]:
                completed += 1

    return {
        "strategy": strategy,
        "completed": completed,
        "total_tasks": len(TASKS),
        "attempts": attempts,
        "cost": total_cost,
        "success_rate": (
            completed / len(TASKS) * 100
        ),
        "latency": (
            time.perf_counter() - start
        ),
        "cost_per_success": (
            total_cost / completed
            if completed else None
        )
    }


strategies = [
    "fixed-opus",
    "rule-based",
    "adaptive"
]

results = []

for strategy in strategies:

    print(f"\nExecuting: {strategy}")

    results.append(
        execute_strategy(
            strategy,
            args.budget
        )
    )


print("\n--- FINAL COMPARISON ---")

for result in results:

    print(f"\nStrategy: {result['strategy']}")

    print(
        f"Completed: {result['completed']}"
        f"/{result['total_tasks']}"
    )

    print(
        f"Success rate: "
        f"{result['success_rate']:.1f}%"
    )

    print(f"Attempts: {result['attempts']}")

    print(
        f"Total cost: ${result['cost']:.6f}"
    )

    print(
        f"Execution time: "
        f"{result['latency']:.3f}s"
    )

    print(
        f"Cost per success: "
        f"{result['cost_per_success']}"
    )


baseline = results[0]

for result in results[1:]:

    if (
        baseline["cost"] > 0
        and baseline["completed"] == len(TASKS)
        and result["completed"] == len(TASKS)
    ):

        savings = (
            baseline["cost"] - result["cost"]
        ) / baseline["cost"] * 100

        print(
            f"{result['strategy']} "
            f"cost savings: {savings:.2f}%"
        )

    else:

        print(
            f"{result['strategy']}: "
            "Not an equivalent successful workload"
        )
