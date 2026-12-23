from my_collections import HashTable
from graph_algorithms import KahnSorter, DfsCycleFinder
from domain import build_graph


class TaskTiming:
    def __init__(self, es, ef, ls, lf):
        self.es = es
        self.ef = ef
        self.ls = ls
        self.lf = lf
        self.slack = round(ls - es, 9)
        self.critical = self.slack == 0


class Segment:
    def __init__(self, start, end, tasks):
        self.start = start
        self.end = end
        self.tasks = tasks


class ScheduleResult:
    def __init__(self, order, layers, timing, duration, critical_path,
                 critical_tasks, critical_edges, segments, peak):
        self.order = order
        self.layers = layers
        self.timing = timing
        self.duration = duration
        self.critical_path = critical_path
        self.critical_tasks = critical_tasks
        self.critical_edges = critical_edges
        self.segments = segments
        self.peak = peak


class ScheduleOutcome:
    def __init__(self, schedule=None, cycle=None):
        self.schedule = schedule
        self.cycle = cycle
        self.is_valid = cycle is None


class CpmCalculator:
    def calculate(self, graph, durations, order):
        es = HashTable()
        ef = HashTable()
        for v in order:
            start = 0
            for u in graph.predecessors(v):
                if ef[u] > start:
                    start = ef[u]
            es[v] = start
            ef[v] = round(start + durations[v], 9)

        total = 0
        for v in order:
            if ef[v] > total:
                total = ef[v]

        ls = HashTable()
        lf = HashTable()
        for v in reversed(order):
            finish = total
            for w in graph.successors(v):
                if ls[w] < finish:
                    finish = ls[w]
            lf[v] = finish
            ls[v] = round(finish - durations[v], 9)

        timing = HashTable()
        for v in order:
            timing[v] = TaskTiming(es[v], ef[v], ls[v], lf[v])
        return timing, total

    def critical_tasks(self, timing, order):
        result = []
        for v in order:
            if timing[v].critical:
                result.append(v)
        return result

    def critical_edges(self, graph, timing, critical):
        result = []
        for u in critical:
            for v in graph.successors(u):
                if timing[v].critical and timing[u].ef == timing[v].es:
                    result.append((u, v))
        return result

    def critical_path(self, timing, critical, edges):
        current = None
        for v in critical:
            if timing[v].es == 0:
                current = v
                break

        path = []
        while current is not None:
            path.append(current)
            following = None
            for a, b in edges:
                if a == current:
                    following = b
                    break
            current = following
        return path


class ParallelismAnalyzer:
    def analyze(self, timing, order):
        events = []
        for v in order:
            if timing[v].ef > timing[v].es:
                events.append((timing[v].es, 1, v))
                events.append((timing[v].ef, 0, v))
        events.sort()

        segments = []
        active = []
        prev = 0
        for time, is_start, v in events:
            if len(active) > 0 and time > prev:
                segments.append(Segment(prev, time, list(active)))
            if is_start == 1:
                active.append(v)
            else:
                active.remove(v)
            prev = time
        return segments


class SchedulingService:
    def __init__(self):
        self.sorter = KahnSorter()
        self.cycle_finder = DfsCycleFinder()
        self.cpm = CpmCalculator()
        self.analyzer = ParallelismAnalyzer()

    def calculate(self, plan):
        graph = build_graph(plan)
        topo = self.sorter.sort(graph)
        if not topo.is_dag:
            return ScheduleOutcome(cycle=self.cycle_finder.find_cycle(graph))

        durations = HashTable()
        for task in plan.tasks():
            durations[task.id] = task.duration

        timing, total = self.cpm.calculate(graph, durations, topo.order)
        critical = self.cpm.critical_tasks(timing, topo.order)
        edges = self.cpm.critical_edges(graph, timing, critical)
        path = self.cpm.critical_path(timing, critical, edges)
        segments = self.analyzer.analyze(timing, topo.order)

        peak = 0
        for s in segments:
            if len(s.tasks) > peak:
                peak = len(s.tasks)

        schedule = ScheduleResult(topo.order, topo.layers, timing, total,
                                  path, critical, edges, segments, peak)
        return ScheduleOutcome(schedule)