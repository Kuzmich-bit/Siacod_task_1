import math
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

from my_collections import HashTable, HashSet
from graph_algorithms import KahnSorter
from domain import Task, build_graph
from scheduling import SchedulingService
from persistence import example_plan, random_plan, save_plan, load_plan

R = 26
RED, ORANGE, BLUE, GREEN, GRAY = "#dc2626", "#ea580c", "#2563eb", "#16a34a", "#888888"


def fmt(x):
    return f"{x:g}"


def edge_key(a, b):
    return f"{a}->{b}"


def distance_to_segment(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    length = dx * dx + dy * dy
    t = 0 if length == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / length))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


class LayeredLayout:
    def arrange(self, plan):
        layers = list(KahnSorter().sort(build_graph(plan)).layers)
        placed = HashSet(v for layer in layers for v in layer)
        rest = [v for v in plan.task_ids() if v not in placed]
        if rest:
            layers.append(rest)
        positions = HashTable()
        for i, layer in enumerate(layers):
            for j, v in enumerate(layer):
                positions[v] = (70 + i * 130, 60 + j * 85)
        return positions


class App(tk.Tk):
    def __init__(self, service=None, layouter=None):
        super().__init__()
        self.title("Планировщик проекта")
        self.geometry("1100x780")
        self.service = service or SchedulingService()
        self.layouter = layouter or LayeredLayout()

        self.plan = example_plan()
        self.positions = self.layouter.arrange(self.plan)
        self.outcome = None
        self.selected = None
        self.mode = "select"
        self.edge_source = None
        self.drag_node = None

        self.build_widgets()
        self.refresh()

    # ---------------------------------------------------------------- виджеты

    def build_widgets(self):
        bar = tk.Frame(self)
        bar.pack(side=tk.TOP, fill=tk.X, padx=6, pady=4)
        buttons = [("Новый", self.new_plan), ("Добавить работу", self.add_task),
                   ("Зависимость", self.start_edge), ("Изменить", self.edit_selected),
                   ("Удалить", self.delete_selected), ("Расставить", self.relayout),
                   ("Случайный", self.make_random), ("Открыть", self.open_file),
                   ("Сохранить", self.save_file)]
        for text, command in buttons:
            tk.Button(bar, text=text, command=command).pack(side=tk.LEFT, padx=2)

        self.info = tk.Label(self, anchor="w", font=("Arial", 11, "bold"))
        self.info.pack(side=tk.BOTTOM, fill=tk.X, padx=6, pady=4)
        tk.Label(self, anchor="w", fg="#666", text=(
            "Красный — критический путь, оранжевый — цикл. На диаграмме: жёлтый фон — "
            "работы идут параллельно, серая полоса — запас времени."
        )).pack(side=tk.BOTTOM, fill=tk.X, padx=6)
        self.hint = tk.Label(self, anchor="w", fg="#666")
        self.hint.pack(side=tk.BOTTOM, fill=tk.X, padx=6)

        panes = tk.PanedWindow(self, orient=tk.VERTICAL, sashrelief=tk.RAISED)
        panes.pack(fill=tk.BOTH, expand=True)
        self.graph = tk.Canvas(panes, bg="white", height=420)
        self.gantt = tk.Canvas(panes, bg="white", height=260)
        panes.add(self.graph, stretch="always")
        panes.add(self.gantt)

        self.graph.bind("<Button-1>", self.on_press)
        self.graph.bind("<B1-Motion>", self.on_drag)
        self.graph.bind("<ButtonRelease-1>", self.on_release)
        self.graph.bind("<Double-Button-1>", self.on_double)
        self.gantt.bind("<Configure>", lambda e: self.draw_gantt())
        self.bind("<Delete>", lambda e: self.delete_selected())
        self.bind("<Escape>", lambda e: self.cancel_mode())
        self.set_hint()

    def set_hint(self):
        if self.mode == "edge":
            text = "Кликните работу, которая нужна РАНЬШЕ, затем работу, которая от неё зависит (Esc — отмена)"
        else:
            text = "Перетаскивайте работы мышью. Двойной клик — изменить, Delete — удалить выбранное"
        self.hint.config(text=text)

    # ------------------------------------------------------------ перерисовка

    def refresh(self):
        for v in self.plan.task_ids():
            if v not in self.positions:
                self.positions[v] = self.free_spot()
        self.outcome = self.service.calculate(self.plan)
        self.draw_graph()
        self.draw_gantt()
        self.update_info()

    def free_spot(self):
        taken = list(self.positions.values())
        for row in range(30):
            for col in range(10):
                x, y = 70 + col * 110, 60 + row * 90
                if all((x - px) ** 2 + (y - py) ** 2 > (2 * R) ** 2 for px, py in taken):
                    return (x, y)
        return (70, 60)

    def update_info(self):
        o = self.outcome
        name = lambda v: self.plan.get_task(v).name
        if not o.is_valid:
            names = [name(v) for v in o.cycle]
            self.info.config(fg=ORANGE, text="Есть цикл, расчёт невозможен: " + " → ".join(names + names[:1]))
        elif not o.schedule.order:
            self.info.config(fg="black", text="Добавьте работы")
        else:
            s = o.schedule
            self.info.config(fg="black", text=(
                f"Проект завершится через {fmt(s.duration)}  |  Критический путь: "
                + " → ".join(name(v) for v in s.critical_path)
                + f"  |  Максимум одновременных работ: {s.peak}"))

    def edge_path(self, a, b):
        x1, y1 = self.positions[a]
        x2, y2 = self.positions[b]
        d = math.hypot(x2 - x1, y2 - y1) or 1
        ux, uy = (x2 - x1) / d, (y2 - y1) / d
        nx, ny = -uy, ux
        blocked = any(distance_to_segment(*self.positions[v], x1, y1, x2, y2) < R + 4
                      for v in self.plan.task_ids() if v != a and v != b)
        if blocked:
            mx, my = (x1 + x2) / 2 + nx * 45, (y1 + y2) / 2 + ny * 45
            return [*self.trim(x1, y1, mx, my), mx, my, *self.trim(x2, y2, mx, my)]
        off = 7 if self.plan.has_dependency(b, a) else 0
        return [x1 + ux * R + nx * off, y1 + uy * R + ny * off,
                x2 - ux * R + nx * off, y2 - uy * R + ny * off]

    @staticmethod
    def trim(px, py, qx, qy):
        d = math.hypot(qx - px, qy - py) or 1
        return px + (qx - px) / d * R, py + (qy - py) / d * R

    def draw_graph(self):
        c = self.graph
        c.delete("all")
        o = self.outcome
        sched = o.schedule
        cycle = o.cycle or []
        cycle_nodes = HashSet(cycle)
        cycle_edges = HashSet(edge_key(cycle[i], cycle[(i + 1) % len(cycle)]) for i in range(len(cycle)))
        crit_nodes = HashSet(sched.critical_tasks if sched else [])
        crit_edges = HashSet(edge_key(a, b) for a, b in (sched.critical_edges if sched else []))

        for a, b in self.plan.dependencies():
            key = edge_key(a, b)
            color, width = GRAY, 2
            if key in crit_edges:
                color, width = RED, 4
            if key in cycle_edges:
                color, width = ORANGE, 4
            if self.selected == ("edge", (a, b)):
                color, width = BLUE, 4
            if a == b:
                x, y = self.positions[a]
                c.create_oval(x - 14, y - R - 22, x + 14, y - R + 6, outline=color, width=width)
            else:
                c.create_line(*self.edge_path(a, b), fill=color, width=width, smooth=True,
                              arrow=tk.LAST, arrowshape=(12, 14, 5))

        for v in self.plan.task_ids():
            x, y = self.positions[v]
            task = self.plan.get_task(v)
            fill, outline, width = "#dbeafe", "#3b82f6", 2
            if v in crit_nodes:
                fill, outline = "#fee2e2", RED
            if v in cycle_nodes:
                fill, outline = "#ffedd5", ORANGE
            if self.selected == ("node", v):
                outline, width = BLUE, 4
            if self.edge_source == v:
                outline, width = GREEN, 4
            c.create_oval(x - R, y - R, x + R, y + R, fill=fill, outline=outline, width=width)
            c.create_text(x, y - 6, text=task.name[:8], font=("Arial", 9, "bold"))
            c.create_text(x, y + 9, text=fmt(task.duration), font=("Arial", 9))
            if sched:
                t = sched.timing[v]
                c.create_text(x, y + R + 11, text=f"{fmt(t.es)}–{fmt(t.ef)}",
                              fill="#555", font=("Arial", 8))

    def draw_gantt(self):
        c = self.gantt
        c.delete("all")
        o = self.outcome
        if o is None:
            return
        w, h = c.winfo_width(), c.winfo_height()
        if not o.is_valid:
            c.create_text(w / 2, h / 2, fill=ORANGE, font=("Arial", 12),
                          text="Диаграмма недоступна: в зависимостях есть цикл")
            return
        s = o.schedule
        if not s.order:
            return

        left, right, top = 120, 20, 28
        total = s.duration or 1
        scale = (w - left - right) / total
        rows = sorted(s.order, key=lambda v: s.timing[v].es)
        row_h = max(12, min(30, (h - top - 8) / len(rows)))
        bottom = top + len(rows) * row_h
        x_of = lambda t: left + t * scale

        for seg in s.segments:
            if len(seg.tasks) >= 2:
                c.create_rectangle(x_of(seg.start), top - 4, x_of(seg.end), bottom,
                                   fill="#fef3c7", outline="")

        step = 1
        for step in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000):
            if total / step <= 12:
                break
        k = 0
        while k * step <= total + 1e-9:
            x = x_of(k * step)
            c.create_line(x, top - 4, x, bottom, fill="#e5e7eb")
            c.create_text(x, top - 14, text=fmt(k * step), font=("Arial", 8))
            k += 1

        for i, v in enumerate(rows):
            y = top + i * row_h
            t = s.timing[v]
            c.create_text(8, y + row_h / 2, text=self.plan.get_task(v).name[:14],
                          anchor="w", font=("Arial", 9))
            color = RED if t.critical else "#3b82f6"
            if t.ef > t.es:
                if t.slack > 0:
                    c.create_rectangle(x_of(t.ef), y + row_h * 0.3, x_of(t.lf), y + row_h * 0.7,
                                       fill="#e5e7eb", outline="#9ca3af")
                c.create_rectangle(x_of(t.es), y + 3, x_of(t.ef), y + row_h - 3,
                                   fill=color, outline="")
            else:
                x, m = x_of(t.es), row_h / 2
                c.create_polygon(x, y + 3, x + m - 3, y + m, x, y + row_h - 3, x - m + 3, y + m,
                                 fill=color, outline="")

    # ---------------------------------------------------------------- мышь

    def node_at(self, x, y):
        for v in reversed(self.plan.task_ids()):
            cx, cy = self.positions[v]
            if (x - cx) ** 2 + (y - cy) ** 2 <= R * R:
                return v
        return None

    def edge_at(self, x, y):
        for a, b in self.plan.dependencies():
            if a == b:
                cx, cy = self.positions[a]
                if abs(math.hypot(x - cx, y - (cy - R - 8)) - 14) <= 5:
                    return (a, b)
            else:
                p = self.edge_path(a, b)
                if any(distance_to_segment(x, y, *p[i:i + 4]) <= 6 for i in range(0, len(p) - 2, 2)):
                    return (a, b)
        return None

    def on_press(self, e):
        node = self.node_at(e.x, e.y)
        if self.mode == "edge":
            if node is None:
                return
            if self.edge_source is None:
                self.edge_source = node
                self.draw_graph()
            else:
                self.plan.add_dependency(self.edge_source, node)
                self.cancel_mode()
                self.refresh()
            return
        if node is not None:
            self.selected = ("node", node)
            self.drag_node = node
        else:
            edge = self.edge_at(e.x, e.y)
            self.selected = ("edge", edge) if edge else None
        self.draw_graph()

    def on_drag(self, e):
        if self.drag_node is not None:
            self.positions[self.drag_node] = (e.x, e.y)
            self.draw_graph()

    def on_release(self, e):
        self.drag_node = None

    def on_double(self, e):
        if self.mode == "select" and self.node_at(e.x, e.y) is not None:
            self.edit_selected()

    # ------------------------------------------------------------- действия

    def ask_task_data(self, name, duration):
        name = simpledialog.askstring("Работа", "Название:", initialvalue=name, parent=self)
        if name is None:
            return None
        duration = simpledialog.askfloat("Работа", "Длительность (≥ 0):", initialvalue=duration,
                                         minvalue=0, parent=self)
        if duration is None:
            return None
        return name.strip() or "?", duration

    def add_task(self):
        task_id = self.plan.next_free_id()
        data = self.ask_task_data(task_id, 1)
        if data:
            self.plan.add_task(Task(task_id, data[0], data[1]))
            self.refresh()

    def start_edge(self):
        self.mode = "edge"
        self.edge_source = None
        self.set_hint()

    def cancel_mode(self):
        self.mode = "select"
        self.edge_source = None
        self.set_hint()
        if self.outcome is not None:
            self.draw_graph()

    def edit_selected(self):
        if not self.selected or self.selected[0] != "node":
            messagebox.showinfo("Изменить", "Выберите работу кликом по ней")
            return
        task = self.plan.get_task(self.selected[1])
        data = self.ask_task_data(task.name, task.duration)
        if data:
            self.plan.rename_task(task.id, data[0])
            self.plan.set_duration(task.id, data[1])
            self.refresh()

    def delete_selected(self):
        if not self.selected:
            return
        kind, item = self.selected
        if kind == "node":
            self.plan.remove_task(item)
            del self.positions[item]
        else:
            self.plan.remove_dependency(*item)
        self.selected = None
        self.refresh()

    def new_plan(self):
        self.plan.clear()
        self.positions = HashTable()
        self.selected = None
        self.refresh()

    def relayout(self):
        self.positions = self.layouter.arrange(self.plan)
        self.refresh()

    def make_random(self):
        count = simpledialog.askinteger("Случайный проект", "Сколько работ (2–30)?",
                                        initialvalue=8, minvalue=2, maxvalue=30, parent=self)
        if count:
            self.plan = random_plan(count)
            self.positions = self.layouter.arrange(self.plan)
            self.selected = None
            self.refresh()

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            self.plan, self.positions = load_plan(path)
        except (OSError, ValueError) as err:
            messagebox.showerror("Ошибка", str(err))
            return
        self.selected = None
        self.refresh()

    def save_file(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if path:
            try:
                save_plan(self.plan, self.positions, path)
            except OSError as err:
                messagebox.showerror("Ошибка", str(err))