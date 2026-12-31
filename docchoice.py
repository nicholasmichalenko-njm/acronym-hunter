"""One Select a Document list for every tool, read from Documents (4.338.0; step AD-3 of
claude/stationkeeper-documents-hub-direction.md, call j; Nicholas's card of 2026-12-23 20:19 MT, "Pick it in the tool, no
Send To"). Copy Review, Readability and Check a Draft looked in one folder, so a draft in a folder inside it, and every
document of a program, was missing.

rows(ws, tool, folder="") -> [Row], what the tool can read: the documents whose type suggests the tool first, then the
    rest, by name, each with its folder and version. In a program every document is suggested: its types are labels. folder
    (the effort's folder for drafts): a file there that Documents does not hold yet, or holds as an earlier version, comes
    after the suggested ones, as those tools listed it before.
newest(ws, rows) -> the newest draft of each volume, the newest first (Check a Draft's list, Readability's first pick).
words(row) -> the line: the name, then the folder and the version.
of_path(ws, path), of_name(ws, file name) -> the document's id, or ""
Row: id ("" for a file not on Documents), name, path, place, version, kinds, suggested
Standard library only; rules only (No AI); nothing leaves the PC."""
import collections
import os

import docfolders as F
import draftof as DO
import draftvols as DV
import toollists as TL
import typemarks as T

Row = collections.namedtuple("Row", "id name path place version kinds suggested")
WORD = (".docx",)
OFFICE = (".docx", ".docm", ".xlsx", ".xlsm", ".pptx", ".pptm")
PICTURES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".svg")
DECKS = (".pptx", ".pptm")
READS = {"techedit": WORD + DECKS, "readability": WORD, "audit": OFFICE, "fixcopy": OFFICE + (".dotx", ".dotm"),
         "graphics": PICTURES + (".docx", ".pptx"),
         "resumes": (".docx", ".docm", ".pdf")}                    # 4.369.0 (RP-1)
SUGGESTS = dict(TL.SUGGESTS, techedit=("draft",), readability=("draft",), audit=("draft",), fixcopy=("draft",), resumes=("draft",))
ELSEWHERE, NOT_YET = "kept elsewhere on this PC", "not on Documents yet"


def reads(tool, path):
    """Whether the tool can read this kind of file."""
    ext = os.path.splitext(path or "")[1].lower()
    if tool == "redline":
        import redlineprep as RP
        return bool(RP.kind(path))
    if tool in READS:
        return ext in READS[tool]
    if tool == "acronyms":
        import app_gui as A
        return ext in A.SUPPORTED_EXTS
    return bool(ext)


def _suggested(lib, d, tool, path):
    if T.side(lib) == "program":
        return True
    if tool == "graphics":
        return path.lower().endswith(PICTURES)
    return any(k in SUGGESTS.get(tool, ()) for k in T.of(lib, d))


def _loose(lib, folder, tool, have):
    """The files in the drafts' folder that no row shows: not on Documents yet, or an earlier version of a draft."""
    import editednext as EN
    import newestdraft as ND
    out = []
    if not folder or not os.path.isdir(folder):
        return out
    for n in sorted(os.listdir(folder), key=str.casefold):
        p = os.path.join(folder, n)
        if n.startswith("~$") or os.path.normcase(p) in have or not os.path.isfile(p) or not reads(tool, p) or EN.is_copy(p):
            continue
        held = ND._held(lib, p)
        if held is None:
            out.append(Row("", os.path.splitext(n)[0], p, F.rel(lib, folder) or "", NOT_YET, (), True))
            continue
        d, v = held
        last = lib.latest(d)["id"] == v["id"]
        if last and os.path.normcase(lib.path_of(v) or "") in have:
            continue                                        # Documents keeps its own copy of this very file
        out.append(Row(d["id"], d["name"], p, F.rel(lib, folder) or "", v.get("label", "") + ("" if last else ", an earlier version"),
                       tuple(T.names(lib, d)), last))
    return out


def rows(ws, tool, folder="", lib=None):
    lib = lib or (DV._library(ws) if ws is not None else None)
    if lib is None:
        return []
    out = []
    for d in lib.all:
        v = lib.latest(d) if d.get("versions") else None
        p = lib.path_of(v) if v else ""
        if not p or not os.path.isfile(p) or not reads(tool, p):
            continue
        out.append(Row(d["id"], d["name"], p, F.place_of(lib, d), v.get("label", ""), tuple(T.names(lib, d)), _suggested(lib, d, tool, p)))
    out += _loose(lib, folder, tool, {os.path.normcase(r.path) for r in out})
    return sorted(out, key=lambda r: (not r.suggested, not r.id, r.name.casefold(), r.path))      # 4.378.0 (D42 ad): one not on Documents after them


def newest(ws, got, lib=None):
    """Of an effort's suggested rows, the newest draft of each volume, the newest first (4.363.0, LU-2). A draft whose volume was
    never asked, or that is the whole response (where Draft of starts while there is no structure), stands for itself. A file not on Documents is no draft yet. In a program: every row."""
    lib = lib or (DV._library(ws) if ws is not None else None)
    if lib is None:
        return []
    if T.side(lib) == "program":
        return [r for r in got if r.suggested]
    best = {}
    for r in got:
        d = lib.doc(r.id) if r.suggested and r.id else None
        if d is None:
            continue
        when = str((lib.latest(d) or {}).get("added") or "")
        k = d["volume"] if d.get("volume") not in (None, "", DO.WHOLE) else r.id
        if k not in best or when > best[k][0]:
            best[k] = (when, r)
    return [r for _w, r in sorted(best.values(), key=lambda x: x[0], reverse=True)]


def words(r):
    place = ELSEWHERE if r.place == F.ELSEWHERE else (r.place or "").replace("/", " > ")
    kind = "PowerPoint" if (r.path or "").lower().endswith(DECKS) else ""       # 4.371.0 (D93): a deck beside a Word draft of the same name
    more = "; ".join(x for x in (kind, place, r.version) if x)
    return f"{r.name}  ({more})" if more else r.name


def of_path(ws, path):
    """The document this file is: the file itself, or the same contents."""
    lib = DV._library(ws) if ws is not None and path else None
    if lib is None:
        return ""
    want = os.path.normcase(os.path.abspath(path))
    for d in lib.all:
        for v in d.get("versions") or []:
            p = lib.path_of(v)
            if p and os.path.normcase(os.path.abspath(p)) == want:
                return d["id"]
    return ""


def of_name(ws, name):
    """The document a tool knows by its file's name (Shred), or ""."""
    d = TL.doc_of_path(DV._library(ws), name) if ws is not None and name else None
    return d["id"] if d else ""
