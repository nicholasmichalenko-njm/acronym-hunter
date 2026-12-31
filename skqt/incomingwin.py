"""The window after a draft is added (4.358.0, ID-1 and ID-2; incoming.py): the edits it lost and the pictures older than
the approved one, and a Word copy with both put right. A clean draft opens nothing. The check runs off the window's thread
and only compares. The way back is the draft's row on Documents (a click on its Status, or Details).

after_add(page, made): what an add filed      after_filed(host, before): what any other way filed (before: newest(ws))
see(page, doc_id): the row's way back         busy(page)
page.incoming: the window, or None. Rules only (No AI); nothing leaves the PC."""
import html, os

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QCheckBox, QDialog, QHBoxLayout, QMessageBox, QTextBrowser, QVBoxLayout

import diag
import incoming as IN
import wordedit
from . import design as D
from . import progress as PR

COPY, NEXT, FOLDER = "Make a Word Copy", "Make It the Next Draft", "Show in Folder"
DOOR = "See What Is Missing..."


# ------------------------------------------------------------------ the checks, one at a time
class Looker(QObject):
    def __init__(self, page):
        super().__init__(page)
        self.page, self.queue, self.worker, self.found = page, [], None, []
        self.ws, self.id, self.asked = None, "", False    # the check under way

    def busy(self):
        return self.worker is not None or bool(self.queue)

    def look(self, ids, asked=False):
        """asked: the person pressed the row, so a draft with nothing wrong is said too. A draft pressed again while it is
        being checked is not checked twice; one filed again is, since its newest version may be a later one."""
        ws = self.page.host.ws
        for i in ids if ws is not None else ():
            k = next((n for n, q in enumerate(self.queue) if q[0] is ws and q[1] == i), None)
            if k is not None:
                self.queue[k] = (ws, i, self.queue[k][2] or asked)
            elif asked and self.worker is not None and self.ws is ws and self.id == i:
                self.asked = True
            else:
                self.queue.append((ws, i, asked))
        self._next()

    def _next(self):
        if self.worker is not None or not self.queue:
            return
        ws, i, self.asked = self.queue.pop(0)
        self.ws, self.id = ws, i

        def job(_progress, _stop):
            import draftvols as DVO
            lib = DVO._library(ws)                         # the job's own copy
            d = lib.doc(i)
            was = IN.row_words(ws, d) if d else ""
            r = IN.arrived(ws, lib, d)
            return r, bool(d) and IN.row_words(ws, d) != was
        self.worker = PR.JobWorker(job)
        self.worker.done.connect(self._done)
        self.worker.start()

    def _done(self, r):
        self.worker = PR.let_go(self.worker)
        page = self.page
        if self.ws is page.host.ws and page.lib is not None:  # else another effort was opened meanwhile
            if isinstance(r, Exception):
                page.host.status("The new draft could not be compared with the earlier ones. The draft itself is added.")
            else:
                r, changed = r
                if changed:                                # else the list stays as it is, with what was just added picked
                    page.fill()
                self.found = [x for x in self.found if x["doc"] != self.id]      # what this check says takes its place
                now = getattr(page, "incoming", None)
                if r is not None and now is not None and now.isVisible() and (now.r["doc"], now.r["version"]) == (r["doc"], r["version"]):
                    pass                                    # its window is open already
                elif r is not None:
                    diag.activity("draft_missing_edits", n=len(r["edits"]) + len(r["pictures"]))
                    self.found.append(r)
                    self.show_next()
                elif self.asked:
                    copy = IN.copy_of(self.ws, page.lib.doc(self.id) or {})        # 4.378.0 (D79)
                    page.host.toast("Nothing is missing from this draft now." + (f" The Word copy made of it is beside the draft: {os.path.basename(copy)}. Add it to "
                                                                                 "Documents to make it the next draft." if copy else ""))
        self._next()

    def show_next(self):
        """One window at a time; the next draft's opens when this one closes."""
        now = getattr(self.page, "incoming", None)
        if self.found and not (now is not None and now.isVisible()):
            r = self.found.pop(0)
            if now is not None:
                now.deleteLater()                          # it holds the drafts' text
            w = self.page.incoming = Window(self.page, r)
            w.finished.connect(self._closed)
            w.open()

    def _closed(self, _code):
        if self.ws is not self.page.host.ws:
            self.found.clear()
        self.show_next()


def _looker(page):
    if getattr(page, "_looker", None) is None:
        page._looker = Looker(page)
    return page._looker


def busy(page):
    return getattr(page, "_looker", None) is not None and page._looker.busy()


def after_add(page, made):
    ids = list(dict.fromkeys(d["id"] for d, _v in made or [] if page.lib is not None and (page.lib.doc(d["id"]) or {}).get("draft")))
    if ids:
        _looker(page).look(ids)
    return ids


def newest(ws):
    """{draft: its newest version}, before a file is filed some other way than Add Documents."""
    try:
        import draftvols as DVO
        lib = DVO._library(ws)
        return {d["id"]: d["versions"][-1]["id"] for d in lib.all if d.get("draft") and d.get("versions")} if lib is not None else {}
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return {}


def after_filed(host, before):
    page = getattr(host, "library_page", None)
    ids = [i for i, v in newest(host.ws).items() if before.get(i) != v] if page is not None else []
    if ids and page.lib is not None:
        _looker(page).look(ids)
    return ids


def see(page, doc_id):
    _looker(page).look([doc_id], asked=True)


# ------------------------------------------------------------------ the window
class Window(QDialog):
    def __init__(self, page, r):
        super().__init__(page)
        self.page, self.host, self.ws, self.r = page, page.host, page.host.ws, r
        d = page.lib.doc(r["doc"]) or {}
        self.copy, self.filed = IN.copy_of(self.ws, d), ""
        self.setWindowTitle(r["name"]); self.setMinimumSize(720, 480)
        v = QVBoxLayout(self); v.setSpacing(D.SPACE["m"])
        self.title = D.label(IN.headline(r), "title"); v.addWidget(self.title)
        self.made = D.label(f"It looks like {r['label']} was made from {r['made_from']}." if r["edits"] and r["made_from"] else "", "muted")
        self.made.setVisible(bool(self.made.text())); v.addWidget(self.made)
        self.view = QTextBrowser(); self.view.setAccessibleName("What is missing"); self.view.setOpenLinks(False)
        self.view.setHtml(self._html()); v.addWidget(self.view, 1)
        self.next = D.label("", None); v.addWidget(self.next)
        self.done_box = QCheckBox(f"{r['label']} is fine as it is. Don't show this again"); v.addWidget(self.done_box)
        row = QHBoxLayout(); v.addLayout(row); row.addStretch(1)
        self.b_close = D.button("Close", "ghost", self.close)
        self.b_word = D.button("Open the Word Copy", None, self.open_copy)
        self.b_compare = D.button("Open Compare", None, self.compare)
        self.main = D.button(COPY, "primary", self.go)
        for b in self.buttons():
            row.addWidget(b)
        self.main.setDefault(True)
        self._say()

    def buttons(self):
        return [self.b_close, self.b_compare, self.b_word, self.main]

    def _html(self):
        muted, e_ = D.tokens()["muted"], html.escape
        out, at = [], None
        for e in self.r["edits"]:
            if e["section"] != at:
                at = e["section"]
                out.append(f"<h4>{e_(at or 'Before the first heading')}</h4>")
            did, now = IN.edit_lines(e, self.r["label"])
            out.append(f"<p>{e_(did)}" + (f"<br><span style='color:{muted}'>{e_(now)}</span>" if now else "") + "</p>")
        if self.r["pictures"]:
            out.append("<h4>Pictures</h4>" + "".join(f"<p>{e_(IN.picture_line(q))}</p>" for q in self.r["pictures"]))
        return "".join(out)

    def _say(self, problem=""):
        made = bool(self.copy)
        self.b_word.setVisible(made and not self.filed)
        self.b_compare.setVisible(not made and not self.filed)
        self.done_box.setVisible(not self.filed)
        self.main.setText(FOLDER if self.filed else NEXT if made else COPY)
        if self.filed:
            words = f"Send {self.filed} to the editor, so the next edits are made in it. {self.r['label']} is an earlier version now."
        elif made:
            words = (f"The Word copy is {os.path.basename(self.copy)}, beside the draft. It is not the current draft: {self.r['label']} is until you "
                     "make the copy the next draft. Accept or reject the edits in Word, save and close it, then come back here.")
        else:
            words = ("The Word copy has " + " and ".join((["the edits put back as tracked changes"] if self.r["edits"] else [])
                     + (["the approved pictures in place"] if self.r["pictures"] else [])) + ". The drafts are not changed.")
        self.next.setText(problem or words)
        self.next.setProperty("role", "warn" if problem else None)
        self.next.style().unpolish(self.next); self.next.style().polish(self.next)

    def go(self):
        return self.show_folder() if self.filed else self.make_next() if self.copy else self.make_copy()

    # -------------------------------------------------------------- the Word copy
    def make_copy(self):
        try:
            self.copy = IN.make_copy(self.ws, self.r)
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self._say(f"The Word copy could not be made ({type(e).__name__}). The drafts are as they were.")
            return None
        diag.activity("draft_copy_made", n=len(self.r["edits"]) + len(self.r["pictures"]))
        self.page.fill()
        self._say()
        self.open_copy()
        return self.copy

    def open_copy(self):
        from .dochub import open_path
        return open_path(self.page, self.copy)

    def ask(self, left):
        """What still waits in the copy: go on all the same?"""
        bits = [f"{left['changes']} tracked change" + ("" if left["changes"] == 1 else "s") + " from Stationkeeper not accepted or rejected"] if left["changes"] else []
        bits += [f"{left['comments']} comment" + ("" if left["comments"] == 1 else "s") + " from Stationkeeper"] if left["comments"] else []
        box = QMessageBox(QMessageBox.Question, NEXT, "The Word copy still has " + " and ".join(bits) + ".", parent=self)
        box.setInformativeText("Tracked changes go into the next draft as they are. Stationkeeper's comments are taken out of it.")
        yes = box.addButton(NEXT, QMessageBox.AcceptRole)
        box.addButton("Go Back", QMessageBox.RejectRole)
        box.exec()
        return box.clickedButton() is yes

    def make_next(self):
        if not os.path.isfile(self.copy):
            self.copy = ""
            self._say()
            return None
        if any(os.path.exists(p) for p in wordedit.lock_names(self.copy)):
            self._say("The Word copy is open in Word. Close it there first, then press the button again.")
            return None
        try:
            left = IN.left(self.copy)
            if (left["changes"] or left["comments"]) and not self.ask(left):
                return None
            v = IN.make_next(self.ws, self.page.lib, self.r["doc"], self.copy)
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self._say(f"The Word copy could not be made the next draft ({type(e).__name__}). {self.r['label']} is still the live draft.")
            return None
        if v is None:
            self._say(f"The Word copy is a file Documents already holds. {self.r['label']} is still the live draft.")
            return None
        diag.activity("draft_copy_next")
        self.filed, self.copy = v.get("label") or "the next draft", ""
        self.path = self.page.lib.path_of(v)
        self.page.refresh()
        from . import draftreader as DRD
        DRD.notice(self.host, now=True)
        self.title.setText(f"{self.filed} is the live draft now")
        self.made.hide(); self.view.hide()
        self._say()
        self.setMinimumSize(560, 0); self.resize(self.width(), self.heightForWidth(self.width()) if self.hasHeightForWidth() else self.sizeHint().height())   # 4.378.0 (D79): no empty space
        return v

    # -------------------------------------------------------------- elsewhere, and the end
    def compare(self):
        r = self.r
        k = max((e["leaf"] for e in r["edits"]), default=len(r["reads"]) - 2)
        older = r["reads"][max(k, 0)]["path"]
        self.close()
        if self.host.go("compare") is False:
            return ""
        return self.host.compare_space.show_files(older, r["path"])

    def show_folder(self):
        from .docstatus import show_in_folder
        return show_in_folder(self.page, self.page.lib.doc(self.r["doc"]))

    def done(self, code):
        if self.done_box.isChecked() and not self.filed and self.page.lib is not None and self.host.ws is self.ws:
            IN.settle(self.ws, self.page.lib.doc(self.r["doc"]) or {"id": self.r["doc"]})
            diag.activity("draft_missing_settled")
            self.page.fill()
        super().done(code)
