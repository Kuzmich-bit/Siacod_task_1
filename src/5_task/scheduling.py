from dataclasses import dataclass

from my_collections import HashTable
from graph_algorithms import KahnSorter, DfsCycleFinder
from domain import build_graph


@dataclass
class TaskTiming:
    es: float
    ef: float
    ls: float
    lf: float

    @property
    def slack(self):
        return round(self.ls - self.es, 9)

    @property
    def critical(self):
        return self.slack == 0


class Segment:
    def __init__(self, start, end, tasks):
        self.start = start
        self.end = end
        self.tasks = tasks

@dataclass
class ScheduleResult:
    order: list
    layers: list
    timing: HashTable
    duration: float
    critical_path: list
    critical_tasks: list
    critical_edges: list
    segments: list
    peak: int


@dataclass
class ScheduleOutcome:
    schedule: ScheduleResult = None
    cycle: list = None

    @property
    def is_valid(self):
        return self.cycle is None


class CpmCalculator:
    def calculate(self, graph, durations, order):
        es, ef = HashTable(), HashTable()
        for v in order:
            es[v] = max((ef[u] for u in graph.predecessors(v)), default=0)
            ef[v] = round(es[v] + durations[v], 9)

        total = max((ef[v] for v in order), default=0)

        ls, lf = HashTable(), HashTable()
        for v in reversed(order):
            lf[v] = min((ls[w] for w in graph.successors(v)), default=total)
            ls[v] = round(lf[v] - durations[v], 9)

        timing = HashTable()
        for v in order:
            timing[v] = TaskTiming(es[v], ef[v], ls[v], lf[v])
        return timing, total

    def critical_tasks(self, graph, timing, order):
        return [v for v in order if timing[v].critical]

    def critical_edges(self, graph, timing, critical):
        return [(u, v) for u in critical for v in graph.successors(u)
                if timing[v].critical and timing[u].ef == timing[v].es]

    def critical_path(self, timing, critical, edges):
        current = next((v for v in critical if timing[v].es == 0), None)
        path = []
        while current is not None:
            path.append(current)
            current = next((b for a, b in edges if a == current), None)
        return path


class ParallelismAnalyzer:
    def analyze(self, timing, order):
        events = []
        for v in order:
            if timing[v].ef > timing[v].es:
                events.append((timing[v].es, 1, v))
                events.append((timing[v].ef, 0, v))
        events.sort(key=lambda e: (e[0], e[1]))

        segments, active, prev = [], [], None
        for time, is_start, v in events:
            if active and time > prev:
                segments.append(Segment(prev, time, list(active)))
            if is_start:
                active.append(v)
            else:
                active.remove(v)
            prev = time
        return segments


class SchedulingService:
    def __init__(self, sorter=None, cycle_finder=None, cpm=None, analyzer=None):
        self._sorter = sorter or KahnSorter()
        self._cycle_finder = cycle_finder or DfsCycleFinder()
        self._cpm = cpm or CpmCalculator()
        self._analyzer = analyzer or ParallelismAnalyzer()

    def calculate(self, plan):
        graph = build_graph(plan)
        topo = self._sorter.sort(graph)
        if not topo.is_dag:
            return ScheduleOutcome(cycle=self._cycle_finder.find_cycle(graph))

        durations = HashTable()
        for task in plan.tasks():
            durations[task.id] = task.duration

        timing, total = self._cpm.calculate(graph, durations, topo.order)
        critical = self._cpm.critical_tasks(graph, timing, topo.order)
        edges = self._cpm.critical_edges(graph, timing, critical)
        path = self._cpm.critical_path(timing, critical, edges)
        segments = self._analyzer.analyze(timing, topo.order)
        peak = max((len(s.tasks) for s in segments), default=0)

        return ScheduleOutcome(ScheduleResult(
            topo.order, topo.layers, timing, total,
            path, critical, edges, segments, peak))