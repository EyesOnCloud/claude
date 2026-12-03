
import hashlib
import json
import os

from dataclasses import asdict
from datetime import datetime, timezone


def utc_now():

    return datetime.now(
        timezone.utc
    ).isoformat()


def workflow_fingerprint(
    tasks,
    repository_context,
    mock,
    models
):

    payload = {
        "tasks": [
            asdict(task)
            for task in tasks
        ],
        "repository_context": repository_context,
        "mock": mock,
        "models": models
    }

    encoded = json.dumps(
        payload,
        sort_keys=True
    ).encode("utf-8")

    return hashlib.sha256(
        encoded
    ).hexdigest()


class StateStore:

    def __init__(
        self,
        run_dir,
        tasks,
        fingerprint,
        resume=False
    ):

        self.run_dir = run_dir

        self.run_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.path = (
            self.run_dir / "checkpoint.json"
        )

        if resume:

            if not self.path.exists():

                raise FileNotFoundError(
                    "No checkpoint available"
                )

            self.data = json.loads(
                self.path.read_text(
                    encoding="utf-8"
                )
            )

            if (
                self.data["fingerprint"]
                != fingerprint
            ):

                raise ValueError(
                    "Workflow, model configuration "
                    "or source changed. "
                    "Start a new run."
                )

            self.prepare_resume()

        else:

            if self.path.exists():

                raise FileExistsError(
                    "Run already exists. Use "
                    "--resume or a new run ID."
                )

            self.data = {
                "fingerprint": fingerprint,
                "created_at": utc_now(),
                "updated_at": utc_now(),
                "tasks": {
                    task.id: {
                        "status": "PENDING",
                        "attempts": 0,
                        "retry_cycle_attempts": 0,
                        "output": None,
                        "cost": 0.0,
                        "cost_unknown": False,
                        "usage": {},
                        "session_id": None,
                        "error": None,
                        "history": []
                    }
                    for task in tasks
                }
            }

            self.save()

    def save(self):

        self.data["updated_at"] = utc_now()

        temporary = self.path.with_suffix(
            ".tmp"
        )

        temporary.write_text(
            json.dumps(
                self.data,
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        os.replace(
            temporary,
            self.path
        )

    def task(self, task_id):

        return self.data["tasks"][task_id]

    def update(self, task_id, **values):

        self.task(task_id).update(values)

        self.save()

    def prepare_resume(self):

        for task in self.data["tasks"].values():

            if task["status"] == "COMPLETED":

                continue

            if task["status"] == "RUNNING":

                task["cost_unknown"] = True

                task["history"].append({
                    "status": "INTERRUPTED",
                    "timestamp": utc_now()
                })

            task["status"] = "PENDING"

            task["retry_cycle_attempts"] = 0

            task["error"] = None

        self.save()
