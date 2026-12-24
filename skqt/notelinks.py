"""From a place a note was sent to, back to the note (4.331.0, NT-2 of claude/stationkeeper-overview-direction.md, "Notes"; open
item 259). A line that came from a note always says so; opening its source opens the note on Overview's Notes tab.

follow(host, nid)                    the note, on its tab
html(line)                           a line for a rich label, its source a link (Outline, Everything for this section)
matrix(page), opened(page, index)    the matrix's cells: a tip, and a double-click opens the note
checklist_rows(host), checklist_card(page, row)    Submission Checklist's lines from notes, and their side card
notesend.py holds the rules (No AI); nothing leaves the PC."""
import html as H

import diag
import effortrec as R
import notesend as NS
from . import design as D
from .titlecase import keep

TIP = "Double-click to open the note this line came from"
ROLE = 0x0100 + 71                                       # Qt.UserRole + 71: the notes in a cell


def _rec(host):
    return R.Record(host.ws.root) if getattr(host, "ws", None) is not None else None


def follow(host, nid):
    if not nid:
        return False
    host.go("notes")
    return host.notes_page.open_note(nid)


def html(line):
    nid, src = getattr(line, "nid", ""), getattr(line, "source", "")
    if not nid or not src:
        return H.escape(line)
    return f"<a href='{H.escape(nid)}'>{H.escape(src)}</a>{H.escape(line[len(src):])}"


# ------------------------------------------------------------------ the matrix
def matrix(page):
    """After the preview is drawn: the cells with a note's line know which."""
    rec = _rec(page.host)
    got = NS.by_section(rec) if rec is not None else {}
    for r, it in enumerate(page._shown):
        mine = got.get(it.get("map") or "", []) if got else []
        for c in range(page.model.columnCount()) if mine else ():
            cell = page.model.item(r, c)
            nids = [x["nid"] for x in mine if x["nid"] and x["line"] + ": " in cell.text()] if cell is not None else []
            if nids:
                cell.setData(list(dict.fromkeys(nids)), ROLE); cell.setToolTip(TIP)


def opened(page, index):
    nids = index.data(ROLE) if index.isValid() else None
    if not nids:
        return False
    if len(nids) == 1:
        return follow(page.host, nids[0])
    from PySide6.QtGui import QCursor
    from PySide6.QtWidgets import QMenu
    import noteslist as NB
    m, rec = QMenu(page), _rec(page.host)
    for nid in nids:
        n = NB.get(rec, nid)
        if n is not None:
            m.addAction("Open " + NB.name_of(n).replace("&", "&&"), lambda nid=nid: follow(page.host, nid))
    keep(m)
    m.exec(QCursor.pos())
    return True


# ------------------------------------------------------------------ Submission Checklist
def checklist_rows(host):
    try:
        rec = _rec(host)
        return [{"key": "n:" + x["id"], "id": "", "text": x["text"], "file": "", "where": x["line"], "how": "From a Note", "nid": x["nid"], "sid": x["id"]}
                for x in (NS.checklist(rec) if rec is not None else [])]
    except Exception:  # noqa: BLE001  the page still opens
        diag.swallowed()
        return []


def checklist_card(page, r):
    from PySide6.QtWidgets import QHBoxLayout, QWidget
    page.card.title.setText("From a Note")
    page.body.addWidget(keep(D.label(r["text"])))
    page.body.addWidget(keep(D.label(r["where"], "muted")))
    page.body.addWidget(D.label("It came from a note, not the solicitation. It is listed here and changes no rule read from the customer's documents.", "muted"))
    row = QHBoxLayout(); row.setSpacing(D.SPACE["s"])
    if r["nid"]:
        row.addWidget(D.button("Open the Note", "primary", lambda: follow(page.host, r["nid"])))

    def back():
        NS.take_back(_rec(page.host), r["sid"])
        page.refresh()
    row.addWidget(D.button("Take Back", None, back, "The line leaves this page. The note stays under Notes"))
    row.addStretch(1)
    w = QWidget(); w.setLayout(row); page.body.addWidget(w)
    page.body.addStretch(1)
    return True
