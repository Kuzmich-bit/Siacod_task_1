import json
import random

from my_collections import HashTable
from domain import ProjectPlan, Task


def example_plan():
    plan = ProjectPlan()
    for task_id, duration in [("A", 3), ("B", 2), ("C", 4), ("D", 1)]:
        plan.add_task(Task(task_id, task_id, duration))
    for a, b in [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")]:
        plan.add_dependency(a, b)
    return plan


def random_plan(count=8, seed=None):
    rng = random.Random(seed)
    plan = ProjectPlan()
    ids = [f"T{i + 1}" for i in range(count)]
    for task_id in ids:
        plan.add_task(Task(task_id, task_id, rng.randint(1, 8)))
    for j in range(1, count):
        added = False
        for i in range(max(0, j - 3), j):
            if rng.random() < 0.35:
                plan.add_dependency(ids[i], ids[j])
                added = True
        if not added and rng.random() < 0.7:
            plan.add_dependency(ids[rng.randrange(j)], ids[j])
    return plan


def save_plan(plan, positions, path):
    data = {
        "tasks": [{"id": t.id, "name": t.name, "duration": t.duration} for t in plan.tasks()],
        "dependencies": [list(d) for d in plan.dependencies()],
        "positions": [{"id": v, "x": x, "y": y}
                      for v, (x, y) in positions.items() if v in plan],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_plan(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    plan, positions = ProjectPlan(), HashTable()
    try:
        for t in data["tasks"]:
            task_id = str(t["id"])
            plan.add_task(Task(task_id, str(t.get("name", task_id)), t["duration"]))
        for a, b in data["dependencies"]:
            plan.add_dependency(str(a), str(b))
        for p in data.get("positions", []):
            if str(p["id"]) in plan:
                positions[str(p["id"])] = (p["x"], p["y"])
    except (KeyError, TypeError, ValueError) as e:
        raise ValueError(f"Неверный формат файла: {e}")
    return plan, positions