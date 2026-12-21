"""OP1 (4.261.0; Overview walk 1, item 7): the window's search also finds meetings by their notes, title, participants
and topics. A piece of the customer's documents comes first, as before; when no piece has the words, the first meeting
that does opens on Meetings with the words selected in its notes. Rules only; nothing leaves the PC."""
import diag
import meetings as MT


def _fields(m):
    yield m.get("notes") or ""
    yield m.get("title") or ""
    yield " ".join(m.get("participants") or [])
    for t in m.get("topics") or []:
        yield t.get("text") or ""


def find(rec, q):
    """The meetings whose words hold q (case ignored), newest first: [meeting]."""
    ql = " ".join((q or "").split()).casefold()
    if rec is None or not ql:
        return []
    return [m for m in MT.meetings(rec) if any(ql in " ".join(f.split()).casefold() for f in _fields(m))]


def _pick(pg, mid):
    for i in range(pg.list.count()):
        if pg.list.item(i).data(0x0100) == mid:          # Qt.UserRole
            pg.list.setCurrentRow(i)
            return True
    return False


def go(w, q):
    """Open the first meeting that holds q on Meetings, the words selected in its notes. Returns its id, or None."""
    if getattr(w, "ws", None) is None:
        return None
    import effortrec as R
    got = find(R.Record(w.ws.root), q)
    if not got:
        return None
    m = got[0]
    w.go("meetings")
    pg = w.meetings_page
    pg.refresh()
    if not _pick(pg, m["id"]):
        pg.open_only.setChecked(False)                   # the filter hid it: show every meeting, then pick it in the list
        pg.refresh()
        if not _pick(pg, m["id"]):
            pg.show(m["id"])
    pg.notes.moveCursor(pg.notes.textCursor().MoveOperation.Start)
    pg.notes.find(" ".join(q.split()))
    diag.activity("qt_find_meeting")
    w.status(f"Found in the meeting {m['title']} ({m['date']})" + (f", and {len(got) - 1} more" if len(got) > 1 else "") + ".")
    return m["id"]
