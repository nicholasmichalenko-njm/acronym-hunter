"""Taking a document out of a tool, and what of its results go (4.236.0, step NR3 of the Documents hub, "Nothing runs
by itself"; his card N2 of 2026-12-18 20:04 MT: "Ask, listing what goes"; calls e and f).

When a document is taken out of Shred, Acronyms or Redlining, or its type changes while it is on one of their lists,
the question names what it left there (for example 212 pieces of the shred, 38 acronym finds) and offers Remove them or
Keep them; nothing goes without his yes. Remove them takes the document off the tool's list and its results out of the
effort: Shred's pieces go to the Trash (Documents: Trash; Restore puts them back), a piece already assigned or answered
is named in the question; Acronyms' finds, decisions and readings for that document go as a deleted document's do
(acrdocpart, 4.222.0). Redlining keeps every prepared file in the Redlines folder. Keep them takes it off the list and
leaves its results (taken out), or, for a type change, leaves the document in the tool.

goes(ws, lib, M, session, tool, doc_id) -> {"tool", "name", "count", "decided", "words"}
question(info, type_change=False) -> the words asked     remove(ws, lib, M, session, tool, doc_id) -> what went
leaving(lib, d, before) -> the tools whose list holds the document and that its new types no longer suggest
Rules only; nothing leaves the PC. No Qt."""
import toollists as TL
from counted import s as _pl


def _files(d):
    return list(dict.fromkeys(v.get("file", "") for v in d.get("versions", []) if v.get("file")))


def _decided(it):
    return bool(it.get("decision") or it.get("owner") or it.get("kind_set") or it.get("placed") or it.get("answer"))


def _pieces(M, d):
    names = set(_files(d))
    return [it for it in (M.items if M is not None else []) if it.get("file") in names and it.get("header") != "Yes"]


def _part(ws, lib, session, d):
    import acrdocpart as P
    if session is None:
        return None
    return P.part(session, ws, _files(d), P.volume(ws, d), d["id"])


def goes(ws, lib, M, session, tool, doc_id):
    d = lib.doc(doc_id) if lib is not None else None
    if d is None:
        return None
    out = {"tool": tool, "name": d["name"], "count": 0, "decided": 0, "words": ""}
    if tool == "shred":
        ps = _pieces(M, d)
        out["count"], out["decided"] = len(ps), sum(1 for it in ps if _decided(it))
        out["words"] = (f"{len(ps)} piece{'' if len(ps) == 1 else 's'} of the shred"
                        + (f" ({out['decided']} assigned, answered or placed)" if out["decided"] else "")) if ps else ""
    elif tool == "acronyms":
        import acrdocpart as P
        part = _part(ws, lib, session, d)
        c = P.counts(part) if part is not None else {"finds": 0, "decided": 0, "readings": 0}
        out["count"], out["decided"] = c["finds"] + c["readings"], c["decided"]
        bits = []
        if c["finds"]:
            bits.append(f"{c['finds']} acronym find{'' if c['finds'] == 1 else 's'}" + (f" ({c['decided']} decided)" if c["decided"] else ""))
        if c["readings"]:
            bits.append(f"{c['readings']} draft reading{'' if c['readings'] == 1 else 's'}")
        out["words"] = " and ".join(bits)
    return out


def question(info, type_change=False):
    tool = TL.NAMES[info["tool"]]
    if info["tool"] == "redline":
        return (f"Take {info['name']} off {tool}'s list? Its prepared files stay in the effort's Redlines folder."
                if not type_change else f"{info['name']} is no longer marked To redline. Take it off {tool}'s list too? "
                "Its prepared files stay in the effort's Redlines folder.")
    lead = (f"{info['name']} is no longer a type {tool} works on." if type_change else f"Take {info['name']} out of {tool}?")
    if not info["words"]:
        return f"{lead} Nothing of it is in {tool} yet."
    keep = ("Keep them leaves it in " + tool + " as it is.") if type_change else ("Keep them takes it off the list and "
                                                                               "leaves what was found.")
    trash = " Removed pieces go to the effort's Trash, where Restore puts them back." if info["tool"] == "shred" else ""
    return f"{lead} {tool} holds {info['words']} from it. Remove them? {keep}{trash}"


def remove(ws, lib, M, session, tool, doc_id):
    """Take the document's results out of the tool, and the document off its list. Returns {"count", "trash"}."""
    d = lib.doc(doc_id) if lib is not None else None
    out = {"count": 0, "trash": None}
    if d is None:
        return out
    if tool == "shred" and M is not None:
        import copy
        import doctrash as T
        names = set(_files(d))
        items = [it for it in M.items if it.get("file") in names]
        if items or any(r and r[0] in names for r in M.sources):
            payload = {"items": [copy.deepcopy(it) for it in items], "sources": [list(r) for r in M.sources if r and r[0] in names],
                       "headings": [dict(h) for h in getattr(M, "headings", []) if h.get("file") in names], "doc_id": d["id"]}
            M.items = [it for it in M.items if it.get("file") not in names]
            M.sources = [r for r in M.sources if not (r and r[0] in names)]
            M.headings = [h for h in getattr(M, "headings", []) if h.get("file") not in names]
            M.log("matrix", f"{d['name']}: {len(items)} piece{_pl(len(items))} taken out of Shred, into the Trash")
            M.pending = True
            out["trash"] = T.put(ws, "pieces", f"{d['name']}: pieces taken out of Shred", payload)
            out["count"] = len(items)
    elif tool == "acronyms" and session is not None:
        import acrdocpart as P
        part = _part(ws, lib, session, d)
        if part is not None:
            out["count"] = P.take(session, ws, part)
    TL.take_out(ws, tool, doc_id)
    return out


def leaving(lib, d, before):
    """The tools whose list may hold this document and that its types no longer suggest (before: its types before)."""
    import typemarks as T
    now = set(T.of(lib, d))
    gone = set(before or []) - now
    return [t for t in TL.TOOLS if any(k in TL.SUGGESTS[t] for k in gone) and not any(k in TL.SUGGESTS[t] for k in now)]


def in_shred(M, d):
    names = set(_files(d))
    return any(r and r[0] in names for r in (M.sources if M is not None else []))

