TASKS = [
    {
        "id": "T01",
        "agent": "classification-agent",
        "complexity": "low",
        "risk": "low",
        "type": "exact",
        "prompt": """
Classify the following TaskFlow request.

"The application crashes whenever I create a
task without a title."

Allowed categories:
- bug
- feature
- documentation

Return JSON containing:
{"category": "..."}
""",
        "expected": {
            "category": "bug"
        }
    },

    {
        "id": "T02",
        "agent": "extraction-agent",
        "complexity": "low",
        "risk": "low",
        "type": "exact",
        "prompt": """
Extract structured information from this request:

"Task 104 is assigned to the engineering team.
Its priority is high and its status is pending."

Return JSON containing:
task_id as an integer,
team as a string,
priority as a string,
status as a string.
""",
        "expected": {
            "task_id": 104,
            "team": "engineering",
            "priority": "high",
            "status": "pending"
        }
    },

    {
        "id": "T03",
        "agent": "development-agent",
        "complexity": "medium",
        "risk": "medium",
        "type": "exact",
        "prompt": """
TaskFlow uses this priority calculation:

Base score = 10
If overdue, add 40.
If blocked, subtract 20.
If customer-facing, add 30.
Clamp the final score between 0 and 100.

Calculate the priority scores for:

A: overdue=True, blocked=False,
   customer_facing=True

B: overdue=False, blocked=True,
   customer_facing=False

C: overdue=True, blocked=True,
   customer_facing=False

D: overdue=False, blocked=False,
   customer_facing=True

Return JSON:
{"A": int, "B": int, "C": int, "D": int}
""",
        "expected": {
            "A": 80,
            "B": 0,
            "C": 30,
            "D": 40
        }
    },

    {
        "id": "T04",
        "agent": "reliability-agent",
        "complexity": "high",
        "risk": "high",
        "type": "findings",
        "prompt": """
Review this TaskFlow notification fixture.

1: def notify(tasks, endpoint):
2:     for task in tasks:
3:         try:
4:             requests.post(endpoint, json=task)
5:         except Exception:
6:             pass
7:     return {"status": "success"}

Identify which of these defects are present:

missing_timeout
missing_rate_limit
swallowed_exception
incorrect_success_reporting
sql_injection

Return JSON:
{"findings": ["defect_id", ...]}
Do not include unsupported findings.
""",
        "expected": {
            "findings": [
                "missing_timeout",
                "missing_rate_limit",
                "swallowed_exception",
                "incorrect_success_reporting"
            ]
        }
    },

    {
        "id": "T05",
        "agent": "security-agent",
        "complexity": "high",
        "risk": "critical",
        "type": "findings",
        "prompt": """
Review this TaskFlow migration fixture.

1: def migrate(task, approved):
2:     logger.info(task["customer_email"])
3:     db.execute("DROP TABLE old_tasks")
4:     return {"status": "completed"}

Policy:
- Customer email addresses must not be logged.
- Destructive operations require approval.
- Migration changes must support rollback.

Identify which violations are visible
in the supplied function:

pii_exposure
approval_not_enforced
rollback_not_implemented_in_function
hardcoded_password
network_timeout

Return JSON:
{"findings": ["violation_id", ...]}
Do not claim anything about unseen code.
""",
        "expected": {
            "findings": [
                "pii_exposure",
                "approval_not_enforced",
                "rollback_not_implemented_in_function"
            ]
        }
    }
]
