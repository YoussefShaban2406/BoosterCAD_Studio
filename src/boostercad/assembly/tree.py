"""Assembly hierarchy builder. IMPORTANT: CadQuery's Assembly.add(sub_assembly) COPIES the sub-assembly at call time, so a
sub-assembly must be completely filled BEFORE it is added to its parent. realize() guarantees that bottom-up order."""
from __future__ import annotations


def build_tree(items, root_name="Booster Set"):
    """items: iterable of (group_path 'A/B/C', leaf_name, payload) -> nested dict node."""
    root = {"name": root_name, "children": {}, "leaves": []}
    for path, leaf, payload in items:
        node = root
        for seg in [p for p in path.split("/") if p]:
            node = node["children"].setdefault(seg, {"name": seg, "children": {}, "leaves": []})
        node["leaves"].append((leaf, payload))
    return root


def realize(node, new_assembly, add_leaf, add_child):
    """Create node's assembly, add its leaves, recursively create+fill children, and only then attach them."""
    asm = new_assembly(node["name"])
    for name, payload in node["leaves"]:
        add_leaf(asm, name, payload)
    for child in node["children"].values():
        add_child(asm, realize(child, new_assembly, add_leaf, add_child))
    return asm


def count_leaves(node):
    return len(node["leaves"]) + sum(count_leaves(c) for c in node["children"].values())
