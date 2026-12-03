import argparse
import statistics
from collections import defaultdict

from config import MODELS
from tasks import TASKS
from runner import run_task, estimate_max_cost


parser = argparse.ArgumentParser()

parser.add_argument(
    "--runs",
    type=int,
    default=1
)

parser.add_argument(
    "--budget",
    type=float,
    default=0.50
)

args = parser.parse_args()

results = []
spent = 0.0

for repetition in range(args.runs):

    print(f"\nBenchmark run {repetition + 1}")

    for task in TASKS:

        for model_name in MODELS:

            estimated = estimate_max_cost(
                task,
                model_name
            )

            if spent + estimated > args.budget:
                print("Skipping: budget limit")
                continue

            result = run_task(
                task,
                model_name,
                "benchmark"
            )

            results.append(result)
            spent += result["cost_usd"]

            print(
                f"{task['id']} | "
                f"{model_name:7} | "
                f"pass={result['passed']} | "
                f"{result['latency_seconds']}s | "
                f"${result['cost_usd']:.6f}"
            )


grouped = defaultdict(list)

for result in results:
    grouped[result["model"]].append(result)


print("\n--- MODEL COMPARISON ---")

for model_name, records in grouped.items():

    passed = sum(r["passed"] for r in records)

    total_cost = sum(
        r["cost_usd"] for r in records
    )

    average_latency = statistics.mean(
        r["latency_seconds"] for r in records
    )

    print(f"\nModel: {model_name}")
    print(f"Tasks: {len(records)}")
    print(f"Passed: {passed}")

    print(
        f"Success rate: "
        f"{passed / len(records) * 100:.1f}%"
    )

    print(
        f"Average latency: "
        f"{average_latency:.3f}s"
    )

    print(f"Total cost: ${total_cost:.6f}")

    if passed:
        print(
            f"Cost per successful task: "
            f"${total_cost / passed:.6f}"
        )

print(f"\nTotal benchmark spend: ${spent:.6f}")

if len(results) != args.runs * len(TASKS) * len(MODELS):
    print("WARNING: Incomplete benchmark comparison.")
