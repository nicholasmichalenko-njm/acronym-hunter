"""Nothing is lost without a question (4.353.3, faults E8 to E10 of the pressure test: a full disk, a folder that cannot be
written in, a folder moved while its effort is open).

SaveStrip            the line under the header while something is not saved: what, why, and Try Again. It goes by itself
                     when the save goes through; the window tries again every few seconds (safety.tick)
waiting(win)         save everything now; what would still be lost, as [(what, why it was refused)]
may_leave(win, ...)  before the window closes or another effort opens: True when all is saved or the person says to leave
                     without it. Asked again after each Try Again. can_stay=False: the effort is closing for something
                     already begun, so there is no Keep Working
last_change(win, e)  the crash screen's words when the effort's folder refused a write
Work that a recovery copy holds is not asked about: it comes back when the effort opens. Offline; rules only (No AI)."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QWidget

import diag
import savetrouble as ST
import workspace as W
from . import design as D

TERMS, MATRIX = "Your acronym decisions", "Your changes to the compliance matrix"


def _session(win):
    return getattr(getattr(win, "acronym_page", None), "session", None)


def _at_risk(s):
    """Closing now would lose a decision: the results are not on disk, or the list is neither in its workbook nor in its
    recovery copy (a copy is taken back when the effort opens again)."""
    return bool(getattr(s, "unsaved", False) or (getattr(s, "list_unsaved", False) and not s.list_kept))


def _errors(win):
    """The saves that were refused and still wait: [(what, error)]."""
    out, s, r = [], _session(win), getattr(win, "review", None)
    if s is not None and getattr(s, "save_error", None) is not None:
        out.append((TERMS, s.save_error))
    if r is not None and r.M.pending and getattr(win, "matrix_error", None) is not None:
        out.append((MATRIX, win.matrix_error))
    return out


def _save(win):
    from . import acrfast as AF
    page = getattr(win, "acronym_page", None)
    if page is not None and page.session is not None:
        AF.flush(page)
    win.save_now()


def waiting(win):
    if win.ws is None:
        return []
    _save(win)
    if win.ws is None:                                    # the save itself opened a newer copy instead (safety.before_save)
        return []
    out = [(what, e) for what, e in _errors(win) if what != TERMS or _at_risk(_session(win))]
    r = win.review
    if r is not None and r.M.pending and not win.safety.snapshot():      # a recovery copy keeps it: nothing to ask
        if not any(what == MATRIX for what, _e in out):
            out.append((MATRIX, getattr(win, "matrix_error", None)))
    else:
        out = [x for x in out if x[0] != MATRIX]
    return out


def _why(win, rows):
    root = win.ws.root
    home = os.path.dirname(root)
    said = list(dict.fromkeys(ST.reason(ST.kind(e, root), home) for _w, e in rows))
    return " ".join(said)


def _drop(win):
    """Leave without saving: nothing waits, so nothing is written afterwards at a place the folder has left."""
    s, page = _session(win), getattr(win, "acronym_page", None)
    if s is not None:
        s.unsaved = s.list_unsaved = False
        s.save_error = None
        page._waiting = page.session = None               # read again from what is on disk, if the effort opens again
    if win.review is not None:
        win.review.M.pending = False
    win.matrix_error = None
    diag.activity("qt_left_without_saving")


def may_leave(win, closing=True, can_stay=True):
    page = getattr(win, "graphicsreview_page", None)
    if can_stay and page is not None and not page.may_leave():   # 4.356.0 (E33): a comment typed and not posted
        return False
    while True:
        rows = waiting(win)
        if not rows:
            return True
        ans = getattr(win, "save_answer", None)              # tests: "again", "stay" or "leave", or a function of the text
        text = f"{' and '.join(w if i == 0 else w[0].lower() + w[1:] for i, (w, _e) in enumerate(rows))} could not be saved.\n\n{_why(win, rows)} Then press Try Again."
        if callable(ans):
            ans = ans(text)
        if ans is None and os.environ.get("AH_TEST"):
            ans = "leave"
        if ans is None:
            box = QMessageBox(win); box.setIcon(QMessageBox.Warning)
            box.setWindowTitle("Your latest work is not saved")
            box.setText(text)
            again = box.addButton("Try Again", QMessageBox.AcceptRole)
            stay = box.addButton("Keep Working", QMessageBox.RejectRole) if can_stay else None
            leave = box.addButton("Close Without Saving" if closing else "Leave Without Saving", QMessageBox.DestructiveRole)
            box.setDefaultButton(again); box.setEscapeButton(stay or again)
            box.exec()
            got = box.clickedButton()
            ans = "leave" if got is leave else "stay" if stay is not None and got is stay else "again"
        if ans == "leave":
            _drop(win)
            return True
        if ans == "stay" and can_stay:
            show(win)
            return False


def try_again(win):
    """The line's button: everything saved now."""
    if win.ws is not None:
        _save(win)
    return tick(win)


def show(win):
    strip = getattr(win, "save_strip", None)
    return strip.refresh() if strip is not None else False


def tick(win):
    """Every few seconds: what was refused is saved again, and the line under the header follows. False while the
    effort's folder is away (nothing else is written or looked for then)."""
    if win.ws is None:
        show(win)
        return True
    away = W.gone(win.ws.root)
    strip = win.save_strip
    if not away and (_errors(win) or strip.away) and ST.probe(win.ws.root) is None:      # a folder that still refuses is not
        was = strip.away                                  # given the whole matrix to write every few seconds
        from . import acrfast as AF, matrixsave as MS
        if _session(win) is not None:
            AF.flush(win.acronym_page)
        MS.soon(win)                                      # on its own thread, as after any change
        if was:                                           # back again: the page is read again, not left as it looked without it
            strip.away = False
            _again(win)
    show(win)
    return not away


def by_timer(win, *jobs):
    """What the window does by itself every few seconds or every minute, with an effort open. When the effort's folder
    refuses it, that is no crash to report and nothing the person did: the next time tries again."""
    for job in jobs:
        if win.ws is None:
            return
        root = win.ws.root
        try:
            job()
        except OSError as e:
            diag.swallowed()
            if not ST.folder_trouble(e, root) and not isinstance(e, (PermissionError, W.FolderGone)):
                raise


def away_words(page):
    """What Decide says in place of a page while the effort's folder is away; "" when it is there."""
    ws = getattr(getattr(page, "host", None), "ws", None)
    if ws is None or not W.gone(ws.root):
        return ""
    return ("The effort's folder is away, so its pages cannot be shown. This page opens again when "
            "the folder is back.")


def _again(win):
    page = win.stack.currentWidget()
    try:
        op = getattr(getattr(win, "acronym_page", None), "onpage", None)
        if op is not None and op.state == "missing" and op.key and op.session is not None:   # 4.356.0 (D66): Decide's page
            __import__("skqt.acrmove", fromlist=["x"]).go_then(op, op.key, stay=True)
        if page is not getattr(win, "acronym_page", None) and hasattr(page, "refresh"):
            page.refresh()
    except Exception:  # noqa: BLE001  a page that cannot draw again now does when it is opened
        diag.swallowed()


def last_change(win, error):
    """What the crash screen says when the effort's folder refused what was just done; "" for any other error."""
    if win.ws is None or not isinstance(error, OSError):
        return ""
    k = ST.folder_trouble(error, win.ws.root)
    if not k:
        return ""
    show(win)
    return f"What you just did was not saved.\n\n{ST.reason(k, os.path.dirname(win.ws.root))} Then do it again."


class SaveStrip(QWidget):
    def __init__(self, host):
        super().__init__()
        self.host, self.away = host, False
        self.setObjectName("saveStrip"); self.setAttribute(Qt.WA_StyledBackground)      # else its color is not drawn
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["xl"], 6, D.SPACE["xl"], 6); h.setSpacing(D.SPACE["s"])
        self.text = QLabel(""); self.text.setWordWrap(True); h.addWidget(self.text, 1)
        self.again = D.button("Try Again", None, lambda: try_again(host), "Save now what could not be saved before")
        h.addWidget(self.again)
        D.themed(self, lambda t: f"QWidget#saveStrip{{background:{t['crit_soft']};}} QWidget#saveStrip QLabel{{color:{t['text']};}}")
        self.setVisible(False)

    def refresh(self):
        """Show what is not saved and why; hidden when all is. Returns whether it shows."""
        h, rows = self.host, []
        if h.ws is not None:
            rows = _errors(h)
            self.away = W.gone(h.ws.root)
        else:
            self.away = False
        on = bool(rows) or self.away
        if on:
            why = _why(h, rows) if rows else ST.reason("gone", os.path.dirname(h.ws.root))
            what = " and ".join(w if i == 0 else w[0].lower() + w[1:] for i, (w, _e) in enumerate(rows))
            self.text.setText(f"{what} {'are' if rows else ''} not saved yet. {why} Keep Stationkeeper open: they are kept here "
                              "and saved as soon as they can be." if rows else f"{why} Nothing can be saved until it is back.")
        elif self.isVisibleTo(self.parentWidget()) and h.ws is not None:
            h.status("Saved.")
        if not any(what == TERMS for what, _e in rows):
            from . import acrfast as AF
            AF.unsay(getattr(h, "acronym_page", None))
        self.setVisible(on)
        return on
