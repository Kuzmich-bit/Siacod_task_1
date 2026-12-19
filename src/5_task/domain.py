from my_collections import HashTable
from graph_algorithms import DirectedGraph


class Task:
    def __init__(self, id, name, duration):
        self.id = id
        self.name = name
        if duration < 0:
            raise ValueError("Длительность меньше 0")
        self.duration = duration


class ProjectPlan:
    def __init__(self):
        self.table = HashTable()
        self.order = []
        self.deps = []

    def __contains__(self, task_id):
        return task_id in self.table

    def add_task(self, task: Task):
        if task.id in self.table:
            raise ValueError(f"Работа «{task.id}» уже существует")
        self.table[task.id] = task
        self.order.append(task.id)

    def remove_task(self, task_id):
        self.get_task(task_id)
        new_deps = []
        for d in self.deps:
            if d[0] != task_id and d[1] != task_id:
                new_deps.append(d)
        self.deps = new_deps
        self.table.remove(task_id)
        self.order.remove(task_id)

    def get_task(self, task_id):
        if task_id not in self.table:
            raise KeyError(f"Нет работы «{task_id}»")
        return self.table[task_id]

    def set_duration(self, task_id, duration):
        if duration < 0:
            raise ValueError("Длительность не может быть отрицательной")
        self.get_task(task_id).duration = duration

    def rename_task(self, task_id, name):
        self.get_task(task_id).name = name

    def tasks(self):
        result = []
        for i in self.order:
            result.append(self.table[i])
        return result

    def task_ids(self):
        return list(self.order)

    def next_free_id(self, prefix="T"):
        n = len(self.order) + 1
        while f"{prefix}{n}" in self.table:
            n += 1
        return f"{prefix}{n}"

    def has_dependency(self, a, b):
        return (a, b) in self.deps

    def add_dependency(self, a, b):
        self.get_task(a)
        self.get_task(b)
        if (a, b) not in self.deps:
            self.deps.append((a, b))

    def remove_dependency(self, a, b):
        if (a, b) in self.deps:
            self.deps.remove((a, b))

    def dependencies(self):
        return list(self.deps)

    def clear(self):
        self.__init__()


def build_graph(plan: ProjectPlan):
    graph = DirectedGraph()
    for task_id in plan.task_ids():
        graph.add_vertex(task_id)
    for a, b in plan.dependencies():
        graph.add_edge(a, b)
    return graph