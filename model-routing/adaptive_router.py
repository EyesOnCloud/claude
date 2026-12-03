import argparse

from config import MODEL_ORDER, WORKFLOW_BUDGET
from tasks import TASKS

from router import select_model

from runner import (
    run_task,
    estimate_max_cost
)


def execute_with_escalation(
    task,
    remaining_budget,
    economy=False,
    inject_failure=False
):

    initial_model = select_model(task)

    # Economy mode is permitted only for
    # low or medium risk tasks.

    if economy and task["risk"] in [
        "low", "medium"
    ]:
        initial_model = "haiku"

    start_index = MODEL_ORDER.index(initial_model)

    available_models = MODEL_ORDER[start_index:]

    spent = 0.0
    attempts = []

    for model in available_models:

        estimated = estimate_max_cost(
            task,
            model
        )

        if spent + estimated > remaining_budget:

            return {
                "task_id": task["id"],
                "status": "BUDGET_EXCEEDED",
                "cost": spent,
                "attempts": attempts
            }

        print(
            f"{task['id']}: "
            f"executing with {model}"
        )

        result = run_task(
            task,
            model,
            "adaptive"
        )

        spent += result["cost_usd"]

        passed = result["passed"]

        # Simulate a failed quality gate once.
        # This does not alter the actual API log.

        injected = (
            inject_failure and not attempts
        )

        if injected:
            passed = False
            print("Injected validation failure")

        attempts.append({
            "model": model,
            "passed": passed,
            "actual_validation": result["passed"],
            "injected_failure": injected,
            "cost": result["cost_usd"]
        })

        if passed:

            return {
                "task_id": task["id"],
                "status": "COMPLETED",
                "model": model,
                "cost": spent,
                "attempts": attempts
            }

        print("Validation failed.")
        print("Attempting model escalation.")

    return {
        "task_id": task["id"],
        "status": "HUMAN_REVIEW_REQUIRED",
        "cost": spent,
        "attempts": attempts
    }


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--budget",
        type=float,
        default=WORKFLOW_BUDGET
    )

    parser.add_argument(
        "--economy",
        action="store_true"
    )

    parser.add_argument(
        "--inject-failure",
        action="store_true"
    )

    args = parser.parse_args()

    total_spend = 0.0

    for task in TASKS:

        result = execute_with_escalation(
            task,
            args.budget - total_spend,
            economy=args.economy,
            inject_failure=(
                args.inject_failure
                and task["id"] == "T03"
            )
        )

        total_spend += result["cost"]

        print(result)
        print()

    print(
        f"Workflow spend: "
        f"${total_spend:.6f}"
    )
