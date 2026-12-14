from dataclasses import dataclass

from my_collections import HashTable
from graph_algorithms import DirectedGraph


@dataclass
class Task:
    id: str
    name: str
    duration: float = 1

    def __post_init__(self):
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("Идентификатор работы должен быть непустой строкой")
        if self.duration < 0:
            raise ValueError("Длительность не может быть отрицательной")


class ProjectPlan:
    def __init__(self):
        self._tasks = HashTable()
        self._order = []
        self._deps = []

    def __len__(self):
        return len(self._order)

    def __contains__(self, task_id):
        return task_id in self._tasks

    def add_task(self, task: Task):
        if task.id in self._tasks:
            raise ValueError(f"Работа «{task.id}» уже существует")
        self._tasks[task.id] = task
        self._order.append(task.id)

    def remove_task(self, task_id):
        task = self.get_task(task_id)
        removed = [d for d in self._deps if task_id in d]
        self._deps = [d for d in self._deps if task_id not in d]
        del self._tasks[task_id]
        self._order.remove(task_id)
        return task, removed

    def get_task(self, task_id) -> Task:
        if task_id not in self._tasks:
            raise KeyError(f"Нет работы «{task_id}»")
        return self._tasks[task_id]

    def set_duration(self, task_id, duration):
        if duration < 0:
            raise ValueError("Длительность не может быть отрицательной")
        self.get_task(task_id).duration = duration

    def rename_task(self, task_id, name):
        self.get_task(task_id).name = name

    def tasks(self):
        return [self._tasks[i] for i in self._order]

    def task_ids(self):
        return list(self._order)

    def next_free_id(self, prefix="T"):
        n = len(self._order) + 1
        while f"{prefix}{n}" in self._tasks:
            n += 1
        return f"{prefix}{n}"

    def has_dependency(self, a, b):
        return (a, b) in self._deps

    def add_dependency(self, a, b):
        self.get_task(a)
        self.get_task(b)
        if (a, b) in self._deps:
            return False
        self._deps.append((a, b))
        return True

    def remove_dependency(self, a, b):
        if (a, b) not in self._deps:
            return False
        self._deps.remove((a, b))
        return True

    def dependencies(self):
        return list(self._deps)

    def clear(self):
        self.__init__()


def build_graph(plan: ProjectPlan) -> DirectedGraph:
    graph = DirectedGraph()
    for task_id in plan.task_ids():
        graph.add_vertex(task_id)
    for a, b in plan.dependencies():
        graph.add_edge(a, b)
    return graph