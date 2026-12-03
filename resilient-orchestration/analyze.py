
import argparse
import json

from collections import Counter

from config import RUNS_DIR


def analyze_run(path):

    data = json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )

    tasks = data["tasks"]

    statuses = Counter(
        task["status"]
        for task in tasks.values()
    )

    attempts = sum(
        task["attempts"]
        for task in tasks.values()
    )

    repeated_attempts = sum(
        max(0, task["attempts"] - 1)
        for task in tasks.values()
    )

    cost = sum(
        task["cost"]
        for task in tasks.values()
    )

    completed = statuses["COMPLETED"]

    total = len(tasks)

    completion_rate = (
        completed / total * 100
        if total
        else 0
    )

    return {
        "run_id": path.parent.name,
        "mode": data.get("mode", "UNKNOWN"),
        "completed": completed,
        "failed": statuses["FAILED"],
        "blocked": statuses["BLOCKED"],
        "attempts": attempts,
        "repeated_attempts": repeated_attempts,
        "completion_rate": completion_rate,
        "last_run_latency": data.get(
            "last_run_latency",
            0
        ),
        "known_cost": cost,
        "cost_unknown": any(
            task["cost_unknown"]
            for task in tasks.values()
        )
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--run-id"
    )

    args = parser.parse_args()

    print("\n--- ORCHESTRATION ANALYTICS ---\n")

    results = []

    for path in sorted(
        RUNS_DIR.glob("*/checkpoint.json")
    ):

        if (
            args.run_id
            and path.parent.name != args.run_id
        ):

            continue

        result = analyze_run(path)

        results.append(result)

        print(
            f"{result['run_id']:20} | "
            f"{result['mode']:4} | "
            f"Success: "
            f"{result['completion_rate']:6.1f}% | "
            f"Attempts: {result['attempts']:2} | "
            f"Repeated: "
            f"{result['repeated_attempts']:2} | "
            f"Last run: "
            f"{result['last_run_latency']:.3f}s | "
            f"Known cost: "
            f"${result['known_cost']:.6f}"
        )

        if result["cost_unknown"]:

            print(
                "  Warning: Cost accounting "
                "may be incomplete."
            )

    output_file = (
        RUNS_DIR / "analytics.json"
    )

    output_file.write_text(
        json.dumps(
            results,
            indent=2
        ),
        encoding="utf-8"
    )

    print(
        f"\nAnalytics saved: {output_file}"
    )


if __name__ == "__main__":

    main()
