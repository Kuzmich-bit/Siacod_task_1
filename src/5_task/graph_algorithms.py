from dataclasses import dataclass
from typing import Protocol

from my_collections import HashTable


class IGraph(Protocol):
    def vertices(self) -> list: ...
    def successors(self, v) -> list: ...
    def predecessors(self, v) -> list: ...


class DirectedGraph:
    def __init__(self):
        self._succ = HashTable()
        self._pred = HashTable()
        self._order = []

    def __len__(self):
        return len(self._order)

    def __contains__(self, v):
        return v in self._succ

    def add_vertex(self, v):
        if v in self._succ:
            return False
        self._succ[v] = []
        self._pred[v] = []
        self._order.append(v)
        return True

    def add_edge(self, u, v):
        self.add_vertex(u)
        self.add_vertex(v)
        if v in self._succ[u]:
            return False
        self._succ[u].append(v)
        self._pred[v].append(u)
        return True

    def has_edge(self, u, v):
        return u in self._succ and v in self._succ[u]

    def remove_edge(self, u, v):
        if not self.has_edge(u, v):
            return False
        self._succ[u].remove(v)
        self._pred[v].remove(u)
        return True

    def remove_vertex(self, v):
        if v not in self._succ:
            return False
        for w in list(self._succ[v]):
            self.remove_edge(v, w)
        for u in list(self._pred[v]):
            self.remove_edge(u, v)
        del self._succ[v]
        del self._pred[v]
        self._order.remove(v)
        return True

    def vertices(self):
        return list(self._order)

    def successors(self, v):
        return list(self._succ[v])

    def predecessors(self, v):
        return list(self._pred[v])

    def edges(self):
        for u in self._order:
            for v in self._succ[u]:
                yield u, v


@dataclass
class TopoResult:
    order: list
    layers: list
    is_dag: bool


class ITopologicalSorter(Protocol):
    def sort(self, graph: IGraph) -> TopoResult: ...


class KahnSorter:
    def sort(self, graph):
        in_degree = HashTable()
        for v in graph.vertices():
            in_degree[v] = len(graph.predecessors(v))

        layer = [v for v in graph.vertices() if in_degree[v] == 0]
        order, layers = [], []
        while layer:
            layers.append(layer)
            order += layer
            next_layer = []
            for v in layer:
                for w in graph.successors(v):
                    in_degree[w] -= 1
                    if in_degree[w] == 0:
                        next_layer.append(w)
            layer = next_layer

        return TopoResult(order, layers, len(order) == len(graph.vertices()))


WHITE, GRAY, BLACK = 0, 1, 2


class DfsCycleFinder:
    def find_cycle(self, graph):
        color = HashTable()
        for v in graph.vertices():
            color[v] = WHITE

        for root in graph.vertices():
            if color[root] != WHITE:
                continue
            color[root] = GRAY
            path = [root]
            iterators = [iter(graph.successors(root))]

            while path:
                for w in iterators[-1]:
                    if color[w] == GRAY:
                        return path[path.index(w):]
                    if color[w] == WHITE:
                        color[w] = GRAY
                        path.append(w)
                        iterators.append(iter(graph.successors(w)))
                        break
                else:
                    color[path.pop()] = BLACK
                    iterators.pop()
        return None