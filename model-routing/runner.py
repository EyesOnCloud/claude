import json
import time

from datetime import datetime, timezone
from anthropic import Anthropic

from config import (
    MODELS,
    MAX_OUTPUT_TOKENS,
    SYSTEM_PROMPT
)

client = Anthropic(
    timeout=120.0,
    max_retries=0
)


def calculate_cost(model_name, input_tokens,
                   output_tokens):

    pricing = MODELS[model_name]

    input_cost = (
        input_tokens *
        pricing["input_price"]
    ) / 1_000_000

    output_cost = (
        output_tokens *
        pricing["output_price"]
    ) / 1_000_000

    return input_cost + output_cost


def validate_response(task, response_text):

    response_text = response_text.strip()
    if response_text.startswith("```") and response_text.endswith("```"):
        response_text = "\n".join(
            response_text.splitlines()[1:-1]
        ).strip()
    try:
        response = json.loads(response_text)
    except json.JSONDecodeError:
        return False, "Invalid JSON response"

    if not isinstance(response, dict):
        return False, "Expected a JSON object"

    expected = task["expected"]

    if task["type"] == "findings":

        if set(response) != {"findings"}:
            return False, "Unexpected response fields"

        findings = response["findings"]

        if not isinstance(findings, list):
            return False, "Findings must be a list"

        if not all(isinstance(x, str)
                   for x in findings):
            return False, "Invalid finding type"

        actual = set(findings)
        required = set(expected["findings"])

        missing = required - actual
        unsupported = actual - required

        if missing or unsupported:
            return False, (
                f"Missing: {sorted(missing)}; "
                f"Unsupported: {sorted(unsupported)}"
            )

        if len(findings) != len(actual):
            return False, "Duplicate findings"

        return True, "All required findings verified"

    if set(response) != set(expected):
        return False, "Unexpected or missing fields"

    for key, value in expected.items():

        if type(response[key]) is not type(value):
            return False, f"Incorrect type: {key}"

        if response[key] != value:
            return False, f"Incorrect value: {key}"

    return True, "Acceptance criteria satisfied"


def estimate_max_cost(task, model_name):

    count = client.messages.count_tokens(
        model=MODELS[model_name]["id"],
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": task["prompt"]
            }
        ]
    )

    return calculate_cost(
        model_name,
        count.input_tokens,
        MAX_OUTPUT_TOKENS
    )

def build_output_schema(task):

    properties = {}

    for key, value in task["expected"].items():

        if isinstance(value, list):
            properties[key] = {
                "type": "array",
                "items": {"type": "string"}
            }

        elif isinstance(value, int):
            properties[key] = {
                "type": "integer"
            }

        else:
            properties[key] = {
                "type": "string"
            }

    return {
        "type": "object",
        "properties": properties,
        "required": list(properties.keys()),
        "additionalProperties": False
    }

def run_task(task, model_name, strategy="benchmark"):

    start = time.perf_counter()

    response = client.messages.create(
        model=MODELS[model_name]["id"],
        max_tokens=MAX_OUTPUT_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": task["prompt"]
            }
        ],
        output_config={
            "format": {
                "type": "json_schema",
                "schema": build_output_schema(task)
            }
        }
    )

    latency = time.perf_counter() - start

    response_text = "".join(
        block.text
        for block in response.content
        if block.type == "text"
    )

    input_tokens = response.usage.input_tokens

    output_tokens = response.usage.output_tokens

    cost = calculate_cost(
        model_name,
        input_tokens,
        output_tokens
    )

    passed, reason = validate_response(
        task,
        response_text
    )

    result = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "strategy": strategy,
        "task_id": task["id"],
        "agent": task["agent"],
        "model": model_name,
        "model_id": response.model,
        "complexity": task["complexity"],
        "risk": task["risk"],
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_seconds": round(latency, 3),
        "cost_usd": cost,
        "passed": passed,
        "validation_reason": reason,
        "stop_reason": response.stop_reason,
        "response": response_text
    }

    with open(
        "results.jsonl",
        "a",
        encoding="utf-8"
    ) as log_file:
        log_file.write(json.dumps(result) + "\n")

    return result


if __name__ == "__main__":

    from tasks import TASKS

    result = run_task(TASKS[0], "haiku")

    print(json.dumps(result, indent=2))
