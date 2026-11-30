from hashtable import HashTable, string_hash, string_eq
from inventory import Inventory, ListInventory
import random

def both():
    return [Inventory(verbose=False), ListInventory()]

def new_table(hash_func=string_hash):
    return HashTable(hash_func, string_eq, verbose=False)

def raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return True
    return False

def test_hash_known_values():
    assert string_hash("") == 0
    assert string_hash("ab") == 3105
    assert string_hash("gem") == 102223


def test_table_empty():
    t = new_table()
    assert len(t) == 0
    assert t.find("x") is None
    assert list(t.items()) == []
    assert t.remove("x") is False


def test_table_put_find_len():
    t = new_table()
    assert t.put("a", 1) is True
    assert t.put("b", 2) is True
    assert t.find("a") == 1 and t.find("b") == 2
    assert len(t) == 2


def test_table_put_replaces():
    t = new_table()
    t.put("a", 1)
    assert t.put("a", 99) is False
    assert t.find("a") == 99
    assert len(t) == 1

def test_table_remove():
    t = new_table()
    t.put("a", 1)
    assert t.remove("a") is True
    assert t.find("a") is None
    assert len(t) == 0
    assert t.remove("a") is False

def test_table_all_collisions():
    t = new_table(lambda k: 1)
    for i in range(20):
        t.put(f"k{i}", i)
    assert len(t) == 20
    assert all(t.find(f"k{i}") == i for i in range(20))

def test_table_remove_head_middle_tail_of_chain():
    t = new_table(lambda k: 1)
    for k in ("a", "b", "c", "d"):
        t.put(k, ord(k))
    assert t.remove("d")
    assert t.remove("b")
    assert t.remove("a")
    assert t.find("c") == ord("c")
    assert len(t) == 1
    assert [k for k, _ in t.items()] == ["c"]

def test_table_resize_threshold():
    t = new_table()
    for i in range(6):
        t.put(f"k{i}", i)
    assert len(t.buckets) == 8
    t.put("k6", 6)
    assert len(t.buckets) == 16

def test_table_resize_keeps_all_keys():
    t = new_table()
    for i in range(2000):
        t.put(f"key{i}", i)
    assert len(t) == 2000
    assert all(t.find(f"key{i}") == i for i in range(2000))
    assert len(t.buckets) > 8

def test_table_items_matches_content():
    t = new_table()
    data = {f"k{i}": i for i in range(50)}
    for k, v in data.items():
        t.put(k, v)
    assert dict(t.items()) == data

def test_receive_and_get():
    for inv in both():
        inv.receive("sword", 5)
        assert inv.get("sword") == 5

def test_receive_accumulates():
    for inv in both():
        inv.receive("potion", 3)
        inv.receive("potion", 4)
        assert inv.get("potion") == 7
        assert len(inv) == 1

def test_spend_partial():
    for inv in both():
        inv.receive("arrow", 10)
        assert inv.spend("arrow", 4) is True
        assert inv.get("arrow") == 6

def test_get_unknown_is_zero():
    for inv in both():
        assert inv.get("ghost") == 0

def test_items_lists_nonempty_only():
    for inv in both():
        inv.receive("a", 1)
        inv.receive("b", 2)
        inv.receive("c", 3)
        inv.spend("b", 2)
        assert sorted(inv.items()) == [("a", 1), ("c", 3)]

def test_reject_no_partial_spend():
    for inv in both():
        inv.receive("arrow", 4)
        assert inv.spend("arrow", 5) is False
        assert inv.get("arrow") == 4

def test_spend_unknown_item_rejected():
    for inv in both():
        assert inv.spend("ghost", 1) is False
        assert len(inv) == 0

def test_spend_exact_to_zero_removes_key():
    for inv in both():
        inv.receive("gem", 2)
        assert inv.spend("gem", 2) is True
        assert inv.get("gem") == 0
        assert inv.items() == []
        assert len(inv) == 0

def test_receive_after_delete():
    for inv in both():
        inv.receive("gem", 2)
        inv.spend("gem", 2)
        inv.receive("gem", 7)
        assert inv.get("gem") == 7
        assert inv.items() == [("gem", 7)]
        assert len(inv) == 1

def test_repeated_delete_and_return_cycle():
    for inv in both():
        for _ in range(100):
            inv.receive("x", 1)
            assert inv.spend("x", 1) is True
        assert len(inv) == 0
        assert inv.get("x") == 0

def test_spend_one_more_than_have_after_partial():
    for inv in both():
        inv.receive("a", 5)
        inv.spend("a", 3)
        assert inv.spend("a", 3) is False
        assert inv.get("a") == 2

def test_other_items_untouched():
    for inv in both():
        inv.receive("a", 1)
        inv.receive("b", 2)
        inv.spend("a", 1)
        assert inv.get("b") == 2

def test_many_items_through_resize():
    for inv in both():
        for i in range(1000):
            inv.receive(f"item{i}", i + 1)
        assert len(inv) == 1000
        assert all(inv.get(f"item{i}") == i + 1 for i in range(1000))
        for i in range(0, 1000, 2):
            assert inv.spend(f"item{i}", i + 1) is True
        assert len(inv) == 500
        assert inv.get("item0") == 0 and inv.get("item1") == 2

def test_unicode_and_long_ids():
    for inv in both():
        inv.receive("меч", 1)
        inv.receive("x" * 10000, 2)
        assert inv.get("меч") == 1
        assert inv.get("x" * 10000) == 2

def test_invalid_qty_rejected():
    for inv in both():
        for bad in (0, -1, 1.5, "3", None, True):
            assert raises(ValueError, inv.receive, "a", bad)
            assert raises(ValueError, inv.spend, "a", bad)

def test_invalid_id_rejected():
    for inv in both():
        for bad in ("", None, 5):
            assert raises(ValueError, inv.receive, bad, 1)
            assert raises(ValueError, inv.spend, bad, 1)

def test_invalid_input_does_not_change_state():
    for inv in both():
        inv.receive("a", 5)
        raises(ValueError, inv.spend, "a", -3)
        raises(ValueError, inv.receive, "a", 0)
        assert inv.get("a") == 5 and len(inv) == 1

def test_random_against_reference():
    random.seed(12345)
    table, ref = Inventory(verbose=False), ListInventory()
    model = {}
    ids = [f"id{i}" for i in range(30)]
    for _ in range(20000):
        x = random.choice(ids)
        q = random.randint(1, 5)
        if random.random() < 0.5:
            table.receive(x, q)
            ref.receive(x, q)
            model[x] = model.get(x, 0) + q
        else:
            expected = model.get(x, 0) >= q
            assert table.spend(x, q) is expected
            assert ref.spend(x, q) is expected
            if expected:
                model[x] -= q
                if model[x] == 0:
                    del model[x]
        assert table.get(x) == ref.get(x) == model.get(x, 0)
    assert sorted(table.items()) == sorted(ref.items()) == sorted(model.items())
    assert len(table) == len(ref) == len(model)

if __name__ == "__main__":
    passed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK", name)
            passed += 1
    print(f"\nвсе {passed} тестов прошли")