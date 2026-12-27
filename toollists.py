"""Each tool's own list of documents (4.235.0, step NR2 of the Documents hub, "Nothing runs by itself"; his card N1 of
2026-12-18 19:32 MT: "In each tool, suggested by type").

Acronyms, Shred and Redlines each keep the documents added there. A document's type only suggests it (Customer
document suggests Shred and Acronyms, Draft suggests Acronyms, To redline suggests Redlines); a suggested document is
shown as suggested in the tool and nothing reads it until it is picked there. A document can be on any number of lists
(a draft on Acronyms and Redlines, or on neither). A document taken out of a tool is not suggested there again (NR3 asks
what of its results go).

Kept with the effort (workspace key "tool_lists"): {tool: {"on": [doc id], "out": [doc id], "seeded": bool}}.
call g: an effort made before 4.235.0 keeps what its tools already read: the first time a tool's list is read, every
document that tool has read is put on it (seed).

on(ws, tool) -> [doc id]               has(ws, tool, doc_id)            add(ws, tool, ids) -> how many were added
take_out(ws, tool, doc_id)             suggested(ws, lib, tool) -> [doc]  seed(ws, tool, ids) -> how many were added
TOOLS, NAMES, SUGGESTS: the three tools, their words and the types that suggest each
Rules only; nothing leaves the PC."""
import diag

KEY = "tool_lists"
TOOLS = ("acronyms", "shred", "redline")
NAMES = {"acronyms": "Acronyms", "shred": "Shred", "redline": "Redlining"}
SUGGESTS = {"acronyms": ("customer", "draft"), "shred": ("customer",), "redline": ("redline",)}


def _all(ws):
    got = ws.get(KEY, {}) if ws is not None else {}
    return dict(got) if isinstance(got, dict) else {}


def _one(ws, tool):
    got = _all(ws).get(tool) or {}
    return {"on": list(got.get("on") or []), "out": list(got.get("out") or []), "seeded": bool(got.get("seeded"))}


def _put(ws, tool, one):
    a = _all(ws)
    a[tool] = one
    ws.set(KEY, a)


def on(ws, tool):
    return _one(ws, tool)["on"] if ws is not None else []


def has(ws, tool, doc_id):
    return bool(doc_id) and doc_id in on(ws, tool)


def out(ws, tool):
    return _one(ws, tool)["out"] if ws is not None else []


def add(ws, tool, ids):
    """Put documents on the tool's list (a document taken out before comes back). Returns how many were added."""
    if ws is None or tool not in TOOLS:
        return 0
    one = _one(ws, tool)
    n = 0
    for i in ids or []:
        if i and i not in one["on"]:
            one["on"].append(i); n += 1
        if i in one["out"]:
            one["out"].remove(i)
    if n or ids:
        _put(ws, tool, one)
    return n


def take_out(ws, tool, doc_id):
    """Off the tool's list, and not suggested there again until added again. True when it was on the list."""
    if ws is None or tool not in TOOLS or not doc_id:
        return False
    one = _one(ws, tool)
    was = doc_id in one["on"]
    if was:
        one["on"].remove(doc_id)
    if doc_id not in one["out"]:
        one["out"].append(doc_id)
    _put(ws, tool, one)
    return was


def suggested(ws, lib, tool):
    """The documents whose type suggests this tool and that are neither on its list nor taken out of it, in Documents'
    order."""
    if ws is None or lib is None or tool not in TOOLS:
        return []
    import typemarks as T
    one = _one(ws, tool)
    skip = set(one["on"]) | set(one["out"])
    want = SUGGESTS[tool]
    return [d for d in lib.all if d.get("versions") and d["id"] not in skip and any(k in want for k in T.of(lib, d))]


def seeded(ws, tool):
    return _one(ws, tool)["seeded"] if ws is not None else True


def seed(ws, tool, ids, once=True):
    """call g: every document the tool already holds goes on its list (not one taken out). once: only the first time
    (Redlining: the documents marked To redline at its first look); otherwise every time, so a document a tool has
    read is on its list however it was read. Returns how many."""
    if ws is None or tool not in TOOLS:
        return 0
    one = _one(ws, tool)
    if once and one["seeded"]:
        return 0
    n = 0
    for i in ids or []:
        if i and i not in one["on"] and i not in one["out"]:
            one["on"].append(i); n += 1
    if n or not one["seeded"]:                    # 4.353.3: only looked at: nothing to write
        one["seeded"] = True
        try:
            _put(ws, tool, one)
        except OSError:                           # the effort's folder is away or refuses: seeded at the next look
            diag.swallowed()
    return n


def doc_of_path(lib, path):
    """The document whose file (any version) this is, or None."""
    import os
    if lib is None or not path:
        return None
    f = os.path.basename(path).lower()
    return next((d for d in lib.all if any(v.get("file", "").lower() == f for v in d.get("versions", []))), None)
