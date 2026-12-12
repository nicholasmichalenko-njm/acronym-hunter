"""The matrix workbook read live, in the window (4.185.0, step ER5 of the effort workbook design; matrixlive holds the
rules).

  opened       when an effort's matrix opens: a row deleted in Excel while the app was closed is held.
  the tick     with the effort workbook's tick, every few seconds: when the matrix workbook changed on disk it is read,
               what changed in Excel comes in, the open page shows it and the status line says it. Undo takes it back.
  before a save   the same reading, in place of the old question Keep mine or Open theirs: both are kept, cell by cell.
  the line     on the Matrix page: how many rows removed in Excel wait (it opens the list, with Remove them and Put them
               back) and how many cells or rows the app could not use (it opens that list). Hidden when there are none.
  Open in Excel   in the Matrix page's bar: the matrix workbook itself.

Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QPushButton, QVBoxLayout

import diag
import matrixlive as ML
import outlinelive as OL
from . import design as D

EXCEL = "Open in Excel"
TRIES = 5                                            # readings that fail in a row before the old question is asked


def _data(w):
    ws = getattr(w, "ws", None)
    return ws.root if ws is not None else None


def _state(w):
    st = getattr(w, "_matrix_live", None)
    if st is None:
        st = w._matrix_live = {"bad": [], "obad": [], "fails": 0}
    return st


def opened(w, M, new=False):
    """A matrix was just set in the window."""
    st = _state(w)
    st["bad"], st["obad"], st["fails"] = [], [], 0
    d = _data(w)
    if d is None or new or not os.path.isfile(M.path):
        return 0
    try:
        base = ML.load_base(d)
        ML.keep_base(d, M)                           # the workbook as it was just read
        n = ML.opened(M, base)
    except Exception:  # noqa: BLE001  the window never stops over the workbook
        diag.swallowed()
        return 0
    if getattr(M, "outline_ids_new", False):         # a workbook from before 4.186.0: the headings' IDs are written
        M.pending = True
        w.save_timer.start()
    if n:
        M.pending = True
        w.save_timer.start()
        w.status(f"{n} row{'s' if n != 1 else ''} {'were' if n != 1 else 'was'} removed in Excel while Stationkeeper was closed "
                 f"and wait{'s' if n == 1 else ''} for you on the Matrix page: nothing is left out until you confirm.")
    return n


def wrote(w, M):
    """The app wrote the workbook from M: that is what the next reading compares with."""
    d = _data(w)
    if d is None:
        return
    try:
        ML.keep_base(d, M)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def _differs(w, M):
    """True when the workbook on disk is not the one last read or written here."""
    s = w.safety
    try:
        cur = os.path.getmtime(M.path)
    except OSError:
        return False
    if s.disk_mtime is None or abs(cur - s.disk_mtime) < 0.001:
        return False
    try:
        if s._sha(M.path) == s.disk_sha:             # touched (a sync tool), not changed
            s.disk_mtime = cur
            return False
    except OSError:
        return False
    return True


def read_in(w, M):
    """Read the workbook and bring it into M. Returns the plan, or None when it could not be read now."""
    d = _data(w)
    st = _state(w)
    try:
        m0 = os.path.getmtime(M.path)
        T = ML.read(M.path)
        base = ML.load_base(d)
        PO = OL.plan(M, T["outline"], (base or {}).get("outline"), T.get("by") or "", T.get("by") == ML.APP)
    except Exception:  # noqa: BLE001  half written by a sync tool, or held by Excel for a moment: read at the next tick
        diag.swallowed()
        st["fails"] += 1
        return None
    st["fails"] = 0
    said, snapped = [], False
    r = w.review
    if OL.changes(PO, M):                                # the outline first: a row may be placed in a heading typed with it
        if r is not None and r.M is M:
            r.snap("what was read from the matrix workbook")
            snapped = True
        _copy_outline(w, M)
        said = OL.apply(M, PO)
        diag.activity("outline_tab_read")
    P = ML.plan(M, T, base, T.get("by") or "")
    if ML.changes(P, M):
        if r is not None and r.M is M and not snapped:
            r.snap("what was read from the matrix workbook")
        said += ML.apply(M, P)
        diag.activity("matrix_workbook_read")
    try:
        ML.keep_read(d, T, P["ids"], PO["oids"])
    except Exception:  # noqa: BLE001
        diag.swallowed()
    P["write"] = ML.to_write(P) or OL.to_write(PO)
    st["obad"] = list(PO["bad"])
    w.safety.loaded(M.path)
    if w.safety.disk_mtime is not None and abs(w.safety.disk_mtime - m0) > 0.001:
        w.safety.disk_mtime, w.safety.disk_sha = m0, ""  # saved again while it was read: read again at the next tick
    st["bad"] = list(P["bad"])
    P["said"] = said
    return P


def tick(w, say=True):
    """With the effort workbook's tick. Returns the said lines."""
    r = getattr(w, "review", None)
    if r is None or _data(w) is None:
        return []
    M = r.M
    t = getattr(w, "_matrix_saver", None)
    if (t is not None and t.isRunning()) or not os.path.isfile(M.path) or not _differs(w, M):
        return []
    P = read_in(w, M)
    if P is None:
        return []
    said = P["said"]
    if said:
        _show(w)
    if P["write"] or M.pending:
        M.pending = True
        w.save_timer.start()
    refresh_lines(w)
    if said:
        w.title()
        if say:
            w.status("  ".join(said))
    return said


def before_save(w, M):
    """The workbook changed on disk since it was read here. True: it was read in, write. False: it could not be read
    now, wait and try again. None: it could not be read several times, ask as before."""
    if _data(w) is None:
        return None
    if w.ws is not None:
        try:
            w.ws.backup(M.path, "matrix", force=True)    # theirs, as it was, is a dated copy
        except Exception:  # noqa: BLE001
            diag.swallowed()
    P = read_in(w, M)
    if P is None:
        if _state(w)["fails"] >= TRIES:
            _state(w)["fails"] = 0
            return None
        w.save_timer.start()
        return False
    if P["said"]:
        _show(w)
        w.status("  ".join(P["said"]))
    refresh_lines(w)
    return True


def _copy_outline(w, M):
    """Before the Outline tab's changes come in: the outline as it was, once a day, in the effort's Outline Versions
    folder (a version is a dated copy of the tab)."""
    try:
        import datetime
        import effortfolders as EF
        from openpyxl import Workbook
        from openpyxl.styles import Font
        if not getattr(w, "effort_path", ""):
            return ""
        folder = os.path.join(EF.root(w.effort_path), "Outline Versions")
        p = os.path.join(folder, f"{os.path.splitext(os.path.basename(M.path))[0]} Outline {datetime.date.today():%Y-%m-%d}.xlsx")
        if os.path.exists(p):
            return p
        os.makedirs(folder, exist_ok=True)
        wb = Workbook()
        wb.remove(wb.active)
        OL.write(M, wb, Font)
        wb.save(p)
        return p
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return ""


def _show(w):
    try:
        pg = w.stack.currentWidget()
        fn = getattr(pg, "refresh", None)
        if callable(fn):
            fn()
        w.refresh_undo()
    except Exception:  # noqa: BLE001
        diag.swallowed()


def refresh_lines(w):
    for ln in list(getattr(w, "matrix_live_lines", [])):
        try:
            ln.fill()
        except RuntimeError:                             # its page is gone
            w.matrix_live_lines.remove(ln)


def open_book(w):
    """The matrix workbook, in Excel. Returns its path ("" when there is none)."""
    r = getattr(w, "review", None)
    if r is None:
        w.status("No matrix yet: read the customer's documents first.")
        return ""
    w.save_now()
    p = r.M.path
    if not os.path.isfile(p):
        w.status(f"{os.path.basename(p)} could not be written. Check that the effort's folder can be reached.")
        return ""
    diag.activity("matrix_workbook_opened")
    w.status(f"Opened {os.path.basename(p)}. To add a requirement, type its wording in the first empty row. "
             "What you save there is read within a few seconds.")
    return __import__("skqt.teamlibview", fromlist=["x"])._open(p)


def unused(w):
    """What the app could not use: [(row, column, what was typed, what it accepts)]."""
    r = getattr(w, "review", None)
    if r is None:
        return []
    out = [(lab, col, typed, "Keep, Context, Customer or Drop" if col == "Decision" else "A heading of the outline, as the Outline tab has it")
           for lab, col, typed in _state(w)["bad"]]
    out += [(f"Outline: {lab}", col, typed, takes) for lab, col, typed, takes in _state(w).get("obad", [])]
    for lr in getattr(r.M, "outline_loose", None) or []:
        out.append(("Outline: a row with no title", "Title", "; ".join(f"{k}: {v}" for k, v in list(lr.items())[:4]),
                    "The heading's title; the row is kept as typed until it has one"))
    for lr in getattr(r.M, "loose", None) or []:
        out.append(("A row with no wording", "Requirement", "; ".join(f"{k}: {v}" for k, v in list(lr.items())[:4]),
                    "The requirement's wording; the row is kept as typed until it has one"))
    return out


def answer(w, ids, confirm):
    """Remove the held rows for good, or put them back. Returns how many."""
    r = getattr(w, "review", None)
    if r is None or not ids:
        return 0
    r.snap("removing what was deleted in Excel" if confirm else "putting back what was deleted in Excel")
    heads = {i for i, _l, _n in OL.held(r.M)} & set(ids)
    n = (ML.confirm if confirm else ML.put_back)(r.M, [i for i in ids if i not in heads])
    n += (OL.confirm if confirm else OL.put_back)(r.M, heads)
    if n:
        diag.activity("matrix_held_answered")
        w.changed()
        _show(w)
        w.toast(f"{n} removed" if confirm else f"{n} put back")
    refresh_lines(w)
    return n


# ------------------------------------------------------------------ the line on the Matrix page
class MatrixLine(QFrame):
    def __init__(self, host):
        super().__init__()
        self.host = host
        t = D.tokens()
        self.setStyleSheet(f"QPushButton#bookLink{{border:none;background:transparent;color:{t['accent']};text-align:left;padding:2px 0}}")
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["m"])
        self.b_held = QPushButton(""); self.b_held.setObjectName("bookLink")
        self.b_held.setToolTip("Rows deleted in the matrix workbook. Each one stays in the setup, the checks and the exports "
                               "until someone removes it here or puts it back.")
        self.b_held.clicked.connect(lambda _c=False: open_held(self.host))
        self.b_unused = QPushButton(""); self.b_unused.setObjectName("bookLink")
        self.b_unused.setToolTip("Cells and rows of the matrix workbook the app could not use, and what each accepts. Nothing is changed.")
        self.b_unused.clicked.connect(lambda _c=False: open_unused(self.host))
        h.addWidget(self.b_held); h.addWidget(self.b_unused); h.addStretch(1)
        if not hasattr(host, "matrix_live_lines"):
            host.matrix_live_lines = []
        host.matrix_live_lines.append(self)
        self.fill()

    def fill(self):
        r = getattr(self.host, "review", None)
        n = len(waiting(self.host))
        k = len(unused(self.host))
        self.b_held.setText(f"{n} row{'s' if n != 1 else ''} or heading{'s' if n != 1 else ''} removed in Excel wait{'s' if n == 1 else ''} for you")
        self.b_unused.setText(f"{k} cell{'s' if k != 1 else ''} or row{'s' if k != 1 else ''} in the matrix workbook could not be used")
        self.b_held.setVisible(n > 0)
        self.b_unused.setVisible(k > 0)
        self.setVisible(n > 0 or k > 0)


# ------------------------------------------------------------------ the lists
def waiting(w):
    """What was removed in Excel and waits: [(id, what, reference, wording, who or the note, when)]."""
    r = getattr(w, "review", None)
    if r is None:
        return []
    return ([(i, "Requirement", ref, text, who, when) for i, ref, text, when, who in ML.held(r.M)]
            + [(i, "Heading", lab, "", note.split(". Still")[0], "") for i, lab, note in OL.held(r.M)])


def open_held(w, run=True):
    """The rows removed in Excel that wait. Returns the dialog."""
    from .effortbookview import _table
    rows = waiting(w)
    d = QDialog(w); d.setWindowTitle("Removed in Excel, waiting for you"); d.resize(900, 420)
    v = QVBoxLayout(d)
    d.note = D.label("These were deleted in the matrix workbook. Nothing has been left out: each one is still in the setup, "
                     "the checks and the exports. Remove the ones that should go, or put them back. Undo takes either back. "
                     "A heading that is removed gives its rows to the heading above it.", None)
    v.addWidget(d.note)
    d.table = _table([(what, i if what == "Requirement" else "", ref, text, who, when) for i, what, ref, text, who, when in rows],
                     ["What", "ID", "Reference or heading", "Wording", "Workbook last saved by", "Removed on"])
    from PySide6.QtWidgets import QAbstractItemView
    d.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
    v.addWidget(d.table, 1)

    def picked():
        got = sorted({ix.row() for ix in d.table.selectionModel().selectedRows()})
        return [rows[i][0] for i in got if i < len(rows)]

    def act(confirm):
        ids = picked()
        if not ids:
            w.status("Pick one or more rows first.")
            return
        answer(w, ids, confirm)
        if run:
            d.accept()
            if waiting(w):
                open_held(w)

    row = QHBoxLayout()
    d.b_remove = D.button("Remove from the matrix", "primary", lambda: act(True), "The picked rows leave the matrix, the setup and the exports")
    d.b_back = D.button("Put back", None, lambda: act(False), "The picked rows are written on the Compliance Matrix tab again")
    for b in (d.b_remove, d.b_back):
        b.setEnabled(bool(rows))
        row.addWidget(b)
    row.addWidget(D.button(EXCEL, None, lambda: open_book(w)))
    row.addStretch(1); row.addWidget(D.button("Close", "ghost", d.reject)); v.addLayout(row)
    if rows:
        d.table.selectAll()
    d.picked, d.act = picked, act
    w.matrix_held_dialog = d
    if run:
        d.exec()
    return d


def open_unused(w, run=True):
    """Every cell or row of the matrix workbook the app could not use. Returns the dialog."""
    from .effortbookview import _table
    rows = unused(w)
    d = QDialog(w); d.setWindowTitle("Cells the app could not use"); d.resize(900, 420)
    v = QVBoxLayout(d)
    name = os.path.basename(w.review.M.path) if w.review is not None else "The matrix workbook"
    v.addWidget(D.label(f"{name}: {len(rows)} cell{'s' if len(rows) != 1 else ''} or row{'s' if len(rows) != 1 else ''} could not be "
                        "used. The matrix keeps what it had. Correct each one in Excel; the app reads it within a few seconds of the "
                        "save. A cell listed here is put back to what the matrix holds the next time the app writes the workbook.", None))
    d.table = _table(rows, ["Row", "Column", "What was typed", "What it accepts"])
    v.addWidget(d.table, 1)
    row = QHBoxLayout(); row.addWidget(D.button(EXCEL, None, lambda: open_book(w))); row.addStretch(1)
    row.addWidget(D.button("Close", "ghost", d.accept)); v.addLayout(row)
    w.matrix_unused_dialog = d
    if run:
        d.exec()
    return d
