import sys

from my_collections import HashTable
from domain import ProjectPlan, Task
from scheduling import SchedulingService


def make_plan(tasks, dependencies):
    plan = ProjectPlan()
    for task_id, duration in tasks:
        plan.add_task(Task(task_id, task_id, duration))
    for a, b in dependencies:
        plan.add_dependency(a, b)
    return plan


def show(plan):
    outcome = SchedulingService().calculate(plan)
    if not outcome.is_valid:
        print("Найден цикл:", " -> ".join(outcome.cycle + [outcome.cycle[0]]))
        return
    s = outcome.schedule
    print("Топологический порядок:", s.order)
    print("Слои:", s.layers)
    print("Работа  ES  EF  LS  LF  резерв")
    for v in s.order:
        t = s.timing[v]
        print(f"{v:<7} {t.es:>2}  {t.ef:>2}  {t.ls:>2}  {t.lf:>2}  {t.slack:>5}")
    print("Критический путь:", " -> ".join(s.critical_path))
    print("Длительность проекта:", s.duration)
    print("Параллельно:")
    for seg in s.segments:
        if len(seg.tasks) >= 2:
            print(f"  [{seg.start}, {seg.end}): {seg.tasks}")
    print("Максимум одновременных работ:", s.peak)


def demo_hash_table():
    table = HashTable(verbose=True)
    for i in range(10):
        table[f"key{i}"] = i
    print("Размер:", len(table), "key7 =", table["key7"])


def console_demo():
    print("=== Хеш-таблица ===")
    demo_hash_table()

    print("\n=== Обычный проект ===")
    show(make_plan([("A", 3), ("B", 2), ("C", 4), ("D", 1)],
                   [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")]))

    print("\n=== Проект с циклом ===")
    show(make_plan([("A", 1), ("B", 2), ("C", 3), ("D", 1)],
                   [("A", "B"), ("B", "C"), ("C", "B"), ("C", "D")]))


if __name__ == "__main__":
    if "--console" in sys.argv:
        console_demo()
    else:
        from UI import App
        App().mainloop()