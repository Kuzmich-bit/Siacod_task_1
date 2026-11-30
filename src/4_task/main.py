import json
from inventory import Inventory

def run(path):
    inv = Inventory()
    with open(path, encoding="utf-8") as f:
        commands = json.load(f)
    for c in commands:
        op = c["op"]
        if op == "receive":
            inv.receive(c["id"], c["qty"])
        elif op == "spend":
            inv.spend(c["id"], c["qty"])
        elif op == "get":
            print(f"остаток {c['id']} = {inv.get(c['id'])}")
        elif op == "list":
            print("позиции:", inv.items())

if __name__ == "__main__":
    run("commands.json")