from tasks import TASKS
from config import WORKFLOW_BUDGET

from runner import (
    run_task,
    estimate_max_cost
)


def select_model(task):

    if task["risk"] in ["high", "critical"]:
        return "opus"

    if task["complexity"] == "high":
        return "opus"

    if task["complexity"] == "medium":
        return "sonnet"

    return "haiku"


def main():

    total_cost = 0.0

    for task in TASKS:

        model = select_model(task)

        print(
            f"\nTask: {task['id']}\n"
            f"Agent: {task['agent']}\n"
            f"Complexity: {task['complexity']}\n"
            f"Risk: {task['risk']}\n"
            f"Selected model: {model}"
        )

        estimated = estimate_max_cost(task, model)

        if total_cost + estimated > WORKFLOW_BUDGET:
            print("Task blocked: budget limit")
            continue

        result = run_task(
            task,
            model,
            "rule-based"
        )

        total_cost += result["cost_usd"]

        print(f"Passed: {result['passed']}")
        print(f"Cost: ${result['cost_usd']:.6f}")
        print(result["validation_reason"])

    print(f"\nTotal cost: ${total_cost:.6f}")


if __name__ == "__main__":
    main()
