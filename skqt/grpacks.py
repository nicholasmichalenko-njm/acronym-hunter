"""Graphics Review's Review Packs, old files and dropped files, part of its window (skqt/grwin.py; its own module since
4.323.0), and the line that says what came in: from a pack, or from another person in the same effort's folder."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QLabel, QToolButton

import grhere as H
import grmodel as M
import grstore

from . import grdialogs as D

PACKS = "Review Packs (*.skrpack)"
OLD = "Stationkeeper Review files (*.skreview)"
ERRORS = (M.Locked, M.NotYours, M.NotAllowed, ValueError, KeyError, grstore.NotAPicture, grstore.NotAPack, OSError)
LINES = 3


class News(QFrame):
    """What came in, by picture, above the picture until it is closed. Never a window in the way."""

    def __init__(self):
        super().__init__()
        self.setObjectName("news")
        row = QHBoxLayout(self); row.setContentsMargins(10, 4, 6, 4)
        self.said = QLabel(); self.said.setWordWrap(True); self.said.setTextFormat(Qt.PlainText)
        self.close_btn = QToolButton(); self.close_btn.setText("✕"); self.close_btn.setAutoRaise(True)
        self.close_btn.setToolTip("Close"); self.close_btn.clicked.connect(self.hide)
        row.addWidget(self.said, 1); row.addWidget(self.close_btn, 0, Qt.AlignTop)
        self.hide()

    def tell(self, lines):
        if not lines:
            self.hide()
            return
        more = len(lines) - LINES
        self.said.setText("What came in\n" + "\n".join(lines[:LINES] + (["and %d more picture%s" % (more, "" if more == 1 else "s")]
                                                                       if more > 0 else [])))
        self.setToolTip("\n".join(lines) if more > 0 else "")
        self.show()


class Packs:
    # ---------------------------------------------------------------- Review Packs and old files
    def export_packs(self, folder=None, eids=None):
        if eids is None:
            counts = {e["id"]: len(self.store.load(e["id"])["pics"]) for e in self.store.efforts()}
            d = D.PickEfforts(self, self.store.efforts(), counts, self.eid)
            if not d.exec():
                return []
            eids = d.picked()
        if not eids or not self.settle("Export", eids=eids):
            return []
        folder = folder or QFileDialog.getExistingDirectory(self, "Where to save the Review Packs",
                                                            os.path.expanduser("~"))
        if not folder:
            return []
        self.save()
        try:
            paths = self.store.export_packs(eids, self.me, folder)
        except OSError as e:
            D.tell(self, "Export", "The Review Packs could not be written: " + str(e))
            return []
        self.statusBar().showMessage("Wrote %d Review Pack%s in %s." % (len(paths), "" if len(paths) == 1 else "s",
                                                                       folder), 8000)
        return paths

    def open_pack(self, path=None, came=()):
        """came: [(effort id, line)] the packs opened just before it brought in, told together (several dropped
        at once); another effort's lines say its name."""
        path = path or QFileDialog.getOpenFileName(self, "Open a Review Pack", self.here.folder(self.eid) or
                                                   os.path.expanduser("~"), PACKS)[0]
        if not path:
            return None
        self.save()
        try:
            eid, counts = self.store.import_pack(path)
        except ERRORS as e:
            D.tell(self, "Open a Review Pack", "That file could not be opened as a Review Pack: " + str(e))
            return None
        held, self._hold = self._hold, True
        try:
            self.open_effort(eid)
            self.here.add_looks(eid, self.me, H.needs(counts["before"], self.st, self.me))
        finally:
            self._hold = held
        if not held:
            self.look_first()                    # 4.360.0 (GR-Q2): the first picture that needs a look
        self.came = list(came) + [(eid, line) for line in counts["news"]]
        self.news.tell([line if e == eid else "%s, %s" % (self.store.effort(e)["name"], line) for e, line in self.came])
        self.statusBar().showMessage("Review Pack opened." if counts["news"] else "Review Pack opened: nothing new.", 8000)
        return eid

    def open_old(self, path=None):
        path = path or QFileDialog.getOpenFileName(self, "Open an old review file", os.path.expanduser("~"), OLD)[0]
        if not path:
            return None
        try:
            eid = self.store.import_skreview(path)
        except Exception as e:                       # noqa: BLE001 - any unreadable old file is told, not raised
            D.tell(self, "Open an old review file", "That file could not be read: " + str(e))
            return None
        self.open_effort(eid)
        return eid

    # ---------------------------------------------------------------- dropping files
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        packs = [p for p in paths if p.lower().endswith(".skrpack")]
        old = [p for p in paths if p.lower().endswith(".skreview")]
        pics = [p for p in paths if p not in packs and p not in old]
        self.came = []
        self._hold = bool(packs)
        try:
            for p in packs:
                self.open_pack(p, self.came)
        finally:
            self._hold = False
        if packs:
            self.look_first()
        for p in old:
            self.open_old(p)
        if not pics:
            return
        at = e.position().toPoint()
        for pid, card in self.files.card_of.items():
            if card.isVisible() and card.rect().contains(card.mapFrom(self, at)) and len(pics) == 1:
                self.upload_version(pid, pics[0])
                return
        self.upload(pics)
