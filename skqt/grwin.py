"""Graphics Review's one window (GR1, open item 162; claude/stationkeeper-graphics-direction-2026-11-25.md, "Graphics
Review: the design as tried"). Header: the effort dropdown over the title, Reviewing as in the middle, Saved at the
right. Three columns at every width: Files (navy library, Decision List), the picture (decisions above it, tools
floating at its top, zoom at its bottom), Comments. Menus: File, Edit, View, Help. The window owns the review state:
every change goes through commit(), which keeps an undo step and saves at once."""
import os

from PySide6.QtCore import QPoint, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QColor, QIcon, QImage, QKeySequence, QPainter, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QFileDialog, QHBoxLayout, QLabel, QMainWindow, QMenu, QPushButton,
                               QSplitter, QToolButton, QVBoxLayout, QWidget)

import grhere as H
import grjoin as J
import grmodel as M
import grnum
import grstore

from . import grdialogs as D
from . import grstyle as S
from .flow import FlowLayout
from .grcanvas import TOOL_NAMES, TOOLS, ReviewCanvas, tool_icon
from .grcompare import Compare
from .grfiles import FilesPanel, FilesStrip
from .grpacks import ERRORS, News, Packs
from .grsendback import SendBack
from .grtyped import Typed
from .grthreads import CommentsPanel, FloatingThread, ThreadBus

PICTURES = "Pictures (*.png *.jpg *.jpeg *.gif *.webp *.bmp *.tif *.tiff *.svg);;All files (*)"
QUESTIONS = "Does it meet the requirement?   Is the message clear on its own?   Does it match the other graphics?"
UNDO_STEPS = 60
TOOL_TIPS = {"select": "Select: pick a mark; drag an empty place to move around",
             "box": "Box: drag to draw", "circle": "Circle: drag to draw", "arrow": "Arrow: drag from tail to point",
             "highlight": "Highlight: drag across", "text": "Text: drag where the words go, then type",
             "pin": "Pin: click a spot", "strike": "Strike out: drag along the words to cut",
             "replace": "Replace text: drag over the words, then type the new words",
             "scribble": "Scribble: hold the mouse down and draw freely"}


def dot_icon(color):
    pm = QPixmap(24, 24); pm.fill(Qt.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen); p.setBrush(QColor(color))
    p.drawEllipse(3, 3, 18, 18); p.end()
    return QIcon(pm)


class Stage(QWidget):
    """The picture with its floating tool bar (top), zoom bar (bottom centre) and the thread card over it."""

    def __init__(self, canvas):
        super().__init__()
        self.canvas = canvas
        lay = QVBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.addWidget(canvas)
        self.toolbar = QWidget(self); self.toolbar.setObjectName("toolbar")
        self.toolbar.setAttribute(Qt.WA_StyledBackground, True)
        self.zoombar = QWidget(self); self.zoombar.setObjectName("zoombar")
        self.zoombar.setAttribute(Qt.WA_StyledBackground, True)
        self.overlays = [self.toolbar, self.zoombar]

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.place()

    def minimumSizeHint(self):
        """4.368.0 (D83): never narrower than its tools, asked each time: the window's look makes them wider once it is on."""
        return super().minimumSizeHint().expandedTo(QSize(max(w.sizeHint().width() for w in self.overlays) + 12, 0))

    def showEvent(self, e):
        super().showEvent(e)
        self.updateGeometry()

    def place(self):
        for w in self.overlays:
            w.adjustSize()
        tb, zb = self.toolbar, self.zoombar
        tb.move((self.width() - tb.width()) // 2, 10)
        zb.move((self.width() - zb.width()) // 2, self.height() - zb.height() - 12)
        tb.raise_(); zb.raise_()


class ReviewWindow(Packs, SendBack, Typed, QMainWindow):
    def __init__(self, store=None, version_text="", edition="full", me="", designer=False):
        super().__init__()
        self.store = store or grstore.Store()
        self.version_text = version_text
        self.edition, self.designer = edition, designer      # 4.285.0/4.286.0: skqt/gredition.py
        self.me = me or self.store.me()
        self.here = H.Here(os.path.join(self.store.here or self.store.home, H.FILE))   # 4.360.0: kept on this PC
        self.bus = ThreadBus()
        self.undo_stack = []
        self.cache = {}
        self.shown = {}
        self.pid = self.sel = None
        self.eid, self.st = None, None
        self._busy = False
        self.setAcceptDrops(True)
        self.setStyleSheet(S.SHEET)
        root = QWidget(); root.setObjectName("center")
        outer = QVBoxLayout(root); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)
        outer.addWidget(self._header())
        self.split = QSplitter(Qt.Horizontal); self.split.setChildrenCollapsible(False); self.split.setHandleWidth(5)
        self.files = FilesPanel(); self.files_strip = FilesStrip()
        self.left = self._holder(self.files, self.files_strip)
        self.comments = CommentsPanel(self.bus)
        self.comments_strip = QToolButton(); self.comments_strip.setObjectName("collapse")
        self.comments_strip.setText("◀"); self.comments_strip.setToolTip("Show Comments")
        self.comments_strip.setFixedWidth(30)
        self.right = self._holder(self.comments, self.comments_strip)
        self.split.addWidget(self.left); self.split.addWidget(self._middle()); self.split.addWidget(self.right)
        self.split.setStretchFactor(0, 0); self.split.setStretchFactor(1, 1); self.split.setStretchFactor(2, 0)
        self.split.setSizes([300, 790, 350])
        outer.addWidget(self.split, 1)
        self.setCentralWidget(root)
        self._menus()
        self._wire()
        self.resize(1440, 900)
        __import__("skqt.gredition", fromlist=["x"]).apply(self)
        self.open_effort(self.store.current())

    # ---------------------------------------------------------------- building the screen
    def _holder(self, panel, strip):
        h = QWidget(); lay = QHBoxLayout(h); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        lay.addWidget(panel); lay.addWidget(strip); strip.hide()
        h.panel, h.strip, h.folded = panel, strip, False
        return h

    def _header(self):
        bar = QWidget(); bar.setObjectName("header"); bar.setAttribute(Qt.WA_StyledBackground, True)
        row = QHBoxLayout(bar); row.setContentsMargins(14, 6, 14, 6)
        left = QVBoxLayout(); left.setSpacing(0)
        self.effort_btn = QToolButton(); self.effort_btn.setObjectName("effort")
        self.effort_btn.setPopupMode(QToolButton.InstantPopup); self.effort_btn.setToolTip("Switch effort")
        self.effort_menu = QMenu(self.effort_btn); self.effort_btn.setMenu(self.effort_menu)
        self.effort_menu.aboutToShow.connect(lambda: self._fill_efforts(self.effort_menu))
        title = QLabel("Graphics Review"); title.setObjectName("title")
        left.addWidget(self.effort_btn, 0, Qt.AlignLeft); left.addWidget(title)
        row.addLayout(left, 1)
        mid = QHBoxLayout(); mid.setSpacing(8)
        lab = QLabel("Reviewing as"); lab.setStyleSheet("color: %s; border: none;" % S.MUTED)
        self.person_btn = QPushButton(); self.person_btn.setStyleSheet(
            "QPushButton { text-align: left; border: 1px solid %s; border-radius: 6px; padding: 2px 10px; }" % S.TOKENS["border_strong"])
        self.person_menu = QMenu(self.person_btn); self.person_btn.setMenu(self.person_menu)
        self.person_menu.aboutToShow.connect(self._fill_people)
        mid.addWidget(lab); mid.addWidget(self.person_btn)
        row.addLayout(mid)
        self.saved = QLabel(""); self.saved.setObjectName("saved"); self.saved.setStyleSheet("border: none;")
        row.addWidget(self.saved, 1, Qt.AlignRight | Qt.AlignVCenter)
        row.addWidget(self.send_button(), 0, Qt.AlignVCenter)     # aligned: else its fixed height holds the whole row to its own
        return bar

    def _middle(self):
        box = QWidget(); box.setObjectName("center")
        lay = QVBoxLayout(box); lay.setContentsMargins(8, 8, 8, 8); lay.setSpacing(6)
        drow = FlowLayout(None, 6, center=True)             # 4.364.0 (I8): the decisions wrap in a small window
        self.decide_btns = {}
        self.decide_group = QButtonGroup(self); self.decide_group.setExclusive(False)
        for word in M.DECISIONS:
            b = QPushButton(word); b.setCheckable(True); b.setStyleSheet(S.decision_button_sheet(word))
            b.clicked.connect(lambda _=False, w=word: self.decide(w))
            self.decide_btns[word] = b
            drow.addWidget(b)
        lay.addLayout(drow)
        self.questions = QLabel(QUESTIONS); self.questions.setAlignment(Qt.AlignCenter); self.questions.setWordWrap(True)
        self.questions.setStyleSheet("color: %s;" % S.MUTED)     # 4.323.0: words to read before deciding, nothing to tick
        lay.addWidget(self.questions)
        self.news = News()
        lay.addWidget(self.news)
        self.lock_line = QLabel(""); self.lock_line.setObjectName("lockLine"); self.lock_line.setWordWrap(True)
        self.lock_line.hide()
        lay.addWidget(self.lock_line)
        self.canvas = ReviewCanvas()
        self.compare = Compare(self)
        lay.addWidget(self.compare.bar)
        self.stage = Stage(self.canvas)
        tl = QHBoxLayout(self.stage.toolbar); tl.setContentsMargins(6, 4, 6, 4); tl.setSpacing(2)
        self.tool_btns = {}
        self.tool_group = QButtonGroup(self); self.tool_group.setExclusive(True)
        for t in TOOLS:
            b = QToolButton(); b.setIcon(tool_icon(t)); b.setCheckable(True); b.setToolTip(TOOL_TIPS[t])
            b.setAccessibleName(TOOL_NAMES[t])
            b.clicked.connect(lambda _=False, t=t: self.set_tool(t))
            self.tool_group.addButton(b)
            self.tool_btns[t] = b
            tl.addWidget(b)
        self.tool_btns["select"].setChecked(True)
        zl = QHBoxLayout(self.stage.zoombar); zl.setContentsMargins(6, 3, 6, 3); zl.setSpacing(2)
        fit = QToolButton(); fit.setText("Fit"); fit.clicked.connect(self.canvas.fit_always)
        out = QToolButton(); out.setText("−"); out.setToolTip("Zoom out"); out.clicked.connect(lambda: self.canvas.zoom_by(1 / 1.25))
        self.zoom_text = QLabel("100%"); self.zoom_text.setObjectName("zoomText")
        zin = QToolButton(); zin.setText("+"); zin.setToolTip("Zoom in"); zin.clicked.connect(lambda: self.canvas.zoom_by(1.25))
        for w in (fit, out, self.zoom_text, zin):
            zl.addWidget(w)
        self.stage.toolbar.setWindowOpacity(0.9)
        self.floating = FloatingThread(self.bus, self.stage)
        lay.addWidget(self.stage, 1)
        return box

    def _menus(self):
        mb = self.menuBar()
        f = mb.addMenu("File")
        self.a_save = f.addAction("Save", self.save_now, QKeySequence.Save)
        f.addAction("New effort...", self.new_effort)
        self.switch_menu = f.addMenu("Switch effort")
        self.switch_menu.aboutToShow.connect(lambda: self._fill_efforts(self.switch_menu, extras=False))
        f.addSeparator()
        f.addAction("Upload pictures...", self.upload, QKeySequence.Open)
        self.a_upver = f.addAction("Upload new version...", lambda: self.upload_version(self.pid))
        f.addAction("Edit roles...", self.people_roles)
        f.addSeparator()
        ex = f.addMenu("Export")
        ex.addAction("Review Pack...", self.export_packs)
        f.addAction("Open a Review Pack...", self.open_pack)
        f.addAction("Open an old review file...", self.open_old)
        f.addSeparator()
        f.addAction("Close", self.close)
        e = mb.addMenu("Edit")
        self.a_undo = e.addAction("Undo", self.undo, QKeySequence.Undo)
        self.a_delmark = e.addAction("Delete selected mark", lambda: self.delete_mark(self.sel))
        self.a_delpic = e.addAction("Delete picture...", lambda: self.delete_picture(self.pid))
        e.addSeparator()
        e.addAction("People and roles...", self.people_roles)
        e.addAction("Rename effort...", self.rename_effort)
        e.aboutToShow.connect(self._grey_edit)
        f.aboutToShow.connect(lambda: self.a_upver.setEnabled(bool(self.pid) and M.is_designer(self.st, self.me)))
        v = mb.addMenu("View")
        self.a_files = v.addAction("Files"); self.a_files.setCheckable(True); self.a_files.setChecked(True)
        self.a_files.triggered.connect(lambda on: self.fold(self.left, not on))
        self.a_comments = v.addAction("Comments"); self.a_comments.setCheckable(True); self.a_comments.setChecked(True)
        self.a_comments.triggered.connect(lambda on: self.fold(self.right, not on))
        v.addSeparator()
        v.addAction("Fit", self.canvas.fit_always, QKeySequence("Ctrl+0"))
        v.addAction("Zoom in", lambda: self.canvas.zoom_by(1.25), QKeySequence.ZoomIn)
        v.addAction("Zoom out", lambda: self.canvas.zoom_by(1 / 1.25), QKeySequence.ZoomOut)
        from . import grsize                          # 4.205.0 (WS2): View > Size, at the next start
        grsize.add(self, v)
        v.addSeparator()
        self.filter_group = QActionGroup(self)
        for k, word in M.FILTERS:
            a = v.addAction("Comments: " + word); a.setCheckable(True); a.setChecked(k == "all")
            a.triggered.connect(lambda _=False, k=k: self.comments.set_filter(k))
            a.setData(k)
            self.filter_group.addAction(a)
        h = mb.addMenu("Help")
        h.addAction("How Graphics Review works", lambda: D.show_help(self, D.HELP, "How Graphics Review works"))
        h.addAction("Keyboard shortcuts", lambda: D.show_help(self, D.KEYS, "Keyboard shortcuts"))
        if self.version_text:
            a = h.addAction("Graphics Review " + self.version_text); a.setEnabled(False)

    def closeEvent(self, e):                          # 4.205.0 (WS1): the window as it was closed, for the next start
        if not self.settle("Close"):                  # 4.356.0 (E33): words typed and not posted
            self.refresh()
            e.ignore()
            return
        __import__("skqt.grsize", fromlist=["x"]).keep_window(self)
        super().closeEvent(e)

    def _grey_edit(self):
        self.a_undo.setEnabled(bool(self.undo_stack))
        it = self.canvas.items.get(self.sel)
        self.a_delmark.setEnabled(bool(it and it.mark.get("mine") and it.mark.get("editable")))
        self.a_delpic.setEnabled(bool(self.pid and M.may_delete_picture(self.st, self.pid, self.me)))

    def _wire(self):
        fp = self.files
        fp.picked.connect(self.pick_picture)
        fp.version_picked.connect(self.pick_version)
        fp.upload.connect(self.upload)
        fp.upload_version.connect(self.upload_version)
        fp.open_comments.connect(self.open_comments)
        fp.replace.connect(self.replace_file)
        fp.revert.connect(lambda pid, n: self.revert(pid, n or None))
        fp.undo_decision.connect(self.undo_decision)
        fp.delete_picture.connect(self.delete_picture)
        fp.delete_version.connect(self.delete_version)
        fp.restore_version.connect(lambda pid, n: self.commit(M.restore_version, self.st, pid, n, self.me))
        fp.collapse.connect(lambda: self.fold(self.left, True))
        self.files_strip.expand.connect(lambda: self.fold(self.left, False))
        self.files_strip.upload.connect(self.upload)
        self.comments.collapse.connect(lambda: self.fold(self.right, True))
        self.comments_strip.clicked.connect(lambda: self.fold(self.right, False))
        self.comments.view_changed.connect(self._comments_view)
        self.split.splitterMoved.connect(self._split_moved)
        c = self.canvas
        c.picked.connect(self.pick_mark)
        c.drawn.connect(self.drawn)
        c.reshaped.connect(lambda mid, g: self.commit(M.set_geom, self.st, self.pid, self.n, mid, g, self.me))
        c.delete_asked.connect(self.delete_mark)
        c.text_asked.connect(self.style_mark)
        c.zoomed.connect(lambda pc: (self.zoom_text.setText("%d%%" % pc), self.stage.place()))
        c.undo_pressed.connect(self.undo)
        b = self.bus
        b.picked.connect(self.pick_mark)
        b.post.connect(self.post_comment)
        b.fixed.connect(lambda mid, yes: self.commit(J.answer, self.st, self.pid, mid, self.me, yes))
        b.edit_comment.connect(self.edit_comment)
        b.delete_comment.connect(lambda mid, cid: self.commit(M.delete_comment, self.st, self.pid, self.n_of(mid),
                                                              mid, cid, self.me))
        b.ack.connect(lambda mid, cid: self.commit(M.toggle_ack, self.st, self.pid, self.n_of(mid), mid, cid, self.me))
        b.resolve.connect(lambda mid: self.commit(M.resolve, self.st, self.pid, self.n, mid, self.me))
        b.unresolve.connect(lambda mid: self.commit(M.unresolve, self.st, self.pid, self.n, mid, self.me))
        b.delete_mark.connect(self.delete_mark)
        b.words.connect(self.set_words)
        b.style_asked.connect(self.style_mark)

    # ---------------------------------------------------------------- state
    @property
    def n(self):
        return self.shown.get(self.pid) if self.pid else None

    def version(self):
        return M.version(self.st, self.pid, self.n) if self.pid else None

    def picture(self):
        """The picture, when its newest version is shown (then earlier versions' threads show too); else None."""
        p = M.picture(self.st, self.pid) if self.pid else None
        return p if p and self.version() is M.newest(p) else None

    def n_of(self, mid):
        """The version a mark shown here was drawn on."""
        home = J.home_of(M.picture(self.st, self.pid), mid)
        return home["n"] if home else self.n

    def thread(self, mid):
        """(the mark, the picture when it is from an earlier version) for a thread on this screen, or (None, None)."""
        v, p = self.version(), self.picture()
        m = next((x for x in (v["marks"] if v else []) if x["id"] == mid), None)
        old = next((x for x in J.carried(p) + J.closed_before(p) if x["id"] == mid), None) if p and not m else None
        return (m, None) if m else (old, p) if old else (None, None)

    def open_effort(self, eid):
        self.eid = eid
        self.store.set_current(eid)
        self.st = self.store.load(eid)
        new = not M.person(self.st, self.me)
        M.add_person(self.st, self.me)
        if __import__("skqt.gredition", fromlist=["x"]).fix_role(self) or new:   # 4.285.0: the edition's role
            try:
                self.store.save(eid, self.st)
            except OSError as e:
                self.statusBar().showMessage("Not saved: " + str(e), 10000)
        self.undo_stack, self.cache, self.shown, self.sel = [], {}, {}, None
        self.news.hide()
        pics = M.live_pictures(self.st)
        self.pid = pics[0]["id"] if pics else None
        self.refresh(keep_view=False)

    def commit(self, fn, *args, keep_view=True):
        """One change: an undo step, the change, an at-once save and a fresh screen. A refused change says why."""
        before = M.clone(self.st)
        try:
            out = fn(*args)
        except ERRORS as e:
            self.st = before
            self.statusBar().showMessage(str(e) or "That cannot be done here.", 8000)
            return None
        self.undo_stack.append(before)
        del self.undo_stack[:-UNDO_STEPS]
        self.save(step=True)
        self.refresh(keep_view=keep_view)
        return out

    def save(self, step=False):
        """step: one change was just made (commit), so the newest undo step is the state before it.
        Returns "", or why it could not be written."""
        ids = {p["id"]: v["id"] for p in self.st["pics"] for v in p["versions"] if v["n"] == self.shown.get(p["id"])}
        why = ""
        try:
            self.store.save(self.eid, self.st)
        except OSError as e:
            why = str(e) or "the file could not be written"
            self.saved.setText("Not saved: " + str(e)); self.saved.setProperty("bad", True)
        else:
            self.saved.setText("✓ Saved " + S.when(self.st["saved"])); self.saved.setProperty("bad", False)
        self.saved.style().unpolish(self.saved); self.saved.style().polish(self.saved)
        if self.store.folded:
            self._folded(ids, step)
        return why

    def _folded(self, ids, step):
        """Another PC's work came in with this save (gredition.shared): keep showing the same version whatever its number
        is now, keep that work when the last change is undone, and say what came in."""
        (said, disk), self.store.folded = self.store.folded, None
        for p in self.st["pics"]:
            n = J.number_of(p, ids.get(p["id"]))
            self.shown.pop(p["id"], None)
            if n:
                self.shown[p["id"]] = n
        self.undo_stack = self.undo_stack[-1:] if step else []
        for before in self.undo_stack:
            J.merge(before, disk, sender="", me=self.me)
        if said:
            self.news.tell(said)

    def save_now(self):
        self.save()
        self.statusBar().showMessage("Saved.", 3000)

    def undo(self):
        if not self.undo_stack:
            self.statusBar().showMessage("Nothing to undo.", 3000)
            return
        self.st = self.undo_stack.pop()
        if self.pid and not any(p["id"] == self.pid for p in self.st["pics"]):
            self.pid = None
        self.save()
        self.refresh()

    def data(self, file):
        if file not in self.cache:
            try:
                with open(self.store.picture_path(self.eid, file), "rb") as f:
                    self.cache[file] = f.read()
            except (OSError, ValueError):
                self.cache[file] = b""
        return self.cache[file]

    # ---------------------------------------------------------------- the screen from the state
    def refresh(self, keep_view=True):
        self._busy = True
        try:
            self._refresh(keep_view)
        finally:
            self._busy = False

    def _refresh(self, keep_view):
        st, me = self.st, self.me
        pics = M.live_pictures(st)
        if self.pid and not any(p["id"] == self.pid for p in pics):
            self.pid = None
        if not self.pid and pics:
            self.pid = pics[0]["id"]
        self.bus.at = (self.eid, self.pid)
        for p in pics:
            n = self.shown.get(p["id"])
            if n is None or not any(v["n"] == n and not v.get("deleted") for v in p["versions"]):
                self.shown[p["id"]] = M.newest(p)["n"]
        self.effort_btn.setText(st["effort"]["name"] + "  ▾")
        self.setWindowTitle("Graphics Review - " + st["effort"]["name"])
        self.person_btn.setText(M.role_of(st, me) + "\n" + me)
        self.person_btn.setIcon(dot_icon(M.color_of(st, me)))
        if "saved" in st and not self.saved.text():
            self.save()
        self.files.fill(st, me, self.pid, self.shown, self.looks())
        self.send_state()
        v = self.version()
        live = bool(v) and M.live(st, self.pid, self.n, me)
        mine = M.my_decision(v, me) if v else None
        for word, b in self.decide_btns.items():
            b.setEnabled(live)
            b.setChecked(word == mine)
        locked = bool(v) and M.locked(st, self.pid, self.n)
        if locked:
            pic = M.picture(st, self.pid); vn = grnum.word(pic, self.n)          # 4.358.0
            self.lock_line.setText(("%s is locked. To edit it again, revert to it: right-click the file in Files. "
                                    "That deletes every version after %s." % (vn, vn)) if M.is_designer(st, me) else
                                   "%s is an earlier version, so it is locked. Pick %s on the file's card to comment or decide."   # 4.356.0 (E34)
                                   % (vn, grnum.word(pic, M.newest(pic)["n"])))
        elif mine:
            self.lock_line.setText("You decided %s. You can still reply to comments. To mark it up again or change your "
                                   "decision, use Undo Decision in the file's menu." % mine)
        self.lock_line.setVisible(bool(locked or mine))
        for t, b in self.tool_btns.items():
            b.setEnabled(live or t == "select")
        if not live:
            self.set_tool("select")
        self.questions.setVisible(live)
        marks, p = [], self.picture()
        if v:
            tags = J.initials(st)
            for m in ([dict(J.scaled(p, m), old=True) for m in J.carried(p)] if p else []) + v["marks"]:
                old = m.get("old", False)
                marks.append(dict(m, color=M.color_of(st, m["by"]), mine=m["by"] == me and not old, faint=locked or old,
                                  resolved=M.is_resolved(m), label=J.label(st, m, tags)))
            self.canvas.show_version(self.data(v["file"]), marks, live, keep_view=keep_view)
        else:
            self.canvas.show_version(None, [], False)
        if self.sel not in self.canvas.items:
            self.sel = None
        self.canvas.select(self.sel)
        self.compare.refresh()
        self.comments.fill(st, v["marks"] if v else [], me, live, self.sel, p)
        if self.floating.isVisible():
            m, old = self.thread(self.sel)
            if m:
                self.floating.show_thread(st, m, me, live, self.floating.pos() - QPoint(24, -40), old)
            else:
                self.floating.hide()
        self.stage.place()

    def _comments_view(self):
        v = self.version()
        self.comments.fill(self.st, v["marks"] if v else [], self.me, bool(v) and M.live(self.st, self.pid, self.n,
                                                                                         self.me), self.sel, self.picture())
        for a in self.filter_group.actions():
            a.setChecked(a.data() == self.comments.filter)

    # ---------------------------------------------------------------- panels
    def fold(self, holder, folded):
        if holder.folded == folded:
            return
        holder.folded = folded
        holder.panel.setVisible(not folded)
        holder.strip.setVisible(folded)
        sizes = self.split.sizes()
        i = 0 if holder is self.left else 2
        if folded:
            holder.saved_width = sizes[i]
            sizes[1] += sizes[i] - 34; sizes[i] = 34
        else:
            w = max(getattr(holder, "saved_width", 0), 220)
            sizes[1] = max(360, sizes[1] - (w - sizes[i])); sizes[i] = w
        self.split.setSizes(sizes)
        (self.a_files if holder is self.left else self.a_comments).setChecked(not folded)
        if holder is self.right and not folded:
            self.floating.hide()

    def _split_moved(self, *_):
        sizes = self.split.sizes()
        for i, holder in ((0, self.left), (2, self.right)):
            if not holder.folded and sizes[i] < 110:      # dragged nearly shut: fold it away
                holder.saved_width = 260
                self.fold(holder, True)

    # ---------------------------------------------------------------- pictures and versions
    def pick_picture(self, pid):
        if pid != self.pid:
            self.pid, self.sel = pid, None
            self.floating.hide()
            self.refresh(keep_view=False)

    def pick_version(self, pid, n):
        self.pid, self.sel = pid, None
        self.shown[pid] = n
        self.refresh(keep_view=False)

    def _choose(self, many):
        start = getattr(self, "_last_dir", os.path.expanduser("~"))
        if many:
            paths, _ = QFileDialog.getOpenFileNames(self, "Upload pictures", start, PICTURES)
        else:
            p, _ = QFileDialog.getOpenFileName(self, "Upload a new version", start, PICTURES)
            paths = [p] if p else []
        if paths:
            self._last_dir = os.path.dirname(paths[0])
        return paths

    def _take(self, path):
        got = self.store.take_picture(self.eid, path)
        if not got["w"] or not got["h"]:            # a kind grstore cannot size (WebP, TIFF, SVG): Qt reads it
            img = QImage(self.store.picture_path(self.eid, got["file"]))
            if img.isNull():
                raise grstore.NotAPicture(os.path.basename(path) + " could not be read as a picture.")
            got["w"], got["h"] = img.width(), img.height()
        return got

    picker = None                              # 4.338.0 (AD-3): in Stationkeeper, Documents' list first (skqt/picsfromdocs)

    def upload(self, paths=None):
        if paths is None and self.picker is not None and self.picker():
            return
        paths = paths if paths is not None else self._choose(True)
        added = None
        for path in paths:
            try:
                got = self._take(path)
            except ERRORS as e:
                D.tell(self, "Upload", str(e))
                continue
            pid = self.commit(M.add_picture, self.st, got["name"], got["file"], got["w"], got["h"], self.me)
            added = pid or added
        if added:
            self.pick_version(added, 1)

    def upload_version(self, pid, path=None):
        if not pid:
            return
        path = path or next(iter(self._choose(False)), None)
        if not path:
            return
        try:
            got = self._take(path)
        except ERRORS as e:
            D.tell(self, "Upload new version", str(e))
            return
        if self.commit(M.add_version, self.st, pid, got["name"], got["file"], got["w"], got["h"], self.me) is None:
            return                                           # 4.378.0 (D42 m): refused, and said why; the version shown stays
        vs = M.live_versions(M.picture(self.st, pid))         # mine, even when someone else's came in after it
        self.pick_version(pid, next((v["n"] for v in reversed(vs) if (v["file"], v["by"]) == (got["file"], self.me)), vs[-1]["n"]))

    def replace_file(self, pid):
        cur = M.newest(M.picture(self.st, pid))
        vn = grnum.word(M.picture(self.st, pid), cur["n"])
        path = next(iter(self._choose(False)), None)
        if not path:
            return
        keep = True
        if cur["marks"]:
            word = D.ask(self, "Replace %s file" % vn, "%s has %d markup%s. Keep them on the new file, or "
                         "remove them?" % (vn, len(cur["marks"]), "" if len(cur["marks"]) == 1 else "s"),
                         ["Keep Markups", "Remove Markups", "Cancel"])
            if not word:
                return
            keep = word == "Keep Markups"
        try:
            got = self._take(path)
        except ERRORS as e:
            D.tell(self, "Replace", str(e))
            return
        self.commit(M.replace_file, self.st, pid, got["name"], got["file"], got["w"], got["h"], self.me, keep)

    def revert(self, pid, to_n=None):
        p = M.picture(self.st, pid)
        cur = M.newest(p)
        target = M.version(self.st, pid, to_n) if to_n else M.earlier(p, cur)
        if not target or target is cur:
            return
        to, last = grnum.word(p, target["n"]), grnum.word(p, cur["n"])
        text = ("Revert to %s? This deletes every version after %s (%s is the newest), and %s becomes the current "
                "version again." % (to, to, last, to))
        if cur["marks"]:
            word = D.ask(self, "Revert", text + "\n\n%s has markups. Keep them (moved onto %s) or delete them?"
                         % (last, to), ["Keep Markups", "Delete Markups", "Cancel"])
        else:
            word = D.ask(self, "Revert", text, ["Revert", "Cancel"], danger="Revert")
        if word:
            self.commit(M.revert, self.st, pid, target["n"], self.me, word == "Keep Markups")
            self.pick_version(pid, target["n"])

    def undo_decision(self, pid):
        self.commit(M.undo_decision, self.st, pid, self.shown.get(pid), self.me)

    def delete_picture(self, pid):
        if not pid:
            return
        p = M.picture(self.st, pid)
        marks = sum(len(v["marks"]) for v in p["versions"])
        comments = sum(len(m["comments"]) for v in p["versions"] for m in v["marks"])
        if D.ask(self, "Delete from Files", "Delete %s from Files? It has %d version%s, %d mark%s and %d comment%s. "
                 "Everyone who opens your next Review Pack loses it too." % (
                     p["name"], len(p["versions"]), "" if len(p["versions"]) == 1 else "s", marks,
                     "" if marks == 1 else "s", comments, "" if comments == 1 else "s"),
                 ["Delete", "Cancel"], danger="Delete"):
            self.commit(M.delete_picture, self.st, pid, self.me)

    def delete_version(self, pid, n):
        vn = grnum.word(M.picture(self.st, pid), n)
        if D.ask(self, "Delete a version", "Delete %s? Its number stays; the version list shows %s Deleted, and you "
                 "can restore it there." % (vn, vn), ["Delete", "Cancel"], danger="Delete"):
            self.commit(M.delete_version, self.st, pid, n, self.me)

    def open_comments(self, pid):
        """N Open Comments: the newest version, Comments shown and set to Open, the first open thread (22:04 MT)."""
        p = M.picture(self.st, pid)
        self.pid, self.shown[pid] = pid, M.newest(p)["n"]
        self.fold(self.right, False)
        self.comments.set_filter("open")
        first = next((m for marks in (J.carried(p), M.newest(p)["marks"]) for m in M.sort_marks(
            M.filter_marks(marks, "open"), self.comments.sort, self.comments.people)), None)
        self.sel = first["id"] if first else None
        self.refresh(keep_view=False)
        if self.sel:
            self.pick_mark(self.sel)

    # ---------------------------------------------------------------- marks, threads, decisions
    def set_tool(self, t):
        self.canvas.tool = t
        self.tool_btns[t].setChecked(True)

    def pick_mark(self, mid):
        self.sel = mid
        self.canvas.select(mid)
        self.comments.show_mark(mid)
        if mid and self.right.folded:
            m, old = self.thread(mid)
            it = self.canvas.items.get(mid)
            if m and it:
                at = self.canvas.mapFromScene(it.rect().topRight())
                self.floating.show_thread(self.st, m, self.me, M.live(self.st, self.pid, self.n, self.me),
                                          self.canvas.mapTo(self.stage, at), old)
        elif not mid:
            self.floating.hide()

    def drawn(self, kind, geom):
        style = {"size": 18} if kind == "text" else {}
        mid = self.commit(M.add_mark, self.st, self.pid, self.n, kind, geom, self.me, "", "", style)
        if mid:
            self.pick_mark(mid)
            card = self.comments.cards.get(mid)
            target = (card.words if card and card.words is not None else card.reply if card else None)
            if target and not self.right.folded:
                QTimer.singleShot(0, target.setFocus)

    def delete_mark(self, mid):
        if mid:
            self.commit(M.delete_mark, self.st, self.pid, self.n, mid, self.me)
            self.statusBar().showMessage("Mark deleted. Ctrl+Z brings it back.", 5000)

    def set_words(self, mid, text):
        if self._busy:                         # a box losing focus while the screen is rebuilt: after it
            QTimer.singleShot(0, lambda: self.set_words(mid, text))
            return
        try:
            m = M.mark(self.st, self.pid, self.n, mid)
        except KeyError:
            return
        if (m.get("text") or "") != text:
            self.commit(M.set_text, self.st, self.pid, self.n, mid, text, self.me)

    def style_mark(self, mid):
        m = M.mark(self.st, self.pid, self.n, mid)
        d = D.TextStyle(self, m.get("text") or "", m.get("style") or {}, M.color_of(self.st, m["by"]))
        if d.exec():
            def both():
                M.set_text(self.st, self.pid, self.n, mid, d.words.text(), self.me)
                M.set_style(self.st, self.pid, self.n, mid, d.result_style(), self.me)
            self.commit(both)

    def edit_comment(self, mid, cid):
        n = self.n_of(mid)
        c = M.comment(self.st, self.pid, n, mid, cid)
        text = D.ask_text(self, "Edit comment", "Your comment", c["text"])
        if text:
            self.commit(M.edit_comment, self.st, self.pid, n, mid, cid, self.me, text)

    # ---------------------------------------------------------------- people and efforts
    def _fill_people(self):
        m = self.person_menu
        m.clear()
        for p in self.st["people"]:
            a = m.addAction(dot_icon(p["color"]), "%s  (%s)" % (p["name"], p["role"]))
            a.setCheckable(True); a.setChecked(p["name"] == self.me)
            a.triggered.connect(lambda _=False, n=p["name"]: self.switch_person(n))
        m.addSeparator()
        m.addAction("Add a person...", self.add_person)
        m.addAction("People and roles...", self.people_roles)

    def switch_person(self, name):
        self.me = name
        self.store.set_me(name)
        M.add_person(self.st, name)
        self.save()
        self.refresh()
        self.statusBar().showMessage("Now reviewing as " + name + ".", 4000)

    def add_person(self):
        name = D.ask_text(self, "Add a person", "Name", ok="Add")
        if name:
            self.commit(M.add_person, self.st, name)
            self.switch_person(name)

    def people_roles(self):
        work = M.clone(self.st)
        d = D.PeopleRoles(self, work, self.store.roles())
        d.exec()
        self.store.set_roles(d.roles)
        for eid in [e["id"] for e in self.store.efforts() if e["id"] != self.eid] if d.removed else []:
            other = self.store.load(eid)
            for r in d.removed:
                M.remove_role(self.store.roles() + [r], r, [other])
            self.store.save(eid, other)
        if work != self.st:
            self.commit(lambda: self.st.update(work))

    def _fill_efforts(self, menu, extras=True):
        menu.clear()
        for e in self.store.efforts():
            a = menu.addAction(e["name"]); a.setCheckable(True); a.setChecked(e["id"] == self.eid)
            a.triggered.connect(lambda _=False, eid=e["id"]: self.open_effort(eid))
        if extras:
            menu.addSeparator()
            menu.addAction("New effort...", self.new_effort)
            menu.addAction("Rename this effort...", self.rename_effort)

    def new_effort(self):
        name = D.ask_text(self, "New effort", "Effort name", ok="Make")
        if name:
            try:
                eid = self.store.new_effort(name)
            except ValueError as e:
                D.tell(self, "New effort", str(e))
                return
            self.open_effort(eid)

    def rename_effort(self):
        name = D.ask_text(self, "Rename effort", "Effort name", self.st["effort"]["name"])
        if name:
            try:
                self.store.rename_effort(self.eid, name)
            except ValueError as e:
                D.tell(self, "Rename effort", str(e))
                return
            self.st["effort"]["name"] = name
            self.save()
            self.refresh()
