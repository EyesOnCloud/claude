
import asyncio
import time

from agents import (
    execute_agent,
    RetryableAgentError,
    PermanentAgentError
)

from config import (
    MAX_RETRIES,
    INITIAL_BACKOFF_SECONDS,
    TASK_TIMEOUT_SECONDS,
    TERMINAL_STATES
)

from graph import validate_graph

from state import utc_now


class Orchestrator:

    def __init__(
        self,
        tasks,
        store,
        repository_context,
        concurrency=3,
        mock=False,
        fail_once=None,
        fail_always=None,
        timeout_task=None,
        timeout=TASK_TIMEOUT_SECONDS
    ):

        validate_graph(tasks)

        if concurrency < 1:

            raise ValueError(
                "Concurrency must be positive"
            )

        self.tasks = tasks

        self.store = store

        self.repository_context = (
            repository_context
        )

        self.concurrency = concurrency

        self.mock = mock

        self.fail_once = fail_once

        self.fail_always = fail_always

        self.timeout_task = timeout_task

        self.timeout = timeout

        self.injected = set()

    def log(self, message):

        print(
            f"[{utc_now()}] {message}",
            flush=True
        )

    def dependencies_completed(self, task):

        return all(
            self.store.task(dep)["status"]
            == "COMPLETED"
            for dep in task.dependencies
        )

    def dependencies_failed(self, task):

        return any(
            self.store.task(dep)["status"]
            in {"FAILED", "BLOCKED"}
            for dep in task.dependencies
        )

    def get_dependency_outputs(self, task):

        return {
            dep: self.store.task(dep)["output"]
            for dep in task.dependencies
        }

    async def invoke(self, task):

        if task.id == self.fail_always:

            raise RetryableAgentError(
                "Injected persistent failure"
            )

        if (
            task.id == self.fail_once
            and task.id not in self.injected
        ):

            self.injected.add(task.id)

            raise RetryableAgentError(
                "Injected transient failure"
            )

        if task.id == self.timeout_task:

            await asyncio.sleep(
                self.timeout + 1
            )

        return await execute_agent(
            task=task,
            dependency_outputs=(
                self.get_dependency_outputs(task)
            ),
            repository_context=(
                self.repository_context
            ),
            mock=self.mock
        )

    async def run_task(self, task):

        for attempt in range(
            1,
            MAX_RETRIES + 2
        ):

            current = self.store.task(task.id)

            total_attempts = (
                current["attempts"] + 1
            )

            self.store.update(
                task.id,
                status="RUNNING",
                attempts=total_attempts,
                retry_cycle_attempts=attempt
            )

            self.log(
                f"START {task.id} "
                f"{task.agent} "
                f"model={task.model} "
                f"attempt={attempt}"
            )

            started = time.perf_counter()

            retryable = True

            try:

                result = await asyncio.wait_for(
                    self.invoke(task),
                    timeout=self.timeout
                )

                current = self.store.task(
                    task.id
                )

                history = current["history"]

                history.append({
                    "attempt": total_attempts,
                    "status": "COMPLETED",
                    "timestamp": utc_now(),
                    "latency": result["latency"],
                    "cost": result["cost"]
                })

                reported_cost = result["cost"]

                self.store.update(
                    task.id,
                    status="COMPLETED",
                    output=result["output"],
                    cost=(
                        current["cost"]
                        + (reported_cost or 0.0)
                    ),
                    cost_unknown=(
                        current["cost_unknown"]
                        or reported_cost is None
                    ),
                    usage=result["usage"],
                    session_id=result["session_id"],
                    error=None,
                    history=history
                )

                self.log(
                    f"COMPLETED {task.id} "
                    f"latency={result['latency']}s"
                )

                return

            except asyncio.TimeoutError:

                error = "Task execution timed out"

            except RetryableAgentError as exc:

                error = str(exc)

            except PermanentAgentError as exc:

                error = str(exc)

                retryable = False

            except Exception as exc:

                error = (
                    f"{type(exc).__name__}: {exc}"
                )

                retryable = False

            current = self.store.task(task.id)

            history = current["history"]

            history.append({
                "attempt": total_attempts,
                "status": "FAILED_ATTEMPT",
                "timestamp": utc_now(),
                "error": error,
                "latency": round(
                    time.perf_counter() - started,
                    3
                )
            })

            will_retry = (
                retryable
                and attempt <= MAX_RETRIES
            )

            self.store.update(
                task.id,
                status=(
                    "RETRYING"
                    if will_retry
                    else "FAILED"
                ),
                error=error,
                history=history,
                cost_unknown=(
                    current["cost_unknown"]
                    or not self.mock
                )
            )

            if not will_retry:

                self.log(
                    f"FAILED {task.id}: {error}"
                )

                return

            delay = (
                INITIAL_BACKOFF_SECONDS
                * 2 ** (attempt - 1)
            )

            self.log(
                f"RETRY {task.id} "
                f"in {delay}s: {error}"
            )

            await asyncio.sleep(delay)

    async def run(self):

        active = {}

        started = time.perf_counter()

        try:

            while True:

                for task in self.tasks:

                    current = self.store.task(
                        task.id
                    )

                    if current["status"] != "PENDING":

                        continue

                    if self.dependencies_failed(task):

                        self.store.update(
                            task.id,
                            status="BLOCKED",
                            error=(
                                "Prerequisite task failed"
                            )
                        )

                        self.log(
                            f"BLOCKED {task.id}"
                        )

                for task in self.tasks:

                    if len(active) >= self.concurrency:

                        break

                    if task.id in active:

                        continue

                    if (
                        self.store.task(task.id)["status"]
                        != "PENDING"
                    ):

                        continue

                    if not self.dependencies_completed(
                        task
                    ):

                        continue

                    active[task.id] = (
                        asyncio.create_task(
                            self.run_task(task)
                        )
                    )

                if not active:

                    statuses = [
                        self.store.task(task.id)["status"]
                        for task in self.tasks
                    ]

                    if all(
                        status in TERMINAL_STATES
                        for status in statuses
                    ):

                        break

                    raise RuntimeError(
                        "Scheduler cannot make progress"
                    )

                done, _ = await asyncio.wait(
                    active.values(),
                    return_when=(
                        asyncio.FIRST_COMPLETED
                    )
                )

                for task_id, future in list(
                    active.items()
                ):

                    if future in done:

                        await future

                        del active[task_id]

        finally:

            for future in active.values():

                future.cancel()

            if active:

                await asyncio.gather(
                    *active.values(),
                    return_exceptions=True
                )

        elapsed = round(
            time.perf_counter() - started,
            3
        )

        self.store.data["last_run_latency"] = (
            elapsed
        )

        self.store.save()

        return elapsed
