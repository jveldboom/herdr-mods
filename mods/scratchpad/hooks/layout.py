#!/usr/bin/env python3
"""Add or remove the Scratch Pad nodes in a Herdr layout.

  layout.py add    <layout.json>
  layout.py remove <layout.json>

Finds nodes by what they hold, not by id: the block running the `tabs` or
`sheet-tabs` mod gets wrapped in a row beside the Pad button, and a hidden panel
is added right after the block that shows the active tab. Beside `sheet-tabs`
both are drawn "bare" to match it: the panel takes the Files panel's padding and
follows the same layout options. Idempotent; backs the file up once (.bak).
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib"))
from jsonio import load, save

def walk(node, parent=None):
    yield node, parent
    for c in node.get("children", []): yield from walk(c, node)

def find(root, pred):
    return next(((n, p) for n, p in walk(root) if pred(n)), (None, None))

def has_id(root, i): return find(root, lambda n: n.get("id") == i)[0] is not None

TAB_MODS = ("tabs", "sheet-tabs")

def option_sets(L):
    for o in L.get("options", {}).values():
        yield from o.get("set", {}).values()

def add(layout):
    L = load(layout)
    tabs, parent = find(L, lambda n: n.get("content", {}).get("mod") in TAB_MODS)
    sheet = bool(tabs) and tabs["content"]["mod"] == "sheet-tabs"
    if not has_id(L, "scratchpad-button"):
        if not tabs: sys.exit("This layout has no block running the `tabs` or `sheet-tabs` mod, so there is nowhere to put the Pad button.")
        button = {"role": "button", "bare": True} if sheet else {"role": "button"}
        row = {"id": "tabs-row", "type": "row", "size": tabs.get("size", {"px": 42}), "resizable": False,
               "children": [tabs, {"id": "scratchpad-button", "type": "block", "size": {"px": 64},
                                   "content": {"mod": "scratchpad", "props": button}}]}
        if tabs.get("window_drag"): row["window_drag"] = True
        tabs["size"] = {"weight": 1}
        parent["children"][parent["children"].index(tabs)] = row
    if not has_id(L, "scratchpad-panel"):
        main, parent = find(L, lambda n: n.get("content", {}).get("tab") == "active")
        if not main: sys.exit("This layout has no block showing the active tab, so there is nowhere to put the panel.")
        pad = {"role": "pad", "bare": True} if sheet else {"role": "pad"}
        panel = {"id": "scratchpad-panel", "type": "column", "hidden": True, "size": {"px": 360}, "min": 240, "max": 900,
                 "children": [{"id": "scratchpad-pad", "type": "block",
                               "content": {"mod": "scratchpad", "props": pad}}]}
        files = find(L, lambda n: n.get("id") == "panel")[0]
        if sheet and files and "padding" in files: panel["padding"] = files["padding"]
        parent["children"].insert(parent["children"].index(main) + 1, panel)
        if sheet:
            for patch in option_sets(L):
                if "panel" in patch: patch["scratchpad-panel"] = dict(patch["panel"])
    save(layout, L)

def remove(layout):
    L = load(layout)
    row, rp = find(L, lambda n: n.get("id") == "tabs-row")
    if row:
        tabs = row["children"][0]; tabs["size"] = row.get("size", {"px": 42})
        rp["children"][rp["children"].index(row)] = tabs
    panel, pp = find(L, lambda n: n.get("id") == "scratchpad-panel")
    if panel: pp["children"].remove(panel)
    for patch in option_sets(L): patch.pop("scratchpad-panel", None)
    save(layout, L)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "add" and len(a) == 2: add(a[1])
    elif a and a[0] == "remove" and len(a) == 2: remove(a[1])
    else: sys.exit(__doc__)
