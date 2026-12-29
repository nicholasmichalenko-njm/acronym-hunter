"""What is laid over what (4.370.0, open item 302): the rows of a matrix (this effort's own, one brought in before, or a
file), and the solicitation's pieces (as shredded, and the words of the customer documents that are not shredded, the
newest version of each). The matrix and the documents are only read. Rules only (No AI); nothing leaves the PC."""
import os
import re

import diag
import matrixover as MO
import ocrpdf

READS = (".docx", ".pdf", ".xlsx", ".pptx", *ocrpdf.IMAGES)
_kept = {}                                            # a document's pieces while the app is open, by its path, size and time


class Solicitation:
    """passages (matrixover.passages, each with "decision"), files in order, paths {file: path}, failed [(file, why)]."""

    def __init__(self):
        self.passages, self.files, self.paths, self.failed = [], [], {}, []


def chunks(path, say=None):
    import app_gui
    return app_gui.rfp_chunks(path, say)


def own(M):
    """This effort's matrix as rows: every piece kept in it, as the customer wrote it."""
    import assignlinks as AL
    out = []
    for p, it in zip(MO.passages([it for it in M.items if it.get("decision") in ("Keep", "Context")]),
                     [it for it in M.items if it.get("decision") in ("Keep", "Context") and " ".join(str(it.get("text") or "").split())]):
        out.append({"n": it["id"], "text": p["full"], "ref": AL.ref_of(it), "owner": it.get("owner", ""), "own": {}})
    return out


def books(effort_path):
    """[(name, path)]: matrices brought in before, the newest first (the copies kept in Matrix Versions)."""
    import effortfolders as EF
    if not effort_path:
        return []
    try:
        folder = os.path.join(EF.root(effort_path), "Matrix Versions")
        got = [os.path.join(folder, n) for n in os.listdir(folder)
               if re.search(r" \(theirs, \d{4}-\d\d-\d\d\)( \d+)?\.(xlsx|xlsm|docx|docm)$", n, re.I) and not n.startswith("~$")]
        got.sort(key=os.path.getmtime, reverse=True)
    except OSError:
        return []
    return [(os.path.splitext(os.path.basename(p))[0], p) for p in got]


def documents(ws):
    """[(name, [the path of each version, the oldest first])]: the customer documents Shred reads or would: not one kept to
    look at, taken off Shred's list or no longer in force."""
    if ws is None:
        return []
    import docversions as DV
    import toollists as TL
    on, off = TL.on(ws, "shred"), TL.out(ws, "shred")
    lib = DV.Library(ws.p("documents")).load()
    out = []
    for d in lib.docs:
        if d.get("withdrawn") or d["id"] in off or (d["id"] not in on and DV.use_key(lib.role_of(d)) != DV.use_key("matrix")):
            continue
        ps = [v.get("path", "") if os.path.isfile(v.get("path", "")) else lib.path_of(v) for v in d.get("versions", [])]
        if ps:
            out.append((d["name"], ps))
    return out


def _pictures(path):
    """The pages of a file that are pictures: every page of a picture, the scanned pages of a PDF."""
    if ocrpdf.is_image(path):
        return None
    return set(ocrpdf.scanned_pages(path)) if path.lower().endswith(".pdf") else set()


def _read(path, folder, say):
    import compliance_read as CR
    st = os.stat(path)
    k = (os.path.normcase(os.path.abspath(path)), st.st_size, st.st_mtime_ns)
    if k not in _kept:
        copy = (lambda p, s: ocrpdf.page_copy(p, folder, progress=s)) if folder else None
        items, _heads, _src, _empty = CR.read_files([path], chunks, progress=say, page_copy=copy)
        for q in [q for q in _kept if q[0] == k[0]]:
            del _kept[q]
        _kept[k] = items
    return [dict(it) for it in _kept[k]]


def solicitation(ws, M=None, say=None):
    """The pieces a matrix is laid over. A document read here is not added to the shred."""
    import compliance_read as CR
    import setupdoc as SD
    out = Solicitation()
    old, items = set(), []
    if M is not None:
        import outsideplan as OP
        theirs = set(OP.theirs(M))
        items = [it for it in M.items if it["id"] not in theirs]
        old = set(SD.setup_of(M).get("superseded") or [])
    have = {it.get("file", "") for it in items}
    todo = []
    for _name, paths in documents(ws):
        names = [os.path.basename(p) for p in paths]
        if names[-1] in have:
            continue
        if os.path.isfile(paths[-1]) and paths[-1].lower().endswith(READS):
            todo.append(paths[-1])
            old |= set(names[:-1]) & have             # an older version is shredded: what it said is not asked for any more
    paths = {f: M.path_of(f) for f in have} if M is not None else {}
    for k, p in enumerate(todo):
        name = os.path.basename(p)
        try:
            got = _read(p, ws.p("page copies") if ws is not None else "", (lambda f, t, k=k: say((k + f) / len(todo), t)) if say else None)
        except Exception as e:  # noqa: BLE001  marked above CUI, damaged or protected: named, the others are checked
            diag.swallowed()
            out.failed.append((name, str(e)))
            continue
        for n, it in enumerate(got):
            it["id"] = f"+{k + 1}.{n + 1}"
        items = items + got
        have.add(name); paths[name] = p
    pics = {}
    for f, p in paths.items():
        try:
            pics[f] = _pictures(p) if p else set()
        except Exception:  # noqa: BLE001  the file is not there any more: its pieces are
            diag.swallowed()
            pics[f] = set()
    for it in items:
        on = pics.get(it.get("file", ""), set())
        if on is None or (on and MO.page_no(it) in on):
            it = dict(it, picture=True)
        got = MO.passages([it], old)
        if got:
            out.passages.append(dict(got[0], decision=it.get("decision", ""), place=it.get("place", ""), at=MO.page_no(it)))
    out.files = list(dict.fromkeys(p["file"] for p in out.passages if not p["old"]))
    out.paths = paths
    return out


def rows_of(path, config_dir=None, read=None):
    """(rows, book, sheet, roles): a matrix in a file, its columns read as they were set before. ValueError in plain words."""
    import outsidematrix as OM
    book = read or OM.read(path)
    sheet = book["sheets"][book["best"]]
    roles = OM.roles_for(sheet, config_dir)
    return OM.rows(sheet, roles)[0], book, sheet, roles
