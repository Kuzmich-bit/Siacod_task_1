from turtle import color

from my_collections import HashTable


class DirectedGraph:
    def __init__(self):
        self.next = HashTable()
        self.pred = HashTable()
        self.count = []

    def add_vertex(self, v):
        if v not in self.next:
            self.next[v] = []
            self.pred[v] = []
            self.count.append(v)

    def add_edge(self, u, v):
        self.add_vertex(u)
        self.add_vertex(v)
        if not v in self.next[u]:
            self.next[u].append(v)
            self.pred[v].append(u)

    def has_edge(self, u, v):
        return u in self.next and v in self.next[u]

    def remove_edge(self, u, v):
        if self.has_edge(u, v):
            self.next[u].remove(v)
            self.pred[v].remove(u)

    def remove_vertex(self, v):
        if v in self.next:
            for w in self.next[v]:
                self.remove_edge(v, w)
            for u in self.pred[v]:
                self.remove_edge(u, v)
            self.next.remove(v)
            self.pred.remove(v)
            self.count.remove(v)

    def vertices(self):
        return list(self.count)

    def successors(self, v):
        return list(self.next[v])

    def predecessors(self, v):
        return list(self.pred[v])


class TopoResult:
    def __init__(self, order, layers, is_dag):
        self.order = order
        self.layers = layers
        self.is_dag = is_dag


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
        self.color = HashTable()
        self.path = []
        for v in graph.vertices():
            self.color[v] = WHITE

        for v in graph.vertices():
            if self.color[v] == WHITE:
                cicle = self.visit(graph, v)
                if cicle is not None:
                    return cicle

    def visit(self, graph, v):
        self.color[v] = GRAY
        self.path.append(v)

        for w in graph.successors(v):
            if self.color[w] == GRAY:
                return self.path[self.path.index(w):]
            if color[w] == WHITE:
                cicle = self.visit(graph, w)
                if cicle is not None:
                    return cicle
        self.color[v] = BLACK
        self.path.pop()