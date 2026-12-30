"""Redlining (4.354.0, RL-A, open item 275; claude/stationkeeper-redlining-in-the-app-direction-2026-11-25.md, "The first
release"; his words 2026-12-26 22:55 MT: "Redlining needs to allow users to redline the document and have them added to an
export", "Needs to work on word and excel"). The page opens on the document: select words, mark them, export.

The top line: the document (Redlining's own list), what to know about it, Undo, More and Export. Under it the document's
page (redlineview; an Excel file's sheets, redlinesheetview) with the small bar (redlinebar), and the list beside it
(redlinelist). With no document chosen it is the list of documents (redlinepage.PreparePage), as before.

A document is prepared when it is chosen, never before (his rule that nothing runs by itself). Each redline is saved in
the Effort Redlines workbook as it is made (redlinework). Rules only (No AI); nothing leaves the PC."""
import datetime, html, os

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QComboBox, QHBoxLayout, QMenu, QWidget

import diag
import redlinesbook as RB
import redlinework as RK
from counted import s as _pl
from . import design as D, redlineink as INK
from .redlinebar import MarkBar
from .redlinecome import ComparePane
from .redlinelist import MarkList
from .redlinepage import PreparePage, _open, folder
from .redlinesheetview import SheetView
from .redlineview import PageView

LAST = "redline_open"                            # the effort's setting: the document Redlining was last on
RETRY = 5000                                     # ms between tries while the workbook is open in Excel
EVERY = "All documents"
PLAIN_TIP = "The copy to send: removed words red and struck through, added words red. No names, no comments, nothing to accept."
TRACKED_TIP = ("For your team to review: real Word changes and comments, each under the name of the person who made it. Word shows "
               "them in the color set on each PC.")
NO_TRACKED = "Excel has no tracked changes a file carries"


class RedlinePage(PreparePage):
    def __init__(self, host):
        super().__init__(host)
        self.doc_id, self.work, self._keeper, self.last, self._sync = "", None, None, None, False
        self.came, self._pair = None, (0, 0)
        self.pick_doc = QComboBox(); self.pick_doc.setMinimumWidth(260); self.pick_doc.setMaximumWidth(420)
        self.pick_doc.setAccessibleName("The document to redline")
        self.pick_doc.activated.connect(self._picked_doc)
        self.top.insertWidget(0, self.pick_doc)
        self.pick_ver = QComboBox(); self.pick_ver.setAccessibleName("The version of its redlines"); self.pick_ver.hide()
        self.pick_ver.activated.connect(lambda i: self.open_doc(self.doc_id, version=self.pick_ver.itemData(i)))
        self.top.insertWidget(1, self.pick_ver)
        self.say.setTextInteractionFlags(Qt.TextBrowserInteraction); self.say.setOpenExternalLinks(False)
        self.say.linkActivated.connect(self._link)
        self.b_undo = self.bar.add("Undo", lambda: self.undo(), "Puts the last redline back as it was")
        self.b_export = self.bar.primary("Export to Word", None, "")
        self.menu = QMenu(self.b_export); self.menu.setToolTipsVisible(True); self.b_export.setMenu(self.menu)
        self.menu.aboutToShow.connect(self._export_menu)
        self.a_come = self.bar.more("Bring In a Returned Copy...", lambda: self.bring_in(), "A copy that came back with redlines: kept as an update or a replacement")
        self.a_compare = self.bar.more("Compare Versions", lambda: self.compare(), "Any two versions of this document's redlines")
        self.a_check = self.bar.more("Check the Word Copy", lambda: self.show_check(), "The Word copy against the customer's document, word for word")
        self.a_word = self.bar.more("Open the Word Copy", lambda: _open(self.work.base) if self.work else None, "The clean copy the redlines are made on")
        self.a_book = self.bar.more("Open the Effort Redlines Workbook", lambda: _open(self.keeper().path) if self.keeper() else None,
                                    "Every redline of this effort, one row each")
        self.colors = QMenu("Color of Our Redlines", self); self.bar.more_menu.addMenu(self.colors)
        for name, code in INK.COLORS:
            a = self.colors.addAction(name); a.setCheckable(True); a.setData(code)
            a.triggered.connect(lambda _on=False, code=code: self.set_color(code))
        self.desk = QWidget(); h = QHBoxLayout(self.desk); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["m"])
        self.page_view, self.sheet_view = PageView(), SheetView()
        for v in (self.page_view, self.sheet_view):
            h.addWidget(v, 1); v.hide()
            v.picked.connect(self._offer); v.let_go.connect(self._let_go); v.touched.connect(self._touched); v.key.connect(self._key)
        self.list = MarkList(); h.addWidget(self.list)
        self.list.went.connect(self.go_mark); self.list.edit.connect(self.edit_mark); self.list.off.connect(self.take_off)
        self.layout().addWidget(self.desk, 1); self.desk.hide()
        self.pane = ComparePane(); self.layout().addWidget(self.pane, 1); self.pane.hide()
        self.pane.left.connect(self._mode); self.pane.chosen.connect(self.compare); self.pane.went.connect(self._from_compare)
        self.mark_bar = MarkBar(self.desk); self.mark_bar.chosen.connect(self._chosen); self.mark_bar.closed.connect(self._box_closed)
        self._spans = []
        self.retry = QTimer(self, interval=RETRY, timeout=self._save_waiting)
        self._mode()

    # -------------------------------------------------------------- the effort's redlines
    def who(self):
        import effort as E
        from .modes import settings
        return ((settings() or {}).get("my_name") or "").strip() or E.user_name()

    def keeper(self):
        """The effort's workbook, or None with no effort open."""
        h = self.host
        if h.ws is None or not getattr(h, "effort_path", ""):
            return None
        path = RB.path_of(h.effort_path, h.effort_name)
        if self._keeper is None or self._keeper.path != path or self._keeper.ws is not h.ws:
            import app_gui
            self._keeper = RK.Keeper(path, h.effort_name, h.ws, self.who(), f"Stationkeeper {app_gui.APP_VERSION}")
        self._keeper.who = self.who()
        return self._keeper

    @property
    def view(self):
        return self.sheet_view if self.work is not None and self.work.excel else self.page_view

    # -------------------------------------------------------------- which document
    def refresh(self, select=None):
        super().refresh(select)
        h = self.host
        if self.work is not None and (self._keeper is None or self._keeper.ws is not h.ws or self.doc_id not in [r[0] for r in self.rows]):
            self.close_doc()                              # another effort, or the document left the list
        self._fill_docs()
        if self.work is None and h.ws is not None and select is None and h.ws.get(LAST) and self.isVisible():
            did = h.ws.get(LAST)
            if any(r[0] == did and self.base_of(r) for r in self.rows):
                self.open_doc(did)
                return
        if self.work is not None:
            r = next(r for r in self.rows if r[0] == self.doc_id)
            if self.base_of(r) != self.work.base or r[1] != self.work.name or self._moved() or self._more_versions():
                self.open_doc(self.doc_id)                # prepared again, renamed, or changed in Word since
                return
            if self.work.refresh():
                self._changed()
        self._mode()

    def _more_versions(self):
        """A copy brought in on another PC."""
        import redlineversions as RV
        return len(RV.versions(self.work.keeper, self.work.name)) != len(self.work.have)

    def _moved(self):
        try:
            return self._stamp != (os.path.getmtime(self.work.base), os.path.getsize(self.work.base))
        except OSError:
            return False

    def showEvent(self, e):
        super().showEvent(e)
        if self.work is None and self.host.ws is not None and self.host.ws.get(LAST) and self.rows:
            QTimer.singleShot(0, lambda: self.refresh() if self.isVisible() and self.work is None else None)

    def _fill_docs(self):
        self._sync = True
        self.pick_doc.clear()
        self.pick_doc.addItem(EVERY, "")
        for did, name, _p, k in self.rows:
            self.pick_doc.addItem(name, did)
        i = self.pick_doc.findData(self.doc_id) if self.work is not None else 0
        self.pick_doc.setCurrentIndex(max(0, i))
        self._sync = False

    def _picked_doc(self, i):
        did = self.pick_doc.itemData(i)
        if self._sync:
            return
        if not did:
            self.close_doc(forget=True); self.refresh(select=self.doc_id or None)
        elif did != self.doc_id or self.work is None:
            if not self.open_doc(did):
                self._fill_docs()

    def base_of(self, row):
        """The file a document's redlines are made on, or "" when it is not prepared."""
        import redlineprep as RP
        if row[3] in ("missing", "file"):
            return ""
        return RP.state(folder(self.host, make=False), row[2])["copy"]

    def open_doc(self, doc_id, anyway=False, version=None):
        """Opens a document of the list on its page, prepared first when it is not. version: one of its redlines' versions;
        None: the current one. True when it is open."""
        r = next((i for i, x in enumerate(self.rows) if x[0] == doc_id), None)
        if r is None:
            return False
        self.table.selectRow(r)
        row = self.rows[r]
        __import__("skqt.ownplaces", fromlist=["x"]).once(self.host, "redlines")     # 4.376.0: his own folders: asked once
        base = self.base_of(row)
        if not base:
            if not self.prepare(r, anyway=anyway):        # it says why in the status line, and the row is there to act on
                return False
            row = next((x for x in self.rows if x[0] == doc_id), row)
            base = self.base_of(row)
            if base and row[3] in ("pdf", "picture"):
                self._check_prepared(row, base)
        k = self.keeper()
        if not base or k is None:
            return False
        from . import offthread as OT
        try:
            work = OT.run(self.host, "Opening the document", row[1], lambda: self._read(k, row, base, version))
        except (ValueError, KeyError, OSError, SyntaxError) as e:
            diag.swallowed()
            self.host.status(str(e) if str(e).startswith("This ") else f"{row[1]} could not be read, so it cannot be redlined here. Open it in its own program.")
            return False
        self.work, self.doc_id, self.last, self.came = work, doc_id, None, None
        self._stamp = (os.path.getmtime(base), os.path.getsize(base))
        if self.host.ws.get(LAST) != doc_id:
            self.host.ws.set(LAST, doc_id)
        self.view.show_work(work, self.color())
        self._changed(); self._fill_docs(); self._mode()
        self.view.setFocus()
        diag.activity("redline_opened", n=len(work.marks))
        return True

    def _read(self, k, row, base, version=None):
        import redlinecopy as RC
        import redlineversions as RV
        side = RC.sidecar(base) or {}
        RK.named(k, row[0], row[1])
        w = RK.Work(k, row[1], base, folder(self.host), source=os.path.basename(row[2]), version=version or RV.current(k, row[1]))
        w.have = RV.versions(k, row[1])
        if not w.excel and side.get("layout") not in ("word", "existing"):
            w.pages = RK.pages_of(w.doc, side)
        w.red = w.doc.own_red()
        return w

    def close_doc(self, forget=False):
        self.mark_bar.shut()
        self.work, self.last = None, None
        if forget and self.host.ws is not None:
            self.host.ws.set(LAST, "")
        self._mode()

    def _mode(self):
        """The list of documents, or the document's page."""
        on = self.work is not None
        now = self.is_current()
        self.pane.hide()
        for w in (self.page_view, self.sheet_view):
            w.setVisible(on and w is self.view)
        self.desk.setVisible(on)
        self.b_undo.setVisible(now); self.b_export.setVisible(now)
        for a in (self.a_check, self.a_word, self.a_book, self.a_come, self.colors.menuAction()):
            a.setVisible(on)
        self.a_compare.setVisible(on and len(self.work.have) > 1); self._fill_versions()
        self.pick_doc.setVisible(bool(self.rows))
        if on:
            self.table.hide(); self.empty.hide(); self.bar.show(); self.say.show()
            self.b_export.setText("Export to Excel" if self.work.excel else "Export to Word")
            self.a_check.setVisible(self._side().get("layout") in ("document", "slides", "existing")); self.a_word.setVisible(not self.work.excel)
            for a in self.colors.actions():
                a.setChecked(a.data() == self.color())
            self._say()

    # -------------------------------------------------------------- versions (4.354.0, RL-B)
    def is_current(self):
        return self.work is not None and self.work.version == self.work.have[-1]["n"]

    def _fill_versions(self):
        """The versions, newest first; the replaced ones apart, at the end. Nothing to pick with one."""
        c, have = self.pick_ver, self.work.have if self.work is not None else []
        c.clear()
        for v in [v for v in reversed(have) if not v["replaced"]]:
            c.addItem(f"Version {v['n']}" + (" (current)" if v is have[-1] else ""), v["n"])
        gone = [v for v in reversed(have) if v["replaced"]]
        if gone:
            c.insertSeparator(c.count())
        for v in gone:
            c.addItem(f"Replaced: Version {v['n']}", v["n"])
        if have:
            c.setCurrentIndex(c.findData(self.work.version))
        c.setVisible(len(have) > 1)

    def _look_only(self):
        """An older version is looked at, never changed. True, and said, when this is one."""
        if self.is_current():
            return False
        self.host.status(f"Version {self.work.version} is kept as it was. Version {self.work.have[-1]['n']} is the one to work on.")
        return True

    def bring_in(self, path=None, how=None, of=None):
        """A copy that came back, read, compared with the current version and kept as he answers. how, of (tests): the
        answer. Returns the new version's number, or None."""
        import redlineversions as RV
        from . import offthread as OT, redlinecome as RCM
        if self.work is None:
            return None
        if not self.is_current() and not self.open_doc(self.doc_id):
            return None
        w = self.work
        if path is None:
            if os.environ.get("AH_TEST"):
                return None
            from PySide6.QtWidgets import QFileDialog
            path, _f = QFileDialog.getOpenFileName(self, "The Returned Copy", folder(self.host), "Excel (*.xlsx *.xlsm)" if w.excel else "Word (*.docx *.docm)")
            if not path:
                return None
        name = os.path.basename(path)
        try:
            back = OT.run(self.host, "Reading the returned copy", name, lambda: RV.read_back(w, path))
        except (ValueError, KeyError, OSError, SyntaxError) as e:
            diag.swallowed()
            self.host.status(str(e) if str(e).startswith("This ") else f"{name} could not be read. Close it if it is open, then try again.")
            return None
        if back["same"]:
            self.host.status(f"{name} has the same redlines as Version {back['same']}, so nothing was added.")
            return None
        rows = RV.compare(w.marks, back["marks"], w.order)
        if len(w.have) == 1 and not w.marks and not w.unplaced:
            how = "first"
        elif how is None:
            d = RCM.ask(self.host, name, w.name, w.have, rows, back)
            how, of = d.how, d.of
            if not how:
                return None
        try:
            n = OT.run(self.host, "Keeping the returned copy", name, lambda: RV.take(w, path, back, how, of))
        except OSError:
            diag.swallowed()
            self.host.status("The returned copy could not be kept in the effort's Redlines folder. Nothing was changed.")
            return None
        self.open_doc(self.doc_id)
        self.came = dict(back, name=name)
        if how != "first":
            self._say(); self.compare(n - 1, n)
        else:
            self._say()
        return n

    def compare(self, a=None, b=None):
        """Two versions beside each other; the current one against the one before it when none is named."""
        import redlineversions as RV
        w = self.work
        if w is None or len(w.have) < 2:
            return []
        b = b or w.have[-1]["n"]
        a = a or w.have[-2]["n"]
        of = {n: w if n == w.version else RK.Work(w.keeper, w.name, w.base, w.folder, w.source, n) for n in {a, b}}
        rows = RV.compare(of[a].marks, of[b].marks, w.order)
        self.mark_bar.shut()
        self.pane.show_rows(w.have, a, b, rows, lambda m: w.place(w.where(m)))
        self.desk.hide(); self.b_undo.hide(); self.b_export.hide(); self.say.setText(""); self.pane.show(); self.pane.table.resizeRowsToContents()
        self._pair = (a, b)
        return rows

    def _from_compare(self, mid):
        if self.work.version != self._pair[1] and not self.open_doc(self.doc_id, version=self._pair[1]):
            return
        self._mode(); self.go_mark(mid); self.list.pick(mid)

    def color(self):
        return (self.work.state().get("color") if self.work is not None else "") or "FF0000"

    def set_color(self, code):
        self.work.set_state(color=code)
        self.view.show_work(self.work, code)
        self._mode()

    # -------------------------------------------------------------- the line at the top
    def _side(self):
        import redlinecopy as RC
        return (RC.sidecar(self.work.base) or {}) if self.work is not None else {}

    def _check_prepared(self, row, base):
        """The check that runs once after a document is prepared: the Word copy against the customer's, word for word."""
        import redlinecheck as CK
        import redlineprep as RP
        from . import offthread as OT
        pdf = RP.page_form(row[2], self._folders()[1], make=False)
        if not pdf:
            return
        try:
            n = len(OT.run(self.host, "Checking the Word copy", row[1] + ": word for word", lambda: CK.faithful(pdf, base))["differences"])
            RP._side_update(base, checked={"at": datetime.datetime.now().isoformat(timespec="seconds"), "left": n})
            self.host.finish_line.soon()
        except Exception:  # noqa: BLE001 (a check that cannot run is not a reason to keep the document closed)
            diag.swallowed()

    def _say(self):
        """What to know about this document, one line: what the last export said, else how the copy stands."""
        w, k = self.work, self.keeper()
        out = []
        if k is not None and k.waiting:
            out.append(f"The Effort Redlines workbook {'is from a later version of Stationkeeper' if k.why == 'newer' else 'is open in Excel or cannot be written'}: "
                       f"{k.waiting} change{_pl(k.waiting)} wait{'s' if k.waiting == 1 else ''} here and {_pl(k.waiting, 'are', 'is')} saved when it is free.")
        if len(w.have) > 1:
            import redlineversions as RV
            v = next(v for v in w.have if v["n"] == w.version)
            who = f", brought in {v['on'][:10]}" + (f" by {v['by']}" if v["by"] else "") if v["how"] in ("update", "replacement") else ""
            out.append(html.escape(RV.said(v) + who) + ("." if self.is_current() else ", kept as it was: to look at only."))
        if self.came:
            n = len(self.came["edits"]) + len(self.came["lost"])
            if n:
                out.append(f"<a href='came'>{n} thing{_pl(n)} in {html.escape(self.came['name'])}</a> {_pl(n, 'were', 'was')} not taken in: look at {_pl(n, 'them', 'it')}.")
        if not self.is_current():
            pass
        elif self.last is not None:
            out.append(said_export(self.last))
        else:
            side = self._side()
            left = (side.get("checked") or {}).get("left")
            if (side.get("layout") == "word" or left == 0) and len(w.have) == 1:
                out.append("Word copy matches the customer's document.")
            elif left:
                out.append(f"<a href='check'>{left} difference{_pl(left)}</a> between the Word copy and the customer's document.")
            if w.red:
                out.append(f"The customer's own file has red or struck words in {len(w.red)} place{_pl(len(w.red))}: <a href='color'>choose another color for ours</a>."
                           if self.color() == "FF0000" else f"Ours are in {dict((c, n) for n, c in INK.COLORS).get(self.color(), 'another color').lower()}, because the customer's file has red or struck words of its own.")
            if w.stale():
                out.append("Redlines changed after the last copy to send: export it again.")
        if w.unplaced:
            out.append(f"{len(w.unplaced)} redline{_pl(len(w.unplaced))} {_pl(len(w.unplaced), 'are', 'is')} not placed: see the top of the list.")
        self.say.setText(" ".join(out))
        self.say.setVisible(bool(out))

    def _link(self, where):
        if where == "check":
            self.show_check()
        elif where == "color":
            from PySide6.QtGui import QCursor
            if not os.environ.get("AH_TEST"):
                self.colors.popup(QCursor.pos())
        elif where == "file" and self.last:
            _open(self.last["path"])
        elif where == "folder" and self.last:
            _open(os.path.dirname(self.last["path"]))
        elif where == "found" and self.last:
            self.show_found()
        elif where == "came" and self.came:
            self.show_came()

    def show_check(self):
        """The differences between the Word copy and the customer's document, on Check."""
        base, h = self.work.base, self.host
        h.go("rcheck")
        h.rcheck_page.refresh()
        return h.rcheck_page.check_copy(base)

    def show_came(self):
        """What a returned copy held that was not taken in: edits made without marking them, and redlines with no place."""
        from .redlinefound import show
        rows = [("Edited without a redline", x["place"], x["was"], x["now"]) for x in self.came["edits"]]
        rows += [("Not placed", x["place"], x["words"], x["new"] or x["note"]) for x in self.came["lost"]]
        return show(self.host, self.came["name"], ("What", "Place", "Was", "Now"), rows)

    # -------------------------------------------------------------- marking
    def _offer(self, spans, rect, kinds):
        self._spans = spans
        if not self.is_current():
            return
        v = self.view
        r = rect.translated(v.mapTo(self.desk, v.rect().topLeft()))
        self.mark_bar.offer(r, kinds, here=len(spans) == 1 and spans[0][1] == spans[0][2] and kinds == ("Insert",))

    def _let_go(self):
        self.mark_bar.shut()

    def _box_closed(self):
        if self.work is not None and QApplication.focusWidget() is None:
            self.view.setFocus()

    def _key(self, k):
        self.mark_bar.press(k)

    def _touched(self, mid):
        self.list.pick(mid); self.view.redraw(mid)

    def _chosen(self, kind, words):
        self.mark(kind, self._spans, words)

    def mark(self, kind, spans, words=""):
        """Makes a redline of a kind in the places selected. Returns what was made."""
        if self.work is None or self._look_only():
            return []
        had = {m["id"] for m in self.work.marks}
        try:
            got = self.work.add(kind, spans, new=words if kind != "Comment" else "", note=words if kind == "Comment" else "")
        except ValueError as e:
            self.host.status(str(e)); self.mark_bar.refuse(str(e))
            return []
        except OSError:
            self._not_saved()
            got = [m for m in self.work.marks if m["id"] not in had]     # it waits, and shows meanwhile
        if got:
            self.last = None
            self._changed(""); self.list.pick(got[0]["id"])     # not lit on the page: its own red or yellow is what to see
            diag.activity("redline_made")
        self.view.clear_selection(); self.view.setFocus()
        return got

    def _not_saved(self):
        diag.swallowed()
        self.host.status("The Effort Redlines workbook could not be written. Your redlines wait here and are saved when it can be.")

    def _changed(self, light=None):
        """The page, the list and the line, after the redlines changed."""
        self.view.redraw(light)
        self.list.fill(self.work, self.who(), not self.is_current())
        if light:
            self.list.pick(light)
        self.b_undo.setEnabled(self.work.can_undo())
        self._say()
        if self.work.keeper.waiting and not self.retry.isActive():
            self.retry.start()
        self.host.finish_line.soon()

    def go_mark(self, mid):
        self.mark_bar.shut()
        self.view.light(mid)

    def edit_mark(self, mid):
        m = next((m for m in self.work.marks if m["id"] == mid), None)
        if m is None or m["kind"] == "Strike" or self._look_only():
            return
        self.view.light(mid); self.list.pick(mid)
        r = self.view.rect_of(mid).translated(self.view.mapTo(self.desk, self.view.rect().topLeft()))
        self.mark_bar.type(m["kind"], m["note"] if m["kind"] == "Comment" else m["new"].strip(), lambda t: self._edited(mid, t), r)

    def _edited(self, mid, words):
        try:
            self.work.edit(mid, words)
        except OSError:
            self._not_saved()
        self.last = None
        self._changed(mid)

    def take_off(self, mid):
        if self._look_only():
            return
        try:
            if any(m["id"] == mid for m in self.work.marks):
                self.work.remove(mid)
            else:
                self.work.remove_row(mid)
        except OSError:
            self._not_saved()
        self.last = None
        self._changed("")

    def undo(self):
        if self.work is None:
            return False
        try:
            did = self.work.undo()
        except OSError:
            self._not_saved(); did = True
        self.last = None
        self._changed("")
        return did

    def _save_waiting(self):
        k = self._keeper
        if k is None or not k.waiting:
            self.retry.stop()
            return
        try:
            done = k.flush()
        except OSError:
            done = False
        if done:
            self.retry.stop()
            if self.work is not None:
                self.work.refresh(); self._changed()

    # -------------------------------------------------------------- the copies
    def _export_menu(self):
        self.menu.clear()
        if self.work is None:
            return
        a = self.menu.addAction("Red text and strikethrough: the copy to send", lambda: self.export("plain")); a.setToolTip(PLAIN_TIP)
        if self.work.excel:
            a = self.menu.addAction(NO_TRACKED); a.setEnabled(False)
        else:
            a = self.menu.addAction("With tracked changes: for your team to review", lambda: self.export("tracked")); a.setToolTip(TRACKED_TIP)
        self.menu.addSeparator()
        self.menu.addAction("Exceptions table (Excel)", lambda: self.exceptions("xlsx"))
        self.menu.addAction("Exceptions table (Word)", lambda: self.exceptions("docx"))
        for a in self.menu.actions()[-2:]:
            a.setToolTip("Each redline a row: the customer's number, the original and our words")

    def export(self, kind="plain"):
        """Makes a dated copy with the redlines, checks it and says what it found in one line. Returns the result, or None."""
        if self.work is None:
            return None
        if not self.work.marks:
            self.host.status("There are no redlines to export yet.")
            return None
        from . import offthread as OT
        try:
            res = OT.run(self.host, "Making the Excel copy" if self.work.excel else "Making the Word copy", self.work.name + ": its redlines, then the check",
                         lambda: self.work.export(kind))
        except (OSError, ValueError, KeyError, SyntaxError) as e:
            diag.swallowed()
            self.host.status(str(e) if str(e).startswith("This ") else "The copy could not be written in the effort's Redlines folder. Nothing was changed.")
            return None
        if kind == "plain":
            try:
                import effortrec as RR
                import redlinedeliv as RV
                res["deliverable"] = RV.take(RR.Record(self.host.ws.root), self.doc_id, res, who=self.who())
            except Exception:  # noqa: BLE001 (the copy is made either way)
                diag.swallowed()
        self.last = res
        self._say()
        self.host.finish_line.soon()
        return res

    def found(self):
        """(columns, rows) of what the last export has to look at."""
        r = self.last or {}
        rows = [("Not the same as the page", x.get("place", ""), x.get("was", ""), x.get("now", "")) for x in r.get("differences") or []]
        rows += [("Not placed", x.get(RB.PLACE, "") or f"{x.get('sheet', '')}, {x.get('cell', '')}".strip(", "), x.get(RB.THEIRS, x.get("words", "")), x.get(RB.OURS, x.get("new", "")))
                 for x in r.get("not_placed") or []]
        rows += [("Formula shows an error", f"{x['sheet']}, {x['cell']}", "", "It uses a number that now also holds the struck one") for x in r.get("errors") or []]
        rows += [("Total leaves a number out", f"{x['sheet']}, {x['cell']}", "", "It adds up without the changed number") for x in r.get("leaves_out") or []]
        rows += [("Reads a changed number as words", f"{x['sheet']}, {x['cell']}", "", "Look at what it shows") for x in r.get("reads") or []]
        rows += [("Still in the copy", x, "", "") for x in r.get("left") or []]
        return ("What", "Place", "Was", "Now"), rows

    def show_found(self):
        from .redlinefound import show
        return show(self.host, os.path.basename(self.last["path"]), *self.found())

    def exceptions(self, ext):
        """The exceptions table, from the redlines on the page. Returns its path, or None."""
        import redlineexcept as EX
        import redlineprep as RP
        import workspace as W
        rows = self.work.exceptions()
        if not rows:
            self.host.status("There are no redlines to list yet.")
            return None
        f = folder(self.host); W.make_folder(f)
        path = RP._unused(os.path.join(f, f"{os.path.splitext(self.work.source)[0]} - exceptions - {datetime.date.today().isoformat()}.{ext}"))
        try:
            (EX.to_excel if ext == "xlsx" else EX.to_word)(rows, path)
        except OSError:
            diag.swallowed()
            self.host.status("The exceptions table could not be written in the effort's Redlines folder.")
            return None
        self.host.toast("Exceptions table written")
        return _open(path)


def said_export(r):
    """One line about a copy just made: what is in it, whether it checks out, and what to look at."""
    n, name = r["made"], html.escape(os.path.basename(r["path"]))
    out = [f"<a href='file'>{name}</a> made with {n} redline{_pl(n)}"
           + (f" and {r['comments']} comment{_pl(r['comments'])}." if r.get("comments") else ".")]
    if r.get("deliverable"):
        out.append(f"It is now the file of {html.escape(' and '.join(r['deliverable']))} on Deliverables.")
    k = len(r["differences"])
    out.append("It matches the page, word for word." if not k else f"<a href='found'>{k} difference{_pl(k)}</a> from the page: look before you use it.")
    if r["not_placed"]:
        k = len(r["not_placed"])
        out.append(f"<a href='found'>{k} redline{_pl(k)} {_pl(k, 'are', 'is')} not in it</a>: {_pl(k, 'their', 'its')} words were not found.")
    if r.get("left_out"):
        out.append(f"{r['left_out']} comment{_pl(r['left_out'])} left out.")
    if r.get("errors"):
        k = len(r["errors"])
        out.append(f"<a href='found'>{k} formula{_pl(k)} now show{'s' if k == 1 else ''} an error</a>.")
    if r.get("leaves_out"):
        k = len(r["leaves_out"])
        out.append(f"<a href='found'>{k} total{_pl(k)} leave{'s' if k == 1 else ''} a changed number out</a>.")
    if r.get("left"):
        out.append(f"<a href='found'>It still holds {html.escape(' and '.join(r['left']))}</a>.")
    return " ".join(out)
