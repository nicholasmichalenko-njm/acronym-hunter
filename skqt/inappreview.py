"""Graphics Review inside Stationkeeper (4.285.0, GI-A; claude/stationkeeper-roles-direction.md): the review window of
Graphics Review (skqt/grwin.py) as a page, tied to the open effort. Its review is kept beside the effort, in the
effort's working folder (graphics_review\\, call f), so it moves with the effort; the files are the same review file,
pictures and Review Packs as the Author edition's, so packs go out to authors and come back into this effort. The person
at this PC reviews under their Stationkeeper name; Graphic designer, Production, Proposal Manager and Admin are the
Designer side (resolve a thread, upload a new version), Author and Reviewer mark up (skqt/gredition.py)."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

import diag
import grstore
import roleaccess as RA

FOLDER = "graphics_review"
DESIGNER_SIDE = ("Graphic designer", "Production", RA.PM, RA.ADMIN)


def folder(ws):
    return os.path.join(ws.root, FOLDER)


def designer(profile):
    return profile in DESIGNER_SIDE


class GraphicsReviewPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.win, self.key = None, None
        self.v = QVBoxLayout(self); self.v.setContentsMargins(0, 0, 0, 0)
        from . import design as D
        D._RESTYLE.add(self)                              # review: light or dark, like every other page

    def retheme(self):
        """Light or dark changed: build the review again in the new look, on the same picture."""
        if self.win is None:
            return
        pid = self.win.pid
        self.key = None
        w = self.refresh()
        if w is not None and pid and any(p["id"] == pid for p in w.st["pics"]):
            w.pick_picture(pid)

    def store_for(self, ws, name):
        """The effort's own review store, holding one effort under the effort's name. The folder is the effort's own, so
        a review already there is this effort's, under its old name if the effort was renamed: it takes the new name."""
        st = grstore.Store(folder(ws))
        effs = st.efforts()
        same = [e["id"] for e in effs if e["name"].casefold() == name.casefold()]
        if same:
            if not any(e["name"] == name for e in effs):
                st.rename_effort(same[0], name)
        elif effs:
            st.rename_effort(st.current(), name)
        else:
            st.new_effort(name)
        st.set_current(next(e["id"] for e in st.efforts() if e["name"] == name))
        return st

    def may_leave(self):
        """4.356.0 (E33): asks about words typed in a comment and not posted before the effort or the app closes. False: stay."""
        if self.win is None or not self.win.bus.typed:
            return True
        ok = self.win.settle("Graphics Review")
        self.win.refresh()
        return ok

    def me(self):
        from .modes import settings
        return ((settings() or {}).get("my_name") or "").strip() or grstore.signin_name()

    def refresh(self):
        """Build (or keep) the review for the open effort, the person and their side."""
        h = self.host
        if h.ws is None:
            return None
        prof = h.profile()[0]
        from . import design as D
        key = (h.ws.root, h.effort_name, self.me(), designer(prof), D.is_dark())
        if key == self.key and self.win is not None:
            return self.win
        typed = self.win.bus.typed if self.win is not None and self.key and self.key[0] == h.ws.root else {}   # 4.356.0 (E33)
        if self.win is not None:
            self.win.setParent(None); self.win.deleteLater(); self.win = None
        try:
            store = self.store_for(h.ws, h.effort_name)
        except (OSError, ValueError) as e:
            diag.swallowed()
            h.status(f"Graphics Review could not open this effort's review: {e}")
            return None
        store.here = h.config_dir                         # 4.360.0: the send folder is this PC's, not the effort's
        from . import grstyle
        from .grwin import ReviewWindow
        grstyle.use(D.tokens())
        w = ReviewWindow(store, h.version, edition="app", me=key[2], designer=key[3])
        w.setWindowFlags(Qt.Widget)
        __import__("skqt.inappcheck", fromlist=["x"]).install(w, h)   # 4.287.0 (GI-C): Check acronyms, read only
        __import__("skqt.picsfromdocs", fromlist=["x"]).install(w, h)   # 4.338.0 (AD-3): pictures from Documents
        w.bus.typed = typed
        self.v.addWidget(w)
        w.show()
        self.win, self.key = w, key
        diag.activity("qt_graphicsreview_opened")
        return w
