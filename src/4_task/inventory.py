from hashtable import HashTable, string_hash, string_eq


class Inventory:
    def __init__(self):
        self._table = HashTable(string_hash, string_eq)

    def receive(self, item_id, qty):
        cur = self._table.find(item_id) or 0
        self._table.put(item_id, cur + qty)

    def spend(self, item_id, qty):
        cur = self._table.find(item_id) or 0
        if qty > cur:
            return False
        if qty == cur:
            self._table.remove(item_id)
        else:
            self._table.put(item_id, cur - qty)
        return True

    def get(self, item_id):
        return self._table.find(item_id) or 0

    def items(self):
        return list(self._table.items())


class ListInventory:
    def __init__(self):
        self._data = []

    def _pos(self, item_id):
        for i in range(len(self._data)):
            if self._data[i][0] == item_id:
                return i
        return -1

    def receive(self, item_id, qty):
        i = self._pos(item_id)
        if i < 0:
            self._data.append([item_id, qty])
        else:
            self._data[i][1] += qty

    def spend(self, item_id, qty):
        i = self._pos(item_id)
        if i < 0 or self._data[i][1] < qty:
            return False
        if self._data[i][1] == qty:
            self._data.pop(i)
        else:
            self._data[i][1] -= qty
        return True

    def get(self, item_id):
        i = self._pos(item_id)
        return self._data[i][1] if i >= 0 else 0

    def items(self):
        return [(k, v) for k, v in self._data]