import unittest
from boostercad.assembly.tree import build_tree, realize, count_leaves


class FakeAssembly:
    """Mimics cadquery.Assembly: add(child assembly) takes a SNAPSHOT of the child at that moment."""
    def __init__(self, name): self.name, self.leaves, self.children = name, [], []
    def add_leaf(self, name, payload): self.leaves.append((name, payload))
    def add_child(self, child):
        snap = FakeAssembly(child.name); snap.leaves = list(child.leaves); snap.children = list(child.children); self.children.append(snap)
    def total(self): return len(self.leaves) + sum(c.total() for c in self.children)


ITEMS = [("Pump Assembly", "Pump_1", 1), ("Pump Assembly", "Pump_2", 2), ("Suction Assembly/Isolation Valves/Valve_P1", "Body", 3),
         ("Suction Assembly/Isolation Valves/Valve_P1", "Liner", 4), ("Suction Assembly/Suction Manifold", "Manifold", 5), ("Steel Chassis", "Rail", 6)]


class TestTree(unittest.TestCase):
    def test_every_solid_survives_the_copy_on_add_semantics(self):
        root = realize(build_tree(ITEMS), FakeAssembly, lambda a, n, p: a.add_leaf(n, p), lambda a, c: a.add_child(c))
        self.assertEqual(root.total(), len(ITEMS))                       # nothing lost: this is the export bug
        self.assertEqual({c.name for c in root.children}, {"Pump Assembly", "Suction Assembly", "Steel Chassis"})
        valves = [c for c in root.children if c.name == "Suction Assembly"][0].children
        self.assertEqual(sorted(c.name for c in valves), ["Isolation Valves", "Suction Manifold"])

    def test_the_old_top_down_order_would_have_lost_everything(self):
        root = FakeAssembly("root"); sub = FakeAssembly("sub")
        root.add_child(sub)                       # attached while empty (what the old builder did)
        sub.add_leaf("late", 1)
        self.assertEqual(root.total(), 0)

    def test_leaf_count(self):
        self.assertEqual(count_leaves(build_tree(ITEMS)), len(ITEMS))


if __name__ == "__main__":
    unittest.main()
