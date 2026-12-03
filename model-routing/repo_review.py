import json
from pathlib import Path

from tasks import TASKS

from runner import (
    run_task,
    estimate_max_cost
)

from config import MODELS


source_file = (
    Path(__file__).resolve().parent.parent
    / "app"
    / "notify.py"
)

source = source_file.read_text(
    encoding="utf-8"
)

numbered_source = "\n".join(
    f"{i}: {line}"
    for i, line in enumerate(
        source.splitlines(),
        start=1
    )
)

review_task = {
    "id": "R01",
    "agent": "repository-review-agent",
    "complexity": "high",
    "risk": "high",
    "type": "findings",
    "prompt": f"""
Review the supplied TaskFlow source code.

<source>
{numbered_source}
</source>

Examine outbound notification reliability.

Look for missing timeouts, retry problems,
exception handling and incorrect success reports.

Return JSON:
{{
    "findings": ["defect_id", ...],
    "evidence": [
        {{
            "defect_id": "...",
            "line": 1,
            "explanation": "..."
        }}
    ]
}}

Every finding must cite a source line.
Do not invent defects or claim knowledge
of files that were not provided.
""",

    # Actual repository evidence must be
    # verified by the participant.

    "expected": {
        "findings": []
    }
}


for model in MODELS:

    result = run_task(
        review_task,
        model,
        "repo-review"
    )

    # The controlled fixture validator is not
    # applicable to this open-ended task.

    report = {
        "model": result["model"],
        "cost": result["cost_usd"],
        "latency": result["latency_seconds"],
        "response": result["response"],
        "review_status": "PENDING_HUMAN_REVIEW"
    }

    print(json.dumps(report, indent=2))

    Path(f"review-{model}.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )
