"""A deleted document's file put back brings back what was decided (4.187.8; Nicholas 2026-12-14, card: "Bring back what
was decided": the very same file, the same contents, put back takes its acronym decisions, shred marks and draft
readings back from the Trash; only new finds are to decide. An edited file is a new version and is read fresh).

When Documents has added files (by Add documents, by the watched folder, or from Acronyms' Add a file...), each new
document whose one file has the same fingerprint as the newest file of a document in the Trash takes that document's
place: the Trash entry is put back (its record, its other versions, its pieces of the shred, its part of the acronym
work, its drafts' readings), and its newest version is the file just added, where it now is. A copy the Trash still
held of that same file is removed (the file just added is the same). A document moved to another effort is not taken
back. Rules only (No AI); nothing leaves the PC."""
import copy, os

import diag
from counted import s as _pl


def _renamed(loc, old, new):
    s = str(loc)
    return new + s[len(old):] if old and s.startswith(old) else loc


def _rename_part(part, old, new):
    """The acronym part of a deleted document, its file's name changed from old to new."""
    p = copy.deepcopy(part)
    p["names"] = [new if n == old else n for n in p.get("names") or []]
    for d in (p.get("results") or {}).values():
        d["locations"] = [_renamed(x, old, new) for x in d.get("locations") or []]
    for k in ("pictures", "first_use_set"):
        p[k] = {_renamed(a, old, new): v for a, v in (p.get(k) or {}).items()}
    p["paths"] = [os.path.join(os.path.dirname(x), new) if os.path.basename(x) == old else x for x in p.get("paths") or []]
    p["scanned"] = {(new if n == old else n): v for n, v in (p.get("scanned") or {}).items()}
    return p


def match(ws, sha):
    """The newest Trash entry of a whole document whose newest file has this fingerprint, or None."""
    import doctrash as T
    for e in T.entries(ws):
        pl = e.get("payload") or {}
        d = pl.get("doc") or {}
        if e.get("kind") != "document" or pl.get("moved_to") or not d.get("versions"):
            continue
        if sha and d["versions"][-1].get("sha256") == sha and not __import__("ourcopy").is_blank(d, d["versions"][-1]):
            return e                                         # 4.377.0: our untouched copy is not the customer's file come back
    return None


def _ready(ws, e, new_name):
    """Name the new file in the entry's pieces and acronym part, when it came back under another name."""
    import doctrash as T
    pl = e["payload"]
    old = pl["doc"]["versions"][-1].get("file", "")
    if not old or old == new_name:
        return
    T.note(ws, e["id"], "items", [(k, dict(it, file=new_name) if it.get("file") == old else it) for k, it in pl.get("items") or []])
    T.note(ws, e["id"], "sources", [([new_name] + list(r[1:])) if r and r[0] == old else r for r in pl.get("sources") or []])
    T.note(ws, e["id"], "headings", [dict(h, file=new_name) if h.get("file") == old else h for h in pl.get("headings") or []])
    if pl.get("acronyms"):
        T.note(ws, e["id"], "acronyms", _rename_part(pl["acronyms"], old, new_name))


def bring_back(page, made):
    """After an add: every new document that is a deleted document come back takes its place. Returns {new id: old id}."""
    host = page.host
    out = {}
    if getattr(host, "ws", None) is None or isinstance(made, Exception) or not made:
        return out
    import docversions as DV
    import effortlib as EL
    from . import docmanage as DM
    for d0, v0 in made:
        try:
            lib = DV.Library(host.ws.p("documents")).load()
            d = lib.doc((d0 or {}).get("id"))
            if d is None or len(d.get("versions") or []) != 1:
                continue
            v = d["versions"][0]
            e = match(host.ws, v.get("sha256"))
            if e is None:
                continue
            new_path, new_name = lib.path_of(v), v.get("file") or os.path.basename(lib.path_of(v))
            _ready(host.ws, e, new_name)
            lib.all.remove(d)                            # the new record goes; the old one comes back in its place
            lib.save()
            txt = os.path.join(lib.folder, v["id"] + ".json")
            if os.path.isfile(txt):
                os.remove(txt)
            got = DM.restore(page, e["id"])
            if got is None:
                continue
            lib = DV.Library(host.ws.p("documents")).load()
            od = lib.doc(e["payload"]["doc"]["id"])
            ov = od["versions"][-1] if od is not None else None
            if ov is None:
                continue
            for orig, now in (got.get("back") or {}).items():    # the Trash's copy of this same file: not kept twice
                if now and os.path.normcase(now) != os.path.normcase(new_path) and os.path.isfile(now) \
                        and os.path.isfile(new_path) and DV.sha256(now) == v.get("sha256"):
                    os.remove(now)
            EL.set_path(lib, ov, new_path)
            ov["file"] = new_name
            ov.pop("missing_kept", None)
            lib.save()
            out[d["id"]] = od["id"]
        except Exception:  # noqa: BLE001  the new document stays as it was added
            diag.swallowed()
    if out:
        diag.activity("document_brought_back", n=len(out))
        try:
            page.refresh()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        host.toast(f"{len(out)} deleted document{_pl(len(out))} came back with what was decided before. Only new finds are to decide.")
    return out


def mark_plan(ws, plan):
    """Before the Add documents window: a file that is a deleted document come back is a new document there (not a new
    version of a look-alike), named as coming back, and goes to the folder it was in. Returns how many."""
    n = 0
    for e in plan or []:
        if e.get("dup") or ws is None:
            continue
        got = match(ws, e.get("sha"))
        if got is None:
            continue
        v = got["payload"]["doc"]["versions"][-1]
        e["choice"], e["doc"] = "new", None
        e["back"] = {"name": got["payload"]["doc"].get("name", ""), "place": os.path.dirname(v.get("erel") or "").replace(os.sep, "/")}
        n += 1
    return n
