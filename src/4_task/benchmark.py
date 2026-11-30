import time
import random
import statistics
from inventory import Inventory, ListInventory

SIZES = [500 * 2 ** k for k in range(6)]
REPEATS = 5
sink = 0


def op_fill(inv, ids):
    for x in ids:
        inv.receive(x, 1)
    return len(inv)


def op_get(inv, ids):
    s = 0
    for x in ids:
        s += inv.get(x)
    return s


def measure(factory, op, ids, prefilled):
    global sink

    def prepare():
        inv = factory()
        if prefilled:
            for x in ids:
                inv.receive(x, 1)
        return inv

    sink += op(prepare(), ids)
    times = []
    for _ in range(REPEATS):
        inv = prepare()
        t0 = time.perf_counter_ns()
        res = op(inv, ids)
        t1 = time.perf_counter_ns()
        sink += res
        times.append(t1 - t0)
    return statistics.median(times)


def main():
    table = lambda: Inventory(verbose=False)
    lst = lambda: ListInventory()
    for name, op, prefilled in [("fill (n x receive)", op_fill, False),
                                ("get (n x поиск)", op_get, True)]:
        print(f"\n{name}")
        for n in SIZES:
            ids = [f"item{i}" for i in range(n)]
            random.seed(1)
            random.shuffle(ids)
            a = measure(table, op, ids, prefilled)
            b = measure(lst, op, ids, prefilled)
            ratio = b / a
            verdict = f"таблица быстрее в {ratio:.1f}X" if ratio >= 1 \
                      else f"список быстрее в {1 / ratio:.1f}X"
            print(f"n={n:6d}  таблица {a/1e6:9.3f} мс  список {b/1e6:9.3f} мс  -> {verdict}")
    print("\ncontrol sum:", sink)


if __name__ == "__main__":
    main()