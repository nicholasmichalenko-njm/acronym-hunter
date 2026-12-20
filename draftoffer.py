"""A volume folder's Word file is offered to Documents (4.174.0, step DH5 of the Documents hub; Nicholas 2026-12-10,
card D2: "Offered, one click to file it").

Documents is the only source of drafts. A volume's folder (Drafts > Volume folders..., usually a synced library) is where
the authors' file is; the app reads none of it. When the newest Word file there is not on Documents yet, it is offered,
and File as the next draft keeps a copy as the newest version of that volume's draft (a new draft when the volume has
none). The drafts' folder kept without a response structure offers every Word file in it the same way.

offers(ws, M, lib=None) -> [{"volume", "path", "doc"}]   doc: the draft it would be a new version of, or ""
file_next(ws, offer, lib=None, place=None) -> (document, "added" | "same" | "other") or None
file_all(ws, M, ask=None) -> how many were filed (DF1: ask gives each file's folder; default_place(lib, offer) starts it)
words(offers) -> the line a page shows, or ""
plan_one / likely / file_draft: the filing itself (4.176.0: Check a new draft... is gone; a filed draft is read by
    skqt/draftreader.py)
sync_volumes(L, ws, read): each listed term's Used in volumes, from the drafts that use it (the Volumes window is gone); 4.230.0: only added, never taken away
Rules only (No AI); nothing leaves the PC."""
import os

import versionlabel as VL
import draftvols as DV

BUTTON = "File as the next draft"


def name_of(lib, d):
    """The name a draft goes by: the volume it is the draft of, else its first Word file's name."""
    return __import__("draftof").name_of(lib, d)                # 4.193.0 (DV2): the whole response by name


def draft_named(lib, name):
    for d in lib.all:
        if d.get("draft") and name_of(lib, d) == name:
            return d
    return None


def _on_documents(lib, path):
    import docversions as DVS
    try:
        return lib.find_sha(DVS.sha256_cached(path)) is not None
    except OSError:
        return True                                         # a file that cannot be read is not offered


def offers(ws, M, lib=None):
    lib = lib or DV._library(ws)
    if lib is None or ws is None:
        return []
    import programs as PG
    if PG.holds(ws):
        return []
    out, f = [], DV.folders(ws)
    vols = DV.volumes(M) if M is not None and getattr(M, "outline", None) else []
    for v in vols:
        p = DV.newest(f.get(v))
        if p and not _on_documents(lib, p):
            d = draft_named(lib, v) or (draft_named(lib, __import__("draftof").WHOLE_WORDS) if len(vols) == 1 else None)
            out.append({"volume": v, "path": p, "doc": d["id"] if d else ""})
    for p in DV.every(f.get(DV.LOOSE, "")):
        if not _on_documents(lib, p):
            d = draft_named(lib, os.path.splitext(os.path.basename(p))[0])
            out.append({"volume": "", "path": p, "doc": d["id"] if d else ""})
    return out


def words(got):
    if not got:
        return ""
    def one(o):
        return (f"{o['volume']}: " if o["volume"] else "") + os.path.basename(o["path"])
    if len(got) == 1:
        o = got[0]
        return (f"{one(o)} is in the {'volume' if o['volume'] else 'drafts'}'s folder and not on Documents yet. "
                + ("It becomes the next draft." if o["doc"] else "It becomes Draft 1."))
    return (f"{len(got)} Word files in the volumes' folders are not on Documents yet: "
            + "; ".join(one(o) for o in got[:4]) + (" ..." if len(got) > 4 else "") + ".")


# ------------------------------------------------------------------ the filing
def plan_one(lib, path, likeness=True):
    import docintake as DI
    got = DI.plan(lib, [path], category="ours", by_likeness=likeness)
    return got[0] if got else None


def match(entry):
    """The document the plan matched the file to: its version, else (4.234.0, NR1: the plan never makes a likeness a
    version) the closest document when the match is strong. File as the next draft is his own pick, so the draft its
    words match is still the one it is filed to."""
    if entry.get("choice") == "version":
        return entry.get("doc")
    best = entry.get("best")
    return best[0].get("id") if best and __import__("docversions").Library.band(best[1]) == "strong" else None


def likely(lib, entry):
    """The draft the file most likely is: the one its words match, else the only one, else a new draft."""
    ids = [d["id"] for d in lib.all if d.get("draft")]
    doc = match(entry)
    if doc in ids:
        return doc
    return ids[0] if len(ids) == 1 else ""


def file_draft(lib, path, doc_id="", entry=None):
    import docintake as DI
    e = entry or plan_one(lib, path)
    if e is None:
        return None
    if e.get("dup"):                                        # Documents holds this very file already
        d = lib.doc(e["dup"][0].get("id")) or e["dup"][0]
        if d.get("category", "customer") != "ours" and not d.get("draft"):
            return d, "other"                               # the customer's file, or a reference: never made a draft
        d["draft"] = True
        VL.draft_labels(d)                                 # 4.203.0: its versions read Draft N
        lib.save()
        return d, "same"
    e["choice"], e["doc"], e["role"] = ("version", doc_id, "reference") if doc_id else ("new", None, "reference")
    e["category"], e["draft"] = "ours", True              # 4.203.0: labelled Draft N, never Amendment N
    made = DI.apply(lib, [e])
    if not made:
        return None
    d = made[0][0]
    d["draft"] = True
    lib.save()
    return d, "added"


def default_place(lib, offer):
    """Where the folder question starts (DF1, call e; Nicholas 2026-12-15: "I want to define that upon upload and should
    still have the flexibility to move if needed"): a new version beside its draft; a new draft in the folder that gives
    Draft (an older effort's Drafts), else the volumes' folder (01_Proposal); "" (the effort's folder) without either."""
    import docfolders as F
    import typemarks as T
    if not F.root(lib):
        return None
    have = F.places(lib)
    d = lib.doc(offer.get("doc") or "") if offer.get("doc") else None
    if d is not None:
        at = F.place_of(lib, d)
        if at != F.ELSEWHERE and (at == "" or at in have):
            return at
    give = next((p for p in have if T.folder_type(lib, p) == "draft"), None)
    if give is not None:
        return give
    vol = next(iter(F.role_places(lib, ("volumes",))), None)
    return vol if vol in have else ""


def _to_its_folder(lib, d, place):
    """The filed version's file goes to the folder asked for (DF1: no folder is remembered for drafts)."""
    try:
        import docfolders as F
        if place is None or not F.root(lib) or place == F.ELSEWHERE:
            return
        v = (d.get("versions") or [{}])[-1]
        if v.get("id") and F.place_of(lib, d) != place:
            F.move(lib, d["id"], place, only=[v["id"]])
            lib.save()
    except Exception:  # noqa: BLE001  filed all the same; it stays where Documents put it
        import diag
        diag.swallowed()


def file_next(ws, offer, lib=None, place=None):
    """place: the folder the file goes to (None: where default_place starts)."""
    lib = lib or DV._library(ws)
    if lib is None or not os.path.isfile(offer.get("path") or ""):
        return None
    entry = plan_one(lib, offer["path"])
    if entry is None:
        return None
    doc_id = offer.get("doc") or ""
    if not doc_id and not offer.get("volume"):              # the drafts' folder: the draft its words match, when one does
        m = match(entry)
        doc_id = m if m and (lib.doc(m) or {}).get("draft") else ""
    got = file_draft(lib, offer["path"], doc_id, entry)
    if got is None or got[1] == "other":
        return got
    d = got[0]
    if offer.get("volume") and not d.get("volume"):
        d["volume"] = offer["volume"]
        lib.save()
    if got[1] == "added":
        _to_its_folder(lib, d, default_place(lib, offer) if place is None else place)
    return got


def file_all(ws, M, ask=None):
    """ask(offer, first) -> the folder, or None to leave that file for now (DF1: the page asks where each file goes)."""
    lib = DV._library(ws)
    n = 0
    for o in offers(ws, M, lib):
        place = None
        if ask is not None:
            place = ask(o, default_place(lib, o))
            if place is None:
                continue
        got = file_next(ws, o, lib, place)
        n += bool(got and got[1] != "other")
    return n


# ------------------------------------------------------------------ a term's volumes
def sync_volumes(L, ws, read):
    """Used in volumes for every listed term: the drafts just read (read: their names) that use it, in the text or a
    figure, added to the volumes it had. 4.230.0 (DL1): a draft that no longer uses a term does not take its volume away;
    the term shows red (No longer found) on Lists and he takes it out or keeps it. Returns how many rows changed."""
    import acrfound as AF
    if L is None or ws is None or not read:
        return 0
    text, figs = ws.get(AF.TEXT_KEY, {}) or {}, ws.get(AF.FIG_KEY, {}) or {}
    n = 0
    for t, row in L.rows.items():
        old = [v.strip() for v in str(row.get("Used in volumes") or "").split(";") if v.strip()]
        uses = set(text.get(t) or {}) | set(figs.get(t) or {})
        new = old + [v for v in read if v in uses and v not in old]
        if new != old:
            row["Used in volumes"] = "; ".join(new)
            n += 1
    return n
