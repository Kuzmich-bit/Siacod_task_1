
class Node:
    __slots__ = ("key", "value", "next")

    def __init__(self, key, value, nxt=None):
        self.key, self.value, self.next = key, value, nxt


class HashTable:

    MAX_LOAD = 0.75

    def __init__(self, hash_func=None, eq_func=None, capacity=8, verbose=False):
        self.hash = hash_func or string_hash
        self._eq = eq_func or string_eq
        self.buckets = [None] * capacity
        self.size = 0
        self.verbose = verbose

    def __len__(self):
        return self.size

    def _index(self, key, cap=None):
        return self.hash(key) % (cap or len(self.buckets))

    def _find_node(self, key):
        node = self.buckets[self._index(key)]
        while node is not None:
            if self._eq(node.key, key):
                return node
            node = node.next
        return None

    def find(self, key):
        node = self._find_node(key)
        return node.value if node is not None else None

    def put(self, key, value):
        node = self._find_node(key)
        if node is not None:
            node.value = value
            return False
        i = self._index(key)
        self.buckets[i] = Node(key, value, self.buckets[i])
        self.size += 1
        if self.size / len(self.buckets) > self.MAX_LOAD:
            self._resize(len(self.buckets) * 2)
        return True

    def remove(self, key):
        i = self._index(key)
        prev, node = None, self.buckets[i]
        while node is not None:
            if self._eq(node.key, key):
                if prev is None:
                    self.buckets[i] = node.next
                else:
                    prev.next = node.next
                self.size -= 1
                return True
            prev, node = node, node.next
        return False

    def items(self):
        for node in self.buckets:
            while node is not None:
                yield node.key, node.value
                node = node.next

    def __contains__(self, key):
        return self._find_node(key) is not None

    def __getitem__(self, key):
        node = self._find_node(key)
        if node is None:
            raise KeyError(key)
        return node.value

    def __setitem__(self, key, value):
        self.put(key, value)

    def __delitem__(self, key):
        if not self.remove(key):
            raise KeyError(key)

    def __iter__(self):
        return self.keys()

    def get(self, key, default=None):
        node = self._find_node(key)
        return node.value if node is not None else default

    def keys(self):
        for k, _ in self.items():
            yield k

    def values(self):
        for _, v in self.items():
            yield v

    def _resize(self, new_cap):
        old = self.buckets
        self.buckets = [None] * new_cap
        for node in old:
            while node is not None:
                nxt = node.next
                j = self._index(node.key, new_cap)
                node.next = self.buckets[j]
                self.buckets[j] = node
                node = nxt
        if self.verbose:
            print(f"[таблица] расширение: ёмкость {len(old)} -> {new_cap}")


def string_hash(s):
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h


def string_eq(a, b):
    return a == b


class HashSet:

    def __init__(self, items=(), hash_func=None, eq_func=None):
        self._table = HashTable(hash_func, eq_func)
        for x in items:
            self.add(x)

    def __len__(self):
        return len(self._table)

    def __contains__(self, item):
        return item in self._table

    def __iter__(self):
        return self._table.keys()

    def add(self, item):
        return self._table.put(item, True)

    def discard(self, item):
        return self._table.remove(item)