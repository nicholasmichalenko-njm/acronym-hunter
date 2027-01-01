"""The effort's own workbook in the window (4.177.0, ER1 of claude/stationkeeper-the-record-and-the-app-direction.md,
"The effort workbook"; effortbook holds the rules).

  the tick     when an effort opens and every few seconds after: the workbook is written the first time, read when it
               changed and written when the app changed the effort. What happened is said in the status line; the
               open page reads the effort again when the tick changed it.
  the line     on the Calendar card: how many changes typed in Excel are waiting for the proposal manager (it opens
               the list) and how many cells the app could not use (it opens that list). Hidden when there are none.
  the list     what waits: what, what is in effect now, what was typed, who last saved the workbook. The proposal
               manager has Accept and Keep what is in effect; anyone else sees the list and is told who decides.
  held rows    4.187.2 (OV4; open item 151): rows deleted in Excel from the effort's tabs stay in the effort and wait
               (effortbookhold). The line counts them and opens their list: the proposal manager has Put back and
               Remove; anyone else sees the list and is told who decides.
  Open in Excel   on the Calendar card, in the place Template... had.

Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QFrame, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout)

import diag
import effortbook as EB
from . import design as D

INTERVAL_MS = 15000
EXCEL = "Open in Excel"
HELD_TIP = "Rows deleted in the effort's workbook. They stay in the effort until the proposal manager removes them or puts them back."
_LIST = {}                                           # {the effort's list: (its stamp, what it shows)}


def install(w):
    from PySide6.QtCore import QTimer
    from .teamlibview import on
    w.effort_book_timer = QTimer(w, interval=INTERVAL_MS, timeout=lambda: tick(w))
    if on():
        w.effort_book_timer.start()


def is_pm(w):
    """Whether the person at this PC is the proposal manager of the open effort."""
    import roleaccess as RA
    try:
        return w.profile()[0] == RA.PM
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return False


def _me(w):
    from .modes import settings
    return ((settings() or {}).get("my_name") or "").strip() or None


def shown(w):
    """The customer and the solicitation number, from the effort's list (read again only when the list changed)."""
    import effort as E
    import effortbookfile as F
    p = w.effort_path
    stamp = EB._stamp(E.store(p))                        # 4.183.0 (ER3): the app's copy once the list is carried over
    got = _LIST.get(p)
    if got is None or got[0] != stamp:
        try:
            L = E.EffortList(p, w.effort_name).load()
            got = (stamp, {F.CUSTOMER: L.client or "", F.SOLICITATION: L.solicitation or ""})
        except Exception:  # noqa: BLE001  a list that cannot be read now: the rows are left out, never blanked
            diag.swallowed()
            got = (stamp, None)
        _LIST.clear()
        _LIST[p] = got
    return got[1]


def _putter(w):
    """4.187.0 (ER6): a Customer or Solicitation number typed on the Effort tab goes into the effort's list and the
    effort registry, as one typed on Customer information does (skqt.sharedfacts). Raises when the list cannot be saved
    (open in Excel): the workbook is then read again after its next save, and nothing is lost."""
    def put(vals):
        import effortbookfile as F
        from . import sharedfacts as SF
        L = SF.effort_list(w)
        if L is None:
            raise OSError("the effort's list could not be read")
        for k, attr in ((F.CUSTOMER, "client"), (F.SOLICITATION, "solicitation"), (F.OPP, "internal_no")):
            if k in vals:
                setattr(L, attr, vals[k])
        L.pending = True
        L.save()
        if F.OPP in vals:
            w.ws.set(__import__("effortnumber").KEY, vals[F.OPP])      # 4.378.0 (D103): headers and footers read it here
        _LIST.clear()
        try:
            SF._put(w)(L)
        except Exception:  # noqa: BLE001  the registry catches up when the effort opens again
            diag.swallowed()
    return put


def tick(w, force=False):
    """Bring the open effort and its workbook together and say what happened. Returns the said lines."""
    if getattr(w, "ws", None) is None or not getattr(w, "effort_path", "") or __import__("skqt.offthread", fromlist=["x"]).busy(w):
        return []                                        # 4.375.0: not under a job's cover; the next look
    _flush(w)
    first = []
    try:                                                 # 4.185.0 (ER5): the matrix workbook, read when it changed
        first = __import__("skqt.matrixliveview", fromlist=["x"]).tick(w, say=False)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    try:
        res = EB.tick(w.ws, w.effort_path, w.effort_name, who=_me(w), shown=shown(w), force=force, put_shown=_putter(w))
    except Exception:  # noqa: BLE001  the window never stops over the workbook
        diag.swallowed()
        res = None
    if res is None:
        if first:
            w.status("  ".join(first))
        return first
    said = first + list(res.get("said") or [])
    acr = any(str(c).startswith(("acronyms", "decisions")) for c in res.get("changed") or ())
    if acr or res.get("lists"):
        _acronyms(w, bool(res.get("lists")))
    if res.get("changed"):
        _reread(w)
    refresh_lines(w)
    if said:
        w.status("  ".join(said))
    return said


def _flush(w):
    """4.182.0 (ER2): meeting notes being typed on the open page are saved before the workbook is read, so reading it
    never throws away what the person is typing (a cell changed in both places keeps the workbook's, and is said)."""
    try:
        pg = getattr(w, "meetings_page", None)
        if pg is not None and pg.isVisible() and pg.notes.document().isModified():
            pg.save_fields()
            pg.notes.document().setModified(False)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    try:                                                 # 4.183.0 (ER3): a decision on the Acronyms page not yet written
        s = getattr(getattr(w, "acronym_page", None), "session", None)
        if s is not None:
            s.flush()
    except Exception:  # noqa: BLE001
        diag.swallowed()


def _acronyms(w, lists):
    """4.183.0 (ER3): the Acronyms page takes what was read from the workbook: the list as the app's copy now holds it,
    and the customer's lists when a tab of theirs was added, changed or taken out."""
    try:
        ap = getattr(w, "acronym_page", None)
        s = getattr(ap, "session", None)
        if s is None:
            return
        if s.effort is not None:
            s.effort.load()
            s.apply_effort()
        if lists:
            s.set_client_lists(w.ws.get("client_lists", []) or [])
            __import__("skqt.acrlate", fromlist=["x"]).apply(ap, "The customer's lists were read from the effort's workbook")
    except Exception:  # noqa: BLE001
        diag.swallowed()


def _reread(w):
    """The open page reads the effort again (the matrix is not touched, so nothing is marked as changed)."""
    try:
        pg = w.stack.currentWidget()
        fn = getattr(pg, "refresh", None)
        if callable(fn):
            fn()
        w.title()
    except Exception:  # noqa: BLE001
        diag.swallowed()


def refresh_lines(w):
    for ln in list(getattr(w, "effort_book_lines", [])):
        try:
            ln.fill()
        except RuntimeError:                             # its page is gone
            w.effort_book_lines.remove(ln)
    ov = getattr(w, "overview_page", None)               # OP2, OP3 (4.261.0): Overview's lines follow too
    if ov is not None and getattr(ov, "data", None) is not None:
        try:
            ov.show_book()
        except Exception:  # noqa: BLE001
            diag.swallowed()


def open_book(w, tab=""):
    """The effort's workbook, in Excel. One never written yet is written first. Returns its path ("" when there is none)."""
    if getattr(w, "ws", None) is None or not getattr(w, "effort_path", ""):
        return ""
    p = EB.book_path(w.effort_path, w.effort_name)
    if not os.path.isfile(p):
        tick(w)
    if not os.path.isfile(p):
        w.status(f"{os.path.basename(p)} could not be written. Check that the effort's folder can be reached.")
        return ""
    diag.activity("effort_record_book_opened")
    w.status(f"Opened {os.path.basename(p)}." + (f" These rows are on its {tab} tab." if tab else "")
             + " What you save there is read within a few seconds.")
    return __import__("skqt.teamlibview", fromlist=["x"])._open(p)


def answer(w, fact, accept):
    """The proposal manager's answer to one waiting change. False when the person is not the proposal manager;
    True when done; the reason in words when it could not be done."""
    if not is_pm(w):
        return False
    fn = EB.accept if accept else EB.keep
    got = fn(w.ws, w.effort_path, w.effort_name, fact, who=_me(w))
    _reread(w)
    refresh_lines(w)
    if got is True:
        w.toast(f"{fact}: accepted" if accept else f"{fact}: kept as it was")
    else:
        w.status(str(got))
    return got


# ------------------------------------------------------------------ rows deleted in Excel, where they matter
def held_words(n):
    return f"{n} row{'s' if n != 1 else ''} deleted in Excel {'are' if n != 1 else 'is'} waiting for the proposal manager"


class HeldLine(QPushButton):
    """4.379.0 (D103, 6): on Overview, and on Tasks for its own rows (tab); before, only above the Calendar. Opens the list."""
    def __init__(self, host, tab=""):
        super().__init__("")
        self.host, self.tab = host, tab
        self.setObjectName("link"); self.setFlat(True); self.setCursor(Qt.PointingHandCursor); self.setToolTip(HELD_TIP)
        self.clicked.connect(lambda _c=False: open_held(self.host))
        if not hasattr(host, "effort_book_lines"):
            host.effort_book_lines = []
        host.effort_book_lines.append(self)
        self.fill()

    def fill(self):
        n = sum(1 for x in _held(getattr(self.host, "ws", None)) if not self.tab or x.get("tab") == self.tab)
        self.setText(held_words(n) if n else "")
        self.setVisible(n > 0)


# ------------------------------------------------------------------ the line on the Calendar card
class BookLine(QFrame):
    def __init__(self, host):
        super().__init__()
        self.host = host
        t = D.tokens()
        self.setStyleSheet(f"QPushButton#bookLink{{border:none;background:transparent;color:{t['accent']};text-align:left;padding:2px 0}}")
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["m"])
        self.b_waiting = QPushButton(""); self.b_waiting.setObjectName("bookLink")
        self.b_waiting.setToolTip("A due date, a stage or the proposal manager typed in the effort's workbook. "
                                  "Nothing changes until the proposal manager accepts it.")
        self.b_waiting.clicked.connect(lambda _c=False: open_waiting(self.host))
        self.b_refused = QPushButton(""); self.b_refused.setObjectName("bookLink")
        self.b_refused.setToolTip("The cells of the effort's workbook the app could not use, and what each accepts. No cell is changed.")
        self.b_refused.clicked.connect(lambda _c=False: open_refused(self.host))
        self.b_held = QPushButton(""); self.b_held.setObjectName("bookLink")
        self.b_held.setToolTip(HELD_TIP)
        self.b_held.clicked.connect(lambda _c=False: open_held(self.host))
        self.l_open = D.label(EB.OPEN_WORDS, "muted")          # OP3 (4.261.0): said for as long as it holds, not once
        self.l_open.setToolTip("Excel has the workbook open, so the app cannot write to it. Nothing is lost: the app "
                               "writes your changes within a few seconds of Excel closing it.")
        h.addWidget(self.l_open); h.addWidget(self.b_waiting); h.addWidget(self.b_held); h.addWidget(self.b_refused); h.addStretch(1)
        if not hasattr(host, "effort_book_lines"):
            host.effort_book_lines = []
        host.effort_book_lines.append(self)
        self.fill()

    def fill(self):
        ws = getattr(self.host, "ws", None)
        n, k, g = len(EB.waiting(ws)), len(EB.refused(ws)), len(_held(ws))
        self.b_waiting.setText(f"{n} change{'s' if n != 1 else ''} typed in Excel {'are' if n != 1 else 'is'} waiting for the proposal manager")
        self.b_refused.setText(f"{k} cell{'s' if k != 1 else ''} in the effort's workbook could not be used")
        self.b_held.setText(held_words(g))
        self.b_waiting.setVisible(n > 0)
        self.b_refused.setVisible(k > 0)
        self.b_held.setVisible(g > 0)
        held = EB.held_by_excel(ws)
        self.l_open.setVisible(held)
        self.setVisible(n > 0 or k > 0 or g > 0 or held)


# ------------------------------------------------------------------ the lists
def _table(rows, head):
    t = QTableWidget(len(rows), len(head)); t.setHorizontalHeaderLabels(head)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers); t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.verticalHeader().setVisible(False); t.horizontalHeader().setStretchLastSection(True)
    for i, r in enumerate(rows):
        for j, text in enumerate(r):
            t.setItem(i, j, QTableWidgetItem(str(text)))
    t.resizeColumnsToContents()
    return t


def open_waiting(w, run=True):
    """What was typed in Excel and waits for the proposal manager. Returns the dialog."""
    import branding as BR
    import effortrec as R
    items = EB.waiting(w.ws)
    d = QDialog(w); d.setWindowTitle("Typed in Excel, waiting for the proposal manager"); d.resize(860, 420)
    v = QVBoxLayout(d)
    pm = is_pm(w)
    name = ""
    try:
        name = BR.proposal_manager(R.Record(w.ws.root))
    except Exception:  # noqa: BLE001
        diag.swallowed()
    d.note = D.label("These were typed in the effort's workbook. Nothing has changed in the effort: each one waits until you "
                     "accept it, or keep what is in effect (the cell in the workbook is then put back)." if pm else
                     "These were typed in the effort's workbook. Nothing has changed in the effort. Only the proposal manager"
                     + (f" ({name})" if name else "") + " accepts them.", None)
    v.addWidget(d.note)
    d.table = _table([(x["fact"], x["now"] or "(not set)", x["typed"] or "(cleared)", x.get("by") or "", (x.get("since") or "").replace("T", " "))
                      for x in items], ["What", "In effect now", "Typed in Excel", "Last saved by", "Waiting since"])
    v.addWidget(d.table, 1)

    def act(accept):
        i = d.table.currentRow()
        if i < 0 or i >= len(items):
            w.status("Pick a row first.")
            return
        answer(w, items[i]["fact"], accept)
        left = EB.waiting(w.ws)
        if run:
            d.accept()
            if left:
                open_waiting(w)

    row = QHBoxLayout()
    d.b_accept = D.button("Accept", "primary", lambda: act(True), "The effort takes what was typed; the workbook's In effect follows")
    d.b_keep = D.button("Keep what is in effect", None, lambda: act(False), "The effort stays as it is; the typed cell is put back")
    for b in (d.b_accept, d.b_keep):
        b.setEnabled(pm and bool(items))
        row.addWidget(b)
    row.addWidget(D.button(EXCEL, None, lambda: open_book(w, "Effort")))
    row.addStretch(1); row.addWidget(D.button("Close", "ghost", d.reject)); v.addLayout(row)
    if items:
        d.table.selectRow(0)
    w.effort_waiting_dialog = d
    if run:
        d.exec()
    return d


def _held(ws):
    import effortbookhold as EH
    import effortrec as R
    if ws is None or not os.path.isfile(os.path.join(ws.root, "record.json")):
        return []
    try:
        return EH.held(R.Record(ws.root))
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []


def open_held(w, run=True):
    """Rows deleted in Excel, held for the proposal manager (4.187.2, OV4). Returns the dialog."""
    import branding as BR
    import effortbookhold as EH
    import effortrec as R
    items = _held(w.ws)
    d = QDialog(w); d.setWindowTitle("Deleted in Excel, waiting for the proposal manager"); d.resize(860, 420)
    v = QVBoxLayout(d)
    pm = is_pm(w)
    name = ""
    try:
        name = BR.proposal_manager(R.Record(w.ws.root))
    except Exception:  # noqa: BLE001
        diag.swallowed()
    d.note = D.label("These rows were deleted in the effort's workbook. They are still in the effort: put each back (it is "
                     "written into the workbook again) or remove it from the effort." if pm else
                     "These rows were deleted in the effort's workbook. They are still in the effort. Only the proposal manager"
                     + (f" ({name})" if name else "") + " puts them back or removes them.", None)
    v.addWidget(d.note)
    d.table = _table([(x["tab"], x["label"], x.get("by") or "", (x.get("at") or "").replace("T", " ")) for x in items],
                     ["Tab", "What it was", "Last saved by", "Found"])
    v.addWidget(d.table, 1)

    def act(back):
        i = d.table.currentRow()
        if i < 0 or i >= len(items):
            w.status("Pick a row first.")
            return
        if not is_pm(w):
            return
        rec = R.Record(w.ws.root)
        n = next((k for k, h in enumerate(EH.held(rec)) if h["key"] == items[i]["key"] and h["id"] == items[i]["id"]), -1)
        ok = EH.put_back(rec, n, who=_me(w)) if back else EH.remove(rec, n, EB.TABS, who=_me(w))
        if ok:
            w.toast(f"{items[i]['label']}: " + ("put back in the workbook" if back else "removed from the effort"))
            if back:
                tick(w)
        _reread(w)
        refresh_lines(w)
        if run:
            d.accept()
            if _held(w.ws):
                open_held(w)

    row = QHBoxLayout()
    d.b_back = D.button("Put back", "primary", lambda: act(True), "The row stays in the effort and is written into the workbook again")
    d.b_remove = D.button("Remove", None, lambda: act(False), "The row leaves the effort, as Remove on its page takes it")
    for b in (d.b_back, d.b_remove):
        b.setEnabled(pm and bool(items))
        row.addWidget(b)
    row.addWidget(D.button(EXCEL, None, lambda: open_book(w)))
    row.addStretch(1); row.addWidget(D.button("Close", "ghost", d.reject)); v.addLayout(row)
    if items:
        d.table.selectRow(0)
    w.effort_held_dialog = d
    if run:
        d.exec()
    return d


def open_refused(w, run=True):
    """Every cell of the effort's workbook the app could not use. Returns the dialog."""
    rows = EB.refused(w.ws)
    d = QDialog(w); d.setWindowTitle("Cells the app could not use"); d.resize(900, 420)
    v = QVBoxLayout(d)
    name = os.path.basename(EB.book_path(w.effort_path, w.effort_name)) if getattr(w, "effort_path", "") else "The effort's workbook"
    v.addWidget(D.label(f"{name}: {len(rows)} cell{'s' if len(rows) != 1 else ''} could not be used. No cell was changed, and the row "
                        "is left as it was typed. Correct each one in Excel; the app reads it within a few seconds of the save.", None))
    d.table = _table([(r["tab"], f"{r['row']}" + (f" ({r['name']})" if r.get("name") else ""), r["column"], r["typed"] or "(blank)",
                       r["allowed"]) for r in rows], ["Tab", "Row", "Column", "What was typed", "What it accepts"])
    v.addWidget(d.table, 1)
    row = QHBoxLayout(); row.addWidget(D.button(EXCEL, None, lambda: open_book(w))); row.addStretch(1)
    row.addWidget(D.button("Close", "ghost", d.accept)); v.addLayout(row)
    w.effort_refused_dialog = d
    if run:
        d.exec()
    return d


def _removed(ws):
    import effortbookhold as EH
    import effortrec as R
    if ws is None or not os.path.isfile(os.path.join(ws.root, "record.json")):
        return []
    try:
        return EH.removed(R.Record(ws.root))
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []


def open_removed(w, run=True):
    """4.256.0 (open item 150 c): Overview > More > Rows removed in Excel... A data call, a question, a truth or a customer
    person removed after it was deleted in Excel, and Put back. Returns the dialog."""
    import branding as BR
    import effortbookhold as EH
    import effortrec as R
    items = _removed(w.ws)
    d = QDialog(w); d.setWindowTitle("Rows removed in Excel"); d.resize(860, 420)
    v = QVBoxLayout(d)
    pm = is_pm(w)
    name = ""
    try:
        name = BR.proposal_manager(R.Record(w.ws.root))
    except Exception:  # noqa: BLE001
        diag.swallowed()
    if not items:
        words = "Nothing removed after it was deleted in Excel."
    elif pm:
        words = ("These rows were deleted in the effort's workbook and then removed from the effort. Put one back and it is in "
                 "the effort again, as it was, and written into the workbook.")
    else:
        words = ("These rows were deleted in the effort's workbook and then removed from the effort. Only the proposal manager"
                 + (f" ({name})" if name else "") + " puts them back.")
    d.note = D.label(words, None)
    v.addWidget(d.note)
    d.table = _table([(x["tab"], x["label"], x.get("by") or "", (x.get("at") or "").replace("T", " ")) for x in items],
                     ["Tab", "What it was", "Deleted in Excel by", "Removed"])
    v.addWidget(d.table, 1)

    def back():
        i = d.table.currentRow()
        if i < 0 or i >= len(items):
            w.status("Pick a row first.")
            return
        if not is_pm(w):
            return
        rec = R.Record(w.ws.root)
        n = next((k for k, x in enumerate(EH.removed(rec)) if x["n"] == items[i]["n"]), -1)
        if EH.restore(rec, n, who=_me(w)):
            w.toast(f"{items[i]['label']}: put back in the effort")
            tick(w)
        _reread(w)
        refresh_lines(w)
        if run:
            d.accept()
            if _removed(w.ws):
                open_removed(w)

    row = QHBoxLayout()
    d.b_back = D.button("Put back", "primary", back, "The row is in the effort again, as it was, and written into the workbook")
    d.b_back.setEnabled(pm and bool(items))
    row.addWidget(d.b_back)
    row.addStretch(1); row.addWidget(D.button("Close", "ghost", d.reject)); v.addLayout(row)
    if items:
        d.table.selectRow(0)
    w.effort_removed_dialog = d
    if run:
        d.exec()
    return d
