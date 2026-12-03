
from collections import deque


def validate_graph(tasks):

    task_map = {
        task.id: task
        for task in tasks
    }

    if len(task_map) != len(tasks):

        raise ValueError(
            "Duplicate task IDs detected"
        )

    for task in tasks:

        if len(set(task.dependencies)) != len(
            task.dependencies
        ):
            raise ValueError(
                f"Duplicate dependencies in {task.id}"
            )

        for dependency in task.dependencies:

            if dependency not in task_map:

                raise ValueError(
                    f"{task.id} has unknown "
                    f"dependency: {dependency}"
                )

            if dependency == task.id:

                raise ValueError(
                    f"{task.id} depends on itself"
                )

    indegree = {
        task.id: len(task.dependencies)
        for task in tasks
    }

    children = {
        task.id: []
        for task in tasks
    }

    for task in tasks:

        for dependency in task.dependencies:

            children[dependency].append(
                task.id
            )

    ready = deque(
        task_id
        for task_id, count in indegree.items()
        if count == 0
    )

    execution_order = []

    while ready:

        task_id = ready.popleft()

        execution_order.append(task_id)

        for child in children[task_id]:

            indegree[child] -= 1

            if indegree[child] == 0:

                ready.append(child)

    if len(execution_order) != len(tasks):

        raise ValueError(
            "Circular dependency detected"
        )

    return execution_order


def get_execution_layers(tasks):

    validate_graph(tasks)

    remaining = {
        task.id: task
        for task in tasks
    }

    completed = set()

    layers = []

    while remaining:

        ready = [
            task_id
            for task_id, task in remaining.items()
            if all(
                dependency in completed
                for dependency in task.dependencies
            )
        ]

        layers.append(ready)

        completed.update(ready)

        for task_id in ready:

            del remaining[task_id]

    return layers


if __name__ == "__main__":

    from workflow import TASKS

    print("Validating workflow...")

    order = validate_graph(TASKS)

    print("Dependency graph is valid")

    print("\nTopological order:")

    print(" -> ".join(order))

    print("\nExecution layers:")

    for index, layer in enumerate(
        get_execution_layers(TASKS),
        start=1
    ):

        print(
            f"Layer {index}: "
            f"{', '.join(layer)}"
        )
