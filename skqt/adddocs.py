"""Documents > Add Documents (4.173.0, step DH4 of the Documents hub; made over in 4.337.0, step AD-1 of
claude/stationkeeper-documents-hub-direction.md). Nicholas's cards of 2026-12-23: "A. Each file shows its own" (a row's Type
and Folder are always its own; with two or more files one line, Set All Files To, fills every row), "One type, with its
stage beside it", "Six types plus your own labels"; his words: a program's file "should automatically make it go to a
Program Documents folder", "Same at the top line doesn't make sense and should go".

A row: the file, its Type (the types of this effort or program; a name typed there is an own label, owntypes), its
Folder, and Details, which asks only what the type needs. A Customer Doc: its stage (Draft, Final or Amendment) with its
number, and which document here it is a version of, if any; its short name and kind are filled in without asking. A
Deliverable Draft: Draft Of (the whole response, a volume, New Volume...); with several volumes it starts on Pick a
volume and Add waits (4.193.0, DV2). A Redline, a Form to Fill In or a File to Submit: which deliverable it is the file of.
A program asks the type alone: its files go to Program Documents.

A type is never guessed from a file's name or from looking like another document (4.234.0, N3): it starts on the type the
folder gives, else No Type, which is allowed and says nothing. A type a person picks moves the row to that type's folder
unless they set the folder themselves; a folder they pick fills in the type unless they set that. A file that looks like a
document here says so and is a new document until its row is set to a version of it. The same file already added is said
and cannot be added twice. A file that is empty, locked or damaged says so and is left out unless its row says Add It
Anyway (4.313.0, G9; filecheck). A file already in the effort's folder stays where it is. A new version keeps its
document's type and starts at its document's folder; a customer document's is ready to compare after the add.

After the add, finish() puts each new document's file in its folder and sets the marks the saved role cannot carry
(draft, own_type, volume). The plan it returns is the one docintake.apply always took.

4.376.0 (steps SF-1 and SF-2 of the same page; Nicholas 2026-12-30: "select one or multiple to assign the folder and type.
Might be good with checkboxes on the lefthand side"): each file has a checkbox, one above the list checks them all, and
the line beside it sets the checked files (every file when none is checked). A folder's files are listed under its name,
whose checkbox checks them, and keep their folder. Add Files... and Add a Folder... bring in more (addplan.again). Start
an Effort shows the same table inside its own window (embedded).
Rules only (No AI); nothing leaves the PC."""
import datetime
import os
import time

from PySide6.QtCore import QEventLoop, Qt, QTimer, Signal
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QHBoxLayout, QHeaderView, QInputDialog, QSizePolicy,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import delivdoor as DD
import diag
import docfolders as F
import docintake as DI
import docpackages as DP
import docversions as DV
import draftvols as DVL
import draftof as DO
import ourcopy as OC
import owntypes as OT
import programs as PG
import typemarks as T
from . import design as D
from .addlines import WIDE, Details, Lines, Row, fill, shared
from .releasestrip import Number

COLS = ["File", "Type", "Folder", "Details", ""]
C_FILE, C_TYPE, C_FOLDER, C_ASK, C_OUT = range(len(COLS))
WHOLE, NEW_VOLUME = DO.WHOLE, "*new"              # 4.193.0 (DV2): the whole response is its own answer (it was "")
NO_TYPE = "No Type"
RETURN_IT = [("We Return It: No", "")] + [(n, k) for k, n in OC.HOWS if k]     # 4.377.0 (CD-2): on a Customer Doc


def place_words(place):
    return place.replace("/", " / ") if place else "The Effort's Folder"


def like_of(e, theirs=False):
    """The document here a new file looks like (never another file of the same add), or None. theirs: a Customer Doc, so
    never our copy of one (4.377.0)."""
    return next((d for d, sc, _how in e.get("cands") or [] if not str(d.get("id", "")).startswith("batch:") and DV.Library.band(sc)
                 and not (theirs and OC.link(d))), None)


class Pick(QComboBox):
    """A chooser that says when a person changed it (picked) and not when the window did (set_to)."""
    picked = Signal()

    def __init__(self, items, name, tip="", hint=""):
        """items: [(words, key)], or a list the rows share (addlines.shared)."""
        super().__init__()
        self.setAccessibleName(name); self.setToolTip(tip)
        self.by_hand = False                                 # the person set it: nothing else changes it
        if isinstance(items, list):
            for words, key in items:
                self.addItem(words, key)
        else:
            self.setModel(items)
        if hint:                                             # Set All Files To: it names itself and holds nothing
            self.setPlaceholderText(hint); self.setCurrentIndex(-1)
        self.activated.connect(lambda _i: self._chosen())

    def _chosen(self):
        self.by_hand = True
        self.picked.emit()

    def set_to(self, key):
        i = self.findData(key)
        if i >= 0:
            self.setCurrentIndex(i)
        return i >= 0

    def pick(self, key):
        """As a person picks it (tests, and Set All Files To)."""
        if not self.set_to(key):
            return False
        self._chosen()
        return True

    def value(self):
        return self.currentData()

    def wheelEvent(self, e):                                 # the wheel scrolls the list, never a row's answer
        e.ignore()


class TypePick(Pick):
    """The types, and a name typed in is an own label."""

    def __init__(self, lib, items):
        super().__init__(items, "Type", "What the file is. Pick a type, or type a name of your own.")
        self.lib = lib
        self.setEditable(True); self.setInsertPolicy(QComboBox.NoInsert); self.setCompleter(None)
        self.lineEdit().setMaxLength(OT.LONGEST)
        self.lineEdit().editingFinished.connect(self._typed)

    def set_to(self, key):
        if self.findData(key) < 0 and T.is_own(key):         # a folder's or a document's label that is not on the list
            self.addItem(T.name(key), key)
        ok = super().set_to(key)
        if ok:
            self.setEditText(self.itemText(self.currentIndex()))
        return ok

    def _typed(self):
        text = OT.clean(self.lineEdit().text())
        if text == self.itemText(self.currentIndex()) or not self.isEnabled():
            return
        self.pick("" if text.casefold() == NO_TYPE.casefold() else T.key_for(self.lib, text))

    def type_in(self, text):
        self.lineEdit().setText(text)
        self._typed()

    def value(self):
        return self.currentData() or ""


class AddDialog(Lines, QDialog):
    """Add Documents: a row a file, each with its own Type and Folder."""
    changed = Signal()                                       # a row, or a check, changed (Start an Effort's button counts them)

    def __init__(self, page, plan, lib, rec=None, put_in=None, volumes=(), several=False, kind=None, home="", embedded=False):
        super().__init__(page)
        if embedded:
            self.setWindowFlags(Qt.Widget)
        self.embedded, self.more = embedded, None
        self.program = T.side(lib) == "program"
        self.set_home(home)
        self.resize(900 if self.program else 1280, 560)
        self.plan, self.lib, self.rec = plan, lib, rec
        self._folders(put_in)
        self.volumes = [x for x in volumes if x and x != WHOLE]
        self.several = bool(several)
        v = QVBoxLayout(self)
        self.all_row = QWidget(); top = QHBoxLayout(self.all_row); top.setContentsMargins(0, 0, 0, 4)
        self.check_all = QCheckBox(); self.check_all.setAccessibleName("Check all files"); self.check_all.setToolTip("Check or uncheck every file")
        self.check_all.clicked.connect(lambda _c=False: self.check_rows(self.left(), len(self.checked()) < len(self.left())))
        top.addWidget(self.check_all)
        self.all_lbl = D.label("Set All Files To", "label", wrap=False); top.addWidget(self.all_lbl)
        folders = [(place_words(p), p) for p in self.places]
        self.all_typ = Pick([(NO_TYPE, "")] + [(n, k) for k, n in T.offered(lib)], "Type for every file", "Sets the checked files, or every file when none is checked", "Type")
        self.all_fol = Pick(folders, "Folder for every file", "Sets the checked files, or every file when none is checked", "Folder")
        self.all_ret = Pick([(n, k) for k, n in OC.HOWS], "We Return It for every file", "Sets the checked Customer Docs, or every one when none is checked", "We Return It")
        for b, what in ((self.all_typ, "typ"), (self.all_fol, "fol"), (self.all_ret, "ret")):
            b.setMinimumWidth(150 if b is self.all_ret else 170)
            b.setSizeAdjustPolicy(QComboBox.AdjustToContents)
            b.picked.connect(lambda b=b, what=what: self._set_all(b, what))
            top.addWidget(b)
        top.addStretch(1)
        self.all_fol.setVisible(not self.program)
        v.addWidget(self.all_row)
        self.at, self.heads = self._lines()                      # the line each file is on, and {line: a folder's files}
        self.table = QTableWidget(len(plan) + len(self.heads), len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        for c, wdt in enumerate(WIDE):
            self.table.setColumnWidth(c, wdt)
        hh = self.table.horizontalHeader(); hh.setStretchLastSection(False)
        hh.setSectionResizeMode(C_FILE if self.program else C_ASK, QHeaderView.Stretch)
        if self.program:
            self.table.setColumnHidden(C_FOLDER, True)
            self.table.setColumnWidth(C_TYPE, 230)
        v.addWidget(self.table, 1)
        self.goes = D.label(f"Saved in {PG.DOCS}.", "muted"); self.goes.setVisible(self.program); v.addWidget(self.goes)
        self.problem = D.label("", "crit"); self.problem.hide(); v.addWidget(self.problem)
        self.foot = QWidget(); foot = QHBoxLayout(self.foot); foot.setContentsMargins(0, 0, 0, 0); v.addWidget(self.foot)
        foot.addWidget(D.button("Add Files...", None, lambda: self.bring(files=True), "More files for this list"))
        foot.addWidget(D.button("Add a Folder...", None, lambda: self.bring(), "Everything in a folder and in the folders inside it"))
        self.foot.setVisible(not embedded)
        foot.addStretch(1)
        foot.addWidget(D.button("Cancel", None, self.reject))
        self.ok = D.button("Add", "primary", self.accept); self.ok.setDefault(True)
        foot.addWidget(self.ok)
        if kind in T.NAMES and put_in in (None, "") and self.place_for(kind) is not None:
            self.first = self.place_for(kind)                # DF1 (call e): a draft starts in 01_Proposal
        self.first_type = kind if kind in T.NAMES else T.gives(lib, self.first)      # 4.234.0 (N3): the folder's type, else none
        self.rows, self.held, self.short = [], 1, 0                             # what the rows add up to is worked out once, by show_all
        vols = ([(DO.PICK, None)] if self.several else []) + [("The Whole Response", WHOLE)] + [(n, n) for n in self.volumes] + [("New Volume...", NEW_VOLUME)]
        self.lists = {"typ": shared(self, [(NO_TYPE, "")] + [(n, k) for k, n in T.offered(lib)]), "fol": shared(self, folders),
                      "stage": shared(self, [("No Stage", "")] + [(n, k) for n, k in DP.STAGES]), "vol": shared(self, vols),
                      "ret": shared(self, RETURN_IT)}
        last = time.monotonic()
        for i, e in enumerate(plan):
            self._row(i, e)
            if time.monotonic() - last > 0.1:                    # 4.376.0: many files: the app goes on showing itself, clicks wait
                QApplication.processEvents(QEventLoop.ExcludeUserInputEvents); last = time.monotonic()
        self.held = 0
        self._show_heads()
        self.table.itemChanged.connect(self._checked)
        self.settle_widths = QTimer(self, singleShot=True, interval=0, timeout=lambda: (self.share(), self.fit()))
        hh.sectionResized.connect(lambda c, _was, _now: self.details_resized(c))
        self.show_all()

    def set_home(self, home):
        """The effort or program the files go to, in the title."""
        self.setWindowTitle(("Add Program Documents" if self.program else "Add Documents") + (f" to {home}" if home else ""))

    # ------------------------------------------------------------ where a file starts
    def _folders(self, put_in):
        """The folders a row can pick, and the one each file starts in, from the effort's (self.lib)."""
        self.places = [""] + F.places(self.lib)
        self.first = self._first_place(put_in)
        self.kept = [self._kept_place(e, self.first) for e in self.plan]          # the folder each file brings with it, or None
        self.places += [p for p in dict.fromkeys(self.kept) if p and p not in self.places]
        self.cust = list(F.role_places(self.lib, ("customer",)))
        self.guess = DP.guess(self.lib, [os.path.basename(e["path"]) for e in self.plan])     # the release the files' names say
        self.silent = DP.guess(self.lib, [os.path.basename(e["path"]) for e in self.plan if not DP.says_release(e["path"])])   # 4.378.0 (D42 ae)

    def move_to(self, lib, rec):
        """Start an Effort: the effort would be somewhere else. The rows stay, with its folders and where each file starts in them."""
        self.lib, self.rec = lib, rec
        self._folders(None)
        self.first_type = T.gives(lib, self.first)
        folders = [(place_words(p), p) for p in self.places]
        fill(self.lists["fol"], folders)
        self.all_fol.clear()
        for words, p in folders:
            self.all_fol.addItem(words, p)
        self.all_fol.setCurrentIndex(-1)
        with self.at_once():
            for i, w in enumerate(self.rows):
                w["typ"].lib = lib
                w["typ"].by_hand = w["fol"].by_hand = w["fol_by"] = False
                self._starts(i)

    def _first_place(self, put_in):
        """A program: Program Documents, or the folder in it that was asked for. An effort: the folder asked for (the open
        folder, a drop on a folder); else Our Documents where the effort has it, else the effort's folder (4.234.0: never
        the customer's folder because the files' names look like the customer's)."""
        if self.program:
            return put_in if put_in in self.places and str(put_in).startswith(PG.DOCS + "/") else PG.DOCS
        if put_in is not None and put_in in self.places:
            return put_in
        try:
            ours = F.rel(self.lib, DI.library_dir(self.lib, "ours", ""))
        except Exception:  # noqa: BLE001
            ours = None
        return ours if ours in self.places else ""

    def place_for(self, kind):
        """DF1 (call e): the folder a type starts in: Deliverable Draft, the folder that gives it, else the volumes' folder
        (01_Proposal); any other type, the first folder that gives it. None when no folder does."""
        got = next((p for p in self.places if p and T.gives(self.lib, p) == kind), None)
        if got is None and kind == "draft":
            got = next((p for p in F.role_places(self.lib, ("volumes",)) if p in self.places), None)
        return got

    def _set_all(self, box, what):
        key = box.value()
        with self.at_once():
            for r in self.checked() or self.left():
                w = self.rows[r]
                if w[what].isEnabled() and self.kind(r) in ("new", "version") and (what != "ret" or self.can_return(r)):
                    w[what].pick(key)
        box.setCurrentIndex(-1)

    # ------------------------------------------------------------ one row
    def _row(self, i, e):
        lib = self.lib
        it = QTableWidgetItem(os.path.basename(e["path"])); it.setFlags(it.flags() & ~Qt.ItemIsEditable); it.setToolTip(e["path"])
        line = self.at[i]
        if len(self.plan) > 1:
            it.setCheckState(Qt.Unchecked)
        else:
            it.setFlags(it.flags() & ~Qt.ItemIsUserCheckable)
        self.table.setItem(line, C_FILE, it)
        typ = TypePick(lib, self.lists["typ"])
        fol = Pick(self.lists["fol"], "Folder", "The folder the file goes to")
        what = QComboBox(); what.setAccessibleName("New document or a version")
        what.setToolTip("A version is kept with its document, and what was decided there stays")
        what.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); what.setMinimumContentsLength(16)
        what.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); what.setMinimumWidth(100); what.setMaximumWidth(340)
        ask = QWidget(); ah = Details(ask); ah.addWidget(what)
        out = D.button("Remove", "ghost", lambda _c=False, r=i: self.take_out(r), "This file is not added")
        for c, wdg in ((C_TYPE, typ), (C_FOLDER, fol), (C_ASK, ask), (C_OUT, out)):
            if wdg is not ask:                                   # a row with a second line of boxes (fit) leaves these as they are
                wdg.setMaximumHeight(self.table.verticalHeader().defaultSectionSize() - 1)
            self.table.setCellWidget(line, c, wdg)
        w = Row(lambda k, r=i: self._make(r, k), what=what, typ=typ, fol=fol, out=False, here=None, ask=ah,
                deliv_for=None, doc_for=None, as_new=None, fol_by=False)
        self.rows.append(w)
        self._fill_what(i, (e["choice"], e.get("doc")))
        self._starts(i)
        what.activated.connect(lambda _k, r=i: self.show_row(r))
        what.currentIndexChanged.connect(lambda _k, r=i: self.show_row(r))
        typ.picked.connect(lambda r=i: self._type_picked(r))
        fol.picked.connect(lambda r=i: (self.rows[r].update(fol_by=True), self._folder_picked(r)))

    def _starts(self, i):
        """The folder and type a row starts on."""
        w, e, lib = self.rows[i], self.plan[i], self.lib
        typ, fol = w["typ"], w["fol"]
        here = w["here"] = F.rel(lib, os.path.dirname(e["path"])) if DI.in_effort(lib, e["path"]) else None
        start, kind = self.first, self.first_type
        if here is not None:                                 # it stays where it is, and takes that folder's type
            start = here
            kind = T.gives(lib, here) or kind                # 4.234.0 (NR1, N3): its folder's type, never its category
        elif (e.get("back") or {}).get("place") in self.places:
            start = e["back"]["place"]; fol.by_hand = True   # 4.187.8: back to the folder it was in
        elif self.kept[i] is not None:                       # 4.376.0: it keeps its folder, whatever its type
            start = self.kept[i]; fol.by_hand = True
            kind = T.gives(lib, start) or ""
        if e["choice"] == "new" and DV.use_key(e.get("role") or "") in DD.DOOR_MARKS and not self.program:     # asked for by a deliverable (preset)
            kind = DV.use_key(e["role"]); typ.by_hand = True
        if fol.findData(start) < 0:
            fol.addItem(place_words(start), start)
        fol.set_to(start); typ.set_to(kind)

    def _make(self, r, k):
        """A box only some types ask for (addlines.Row makes it the first time it is needed): hidden until show_row shows it."""
        w, e = self.rows[r], self.plan[r]
        if k in ("stage", "num"):
            w["stage"] = Pick(self.lists["stage"], "Stage", "Where the customer's document is: a draft, the final, or an amendment")
            w["num"] = Number(); w["num"].setAccessibleName("Number")
            _part, rel, n = DP.guess(self.lib, [os.path.basename(e["path"])]) if DP.says_release(e["path"]) else self.silent
            w["stage"].set_to(rel if rel in DP.STAGE_KINDS else "")
            w.place("stage"); w.place("num")
            self._show_num(r, n)
            w["stage"].currentIndexChanged.connect(lambda _k: self._show_num(r))
        elif k == "ret":                                         # 4.377.0 (CD-2)
            w[k] = Pick(self.lists["ret"], "We Return It", "How this file goes back to the customer. The customer's own is never "
                        "changed: any answer but No and Redline It makes a copy that is ours")
            w[k].setMinimumWidth(w[k].sizeHint().width())
            w.place(k)
            w[k].picked.connect(lambda: self.show_row(r))
        elif k in ("deliv", "vol"):
            b = w[k] = QComboBox()
            b.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); b.setMinimumContentsLength(16)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); b.setMinimumWidth(100); b.setMaximumWidth(340)
            b.setAccessibleName("Deliverable" if k == "deliv" else "Draft Of")
            b.setToolTip("The deliverable this is the file of" if k == "deliv" else "The volume this draft is of")
            if k == "vol":                                       # 4.193.0 (DV2): with several volumes nothing is picked yet
                b.setModel(self.lists["vol"])
                b.activated.connect(lambda _k: self._vol_picked(r))
                b.currentIndexChanged.connect(lambda _k: self.show_top())
            w.place(k)
        elif k == "says":
            w[k] = D.label("", "muted", wrap=False)
            w.place(k)

    def _fill_what(self, r, keep=None):
        """What the file is: a new document, or a version of one here. A customer's document offers every customer
        document (an amendment is a version of what it amends); any other file, only what it looks like."""
        w, e = self.rows[r], self.plan[r]
        lib, box = self.lib, w["what"]
        back, dup = e.get("back") or {}, e.get("dup")        # back, 4.187.8: a deleted document come back
        rows = []
        if dup and not e.get("dup_how"):                     # the same file (its fingerprint): said, not asked
            rows.append((f"Already Here: {dup[0]['name']}", ("skip", None)))
        elif dup:                                            # the same words, other bytes: added only if asked
            rows.append((f"Same Text as {dup[0]['name']}", ("skip", None)))
            if dup[0].get("id"):
                rows.append((f"Version of {dup[0]['name']}", ("version", dup[0]["id"])))
        else:
            theirs = w["typ"].value() == "customer"
            like = like_of(e, theirs) if not back else None          # 4.234.0 (NR1, call b): said, never chosen
            if e.get("cannot"):                              # 4.313.0 (G9): said at the door; kept only if asked
                rows.append(("Cannot Be Read", ("skip", None)))
            rows.append(("Add It Anyway" if e.get("cannot") and not back else
                         f"Comes Back: {back['name']}" if back else
                         f"New Document (looks like {like['name']})" if like else "New Document", ("new", None)))
            rd = lib.doc(e["replace_of"]) if e.get("replace_of") else None
            if rd is not None:
                rows.append((f"Replaces the File of {rd['name']}", ("replace", rd["id"])))
            near = [d for d, sc, _how in e.get("cands") or [] if DV.Library.band(sc) or d["id"] == (keep or ("", None))[1]]
            near = [d for d in near if not (theirs and OC.link(d))]          # 4.377.0: the customer's file is no version of our copy
            if rd is not None and rd["id"] not in [d["id"] for d in near]:
                near.append(rd)
            if theirs:
                near += [d for d in lib.docs if "customer" in T.of(lib, d) and not d.get("withdrawn") and d["id"] not in [x["id"] for x in near]]
            rows += [(f"Version of {d['name']}", ("version", d["id"])) for d in near]
        if [(box.itemText(k), tuple(box.itemData(k))) for k in range(box.count())] == rows:
            return
        keep = keep or box.currentData()
        box.blockSignals(True)
        box.clear()
        for words, key in rows:
            box.addItem(words, key)
        at = next((k for k, (_n, key) in enumerate(rows) if keep and tuple(key) == tuple(keep) and not (e.get("cannot") and key[0] == "new")), 0)
        box.setCurrentIndex(at)
        box.setEnabled(len(rows) > 1)
        w["asked"] = len(rows) > 1 or bool(dup or back)
        box.blockSignals(False)

    def _type_picked(self, r):
        """The type a person picked: the row goes to that type's folder, unless its folder gives it or they set the folder."""
        w = self.rows[r]
        k = w["typ"].value()
        if T.is_own(k):                                      # every row, and the line above, can pick it from now on
            for b in [self.all_typ] + [x["typ"] for x in self.rows]:
                if b.findData(k) < 0:
                    b.addItem(T.name(k), k)
        if k and w["here"] is None and not w["fol"].by_hand and T.gives(self.lib, w["fol"].value() or "") != k:
            want = self.place_for(k)
            if want is not None and not (w["fol"].value() or "").startswith(want + "/"):   # 4.338.0: a folder in it stays
                w["fol"].set_to(want)
        self.show_row(r)

    def _folder_picked(self, r):
        """The folder a person picked fills in the type, unless they set that themselves."""
        w = self.rows[r]
        k = T.gives(self.lib, w["fol"].value() or "")
        if k and not w["typ"].by_hand and self.kind(r) == "new":
            w["typ"].set_to(k)
        self.show_row(r)

    def _show_num(self, r, n=None):
        w = self.rows[r]
        k = w["stage"].value()
        w["num"].four = k == "Amendment"
        if k in DP.NUMBERED:
            w["num"].setValue(int(n or DP.next_number(self.lib, self.part(), k)))
        w["num"].lineEdit().setText(w["num"].textFromValue(w["num"].value()))
        w["num"].setVisible(k in DP.NUMBERED and not w["stage"].isHidden())
        if not self.held:
            self.fit([r])

    def kind(self, r):
        return (self.rows[r]["what"].currentData() or ("",))[0]

    def doc_of(self, r):
        got = self.rows[r]["what"].currentData() or ("", None)
        return self.lib.doc(got[1]) if got[0] in ("version", "replace") and got[1] else None

    def type_of(self, r):
        """The row's type ("" for none). None for a new version (it keeps its document's)."""
        return self.rows[r]["typ"].value() if self.kind(r) == "new" else None

    def can_return(self, r):
        """We Return It is asked of a new Customer Doc of an effort (4.377.0)."""
        return self.rec is not None and not self.program and self.type_of(r) == "customer"

    def returns(self, r):
        """How a row's file goes back: "" (No), fill, draft, redline or submit."""
        w = self.rows[r]
        return w["ret"].value() or "" if "ret" in w and self.can_return(r) else ""

    def drafted(self, r):
        """The row makes a draft: a Deliverable Draft, or a customer's file we write from."""
        return self.kind(r) == "new" and "draft" in (self.type_of(r), self.returns(r))

    def place_of(self, r):
        """Where the row's file goes: where it already is, else its folder. None when it is not added."""
        if self.kind(r) not in ("new", "version"):
            return None
        w = self.rows[r]
        return w["here"] if w["here"] is not None else (w["fol"].value() or "")

    def is_customer(self, r):
        if self.program:
            return False
        d = self.doc_of(r)
        if d is not None:
            return d.get("category", "customer") == "customer"
        return self.type_of(r) == "customer"

    def category(self, r):
        """Whose the document is, from its type and folder: a Customer Doc is the customer's; another file in the customer's
        folder is the customer's, for reference; anything else is yours, and so is everything in a program."""
        d = self.doc_of(r)
        if d is not None:
            return d.get("category", "customer")
        if self.program:
            return "ours"
        k, place = self.type_of(r), self.place_of(r) or ""
        if k == "customer":
            return "customer"
        if k != "draft" and any(place == c or place.startswith(c + "/") for c in self.cust):
            return "bidders"
        return "ours"

    def part(self):
        """The package a stage is of: the one the files' names say, else the open solicitation."""
        part, kind, _n = self.guess
        return part if kind in DP.STAGE_KINDS else DP.solicitation(self.lib)

    def release_of(self, r):
        """(package, release) of a customer document's row, or None when it has no stage."""
        if not self.is_customer(r) or self.kind(r) not in ("new", "version"):
            return None
        w = self.rows[r]
        k = w["stage"].value()
        if not k:
            return None
        return self.part(), DP.release_name(k, w["num"].value() if k in DP.NUMBERED else None)

    def _vol_picked(self, r, name=None):
        cb = self.rows[r]["vol"]
        if cb.currentData() != NEW_VOLUME:
            return cb.currentData()
        if name is None:
            name, ok = QInputDialog.getText(self, "New Volume", "Name of the volume:")
            name = name if ok else ""
        name = " ".join((name or "").split())
        if not name:
            cb.setCurrentIndex(0)
            return cb.currentData()
        if cb.findData(name) < 0:
            cb.insertItem(cb.count() - 1, name, name)            # the rows share the list: every one can pick it from now on
        cb.setCurrentIndex(cb.findData(name))
        return name

    def _fill_deliv(self, r, mark):
        w, e = self.rows[r], self.plan[r]
        if w["deliv_for"] == mark:
            return
        cur = e.get("deliverable") if w["deliv_for"] is None else None
        sugg = DD.suggest(self.rec, e.get("name", ""), mark, (os.path.basename(e["path"]),))
        cb = w["deliv"]
        cb.clear()
        opts = DD.options(self.rec, mark)
        if sugg:
            cb.addItem(dict(opts).get(sugg, "") + "  (suggested)", sugg)
        for did, words in opts:
            if did != sugg:
                cb.addItem(words, did)
        cb.addItem("New Deliverable", DD.NEW)
        cb.setCurrentIndex(max(0, cb.findData(cur or sugg or DD.NEW)))
        w["deliv_for"] = mark

    def compare_with(self, r):
        """The version a row's new version is compared with after the add, or None when it is not compared."""
        d = self.doc_of(r)
        if self.rec is None or self.rows[r]["out"] or self.kind(r) != "version" or d is None:
            return None
        if d.get("category", "customer") != "customer" or not d.get("versions"):
            return None
        return d["versions"][-1]

    def _as_version(self, r, d):
        """A version keeps its document's type and starts at its folder; a new document again gets back what it had."""
        w = self.rows[r]
        typ, fol = w["typ"], w["fol"]
        if d is not None and w["doc_for"] != d["id"]:
            if w["as_new"] is None:
                w["as_new"] = (typ.value(), fol.value(), fol.by_hand)
            w["doc_for"] = d["id"]
            keys = T.of(self.lib, d)
            if len(keys) == 1:
                typ.set_to(keys[0])
            else:
                typ.set_to(""); typ.setEditText(", ".join(T.name(k) for k in keys) or NO_TYPE)
            typ.setToolTip(f"Kept from {d['name']}")
            if w["here"] is None:
                fol.set_to(F.place_of(self.lib, d))
        elif d is None and w["as_new"] is not None:
            k, place, by = w["as_new"]
            w["as_new"] = w["doc_for"] = None
            typ.set_to(k); fol.set_to(place); fol.by_hand = by
            typ.setToolTip("What the file is. Pick a type, or type a name of your own.")

    def show_row(self, r):
        w, e = self.rows[r], self.plan[r]
        kind, d = self.kind(r), self.doc_of(r)
        self._as_version(r, d)
        if d is None:
            self._fill_what(r)
        w["typ"].setEnabled(kind == "new")
        w["fol"].setEnabled(kind in ("new", "version") and w["here"] is None)
        w["fol"].setToolTip(f"This file is already in the {T.side(self.lib)}'s folder and stays where it is. Move To... moves it later."
                            if w["here"] is not None else "The folder the file goes to")
        k = self.type_of(r)
        new = kind == "new"
        w["what"].setVisible(w["asked"])
        staged = self.is_customer(r) and kind in ("new", "version")
        w.show("stage", staged)
        w.show("num", staged and w["stage"].value() in DP.NUMBERED)
        w.show("ret", self.can_return(r))
        mark = self.returns(r) or k
        door = new and mark in DD.DOOR_MARKS and self.rec is not None and not self.program
        if door:
            self._fill_deliv(r, mark)
        w.show("deliv", door)
        w.show("vol", self.drafted(r))                # DF1: Draft Of answers the volume, never the folder
        why = ""
        if e.get("cannot"):
            why = "Not read: " + e["cannot"] + "."
        elif self.drafted(r) and not DVL.can_draft(e["path"]):
            why = DVL.WHAT + "."
        w.show("says", bool(why))
        if "says" in w:
            w["says"].setText(why)
            w["says"].setProperty("role", "crit" if why else "muted")
            w["says"].style().unpolish(w["says"]); w["says"].style().polish(w["says"])
        if not self.held:
            self.fit([r])
        self.show_top()

    def show_all(self):
        with self.at_once():
            for r in range(len(self.rows)):
                self.show_row(r)

    def show_top(self):
        if len(self.rows) < len(self.plan) or self.held:
            return
        left = [r for r, w in enumerate(self.rows) if not w["out"]]
        self.all_row.setVisible(len(left) > 1)
        self.all_ret.setVisible(any(self.can_return(r) for r in left))
        self.show_checks()
        if self.program:                                         # a program's row asks nothing beside the type, but may say something
            self.table.setColumnHidden(C_ASK, not any(self.rows[r]["asked"] or "says" in self.rows[r] and self.rows[r]["says"].text() for r in left))
        n = sum(1 for r in left if self.kind(r) != "skip")
        self.ok.setText(f"Add {n} Document" + ("" if n == 1 else "s"))
        wait = self.unpicked()                                   # 4.193.0 (DV2): a draft with no volume yet keeps Add off
        self.ok.setEnabled(n > 0 and not wait)
        self.ok.setToolTip("Pick the volume each draft is of first." if wait else "")

    def unpicked(self):
        """The rows of new drafts whose Draft Of is not answered yet (several volumes start on Pick a volume)."""
        return [r for r, w in enumerate(self.rows) if not w["out"] and self.drafted(r)
                and w["vol"].currentData() in (None, NEW_VOLUME)]

    def take_out(self, r):
        """Remove: the file is not added. The row leaves the table."""
        self.rows[r]["out"] = True
        self.table.setRowHidden(self.at[r], True)
        self.show_top()
        return True

    # ------------------------------------------------------------ the answer
    def problems(self):
        out = DI.check(self.lib, self.result_plan())
        for r in range(len(self.rows)):
            name = os.path.basename(self.plan[r]["path"])
            if self.rows[r]["out"] or not self.drafted(r):
                continue
            if not DVL.can_draft(name):
                out.append(f"{name}: a draft is a Word file or a PowerPoint deck. Pick another "
                           + ("type for it." if self.type_of(r) == "draft" else "answer to We Return It."))
            elif r in self.unpicked():
                out.append(f"{name}: pick the volume it is a draft of.")
        return out

    def ready(self):
        """Nothing is left to fix in the rows: a problem is said over the buttons, and a name typed here is kept."""
        problems = self.problems()
        if problems:
            self.problem.setText("Before adding: " + " ".join(problems[:6]) + (" ..." if len(problems) > 6 else ""))
            self.problem.show()
            return False
        for r, w in enumerate(self.rows):                        # a name typed here is offered from now on
            if not w["out"] and T.is_own(self.type_of(r)):
                OT.add(T.side(self.lib), T.name(self.type_of(r)))
        why = OT.why()                                           # 4.378.0 (D42 z)
        if why:
            self.host.status(why)
        return True

    def accept(self):
        if self.ready():
            super().accept()

    def result_plan(self):
        """The plan docintake.apply takes, with what finish() needs after it: place, draft, own_type, volume."""
        taken = []
        for r, (e, w) in enumerate(zip(self.plan, self.rows)):
            choice, doc = w["what"].currentData()
            if w["out"]:
                choice = "skip"
            e["choice"], e["doc"] = choice, doc
            if e.get("dup_how") and choice == "version":
                e["dup"] = None
            for k in ("place", "draft", "own_type", "volume", "part_of", "arrived_as", "arrived_on", "return_it", "return_volume", "return_deliverable"):
                e.pop(k, None)
            rel = self.release_of(r) if choice in ("new", "version") else None
            if rel is not None:
                e["part_of"], e["arrived_as"], e["arrived_on"] = rel[0], rel[1], datetime.date.today().isoformat()
            e["compare"] = self.compare_with(r) is not None
            if choice == "version":
                e["place"] = self.place_of(r)
            if choice != "new":
                e.pop("deliverable", None)
                continue
            k = self.type_of(r)
            e["category"] = self.category(r)
            e["role"] = {"customer": "matrix", "": "not_needed"}.get(k, k if k in DD.DOOR_MARKS else "reference")
            e["suggested_role"] = ""                      # picked in this window, so it reads as confirmed
            e["type"] = DV.guess_type(os.path.basename(e["path"])) if k == "customer" else ""     # its kind and short name are
            e["initial"] = self.lib.suggest_initial(e["type"], taken) if k == "customer" else ""      # filled in; Details changes them
            taken.append(e["initial"])
            e["place"] = self.place_of(r)
            if T.is_own(k):
                e["own_type"] = T.name(k)
            if k == "draft":
                e["draft"] = True
                got = w["vol"].currentData()
                e["volume"] = got if got not in (None, NEW_VOLUME) else WHOLE
            how = self.returns(r)                         # 4.377.0 (CD-2): done after the add, by returnit.after_add
            if how:
                e["return_it"] = how
                got = w["vol"].currentData() if how == "draft" else None
                e["return_volume"] = got if got not in (None, NEW_VOLUME) else WHOLE
                e["return_deliverable"] = (w["deliv"].currentData() or DD.NEW) if how != "draft" else None
            if k in DD.DOOR_MARKS and self.rec is not None:
                e["deliverable"] = w["deliv"].currentData() or DD.NEW
            else:
                e.pop("deliverable", None)
        return self.plan


# ---------------------------------------------------------------------------------------------- around the window
def open_place(page):
    """The folder open in the tree, when it is one a file can go to."""
    from . import doctree as DT
    place = DT.place_of_key(getattr(page, "place_key", "") or "")
    return place if place is not None and place != F.ELSEWHERE else None


def window(page, plan):
    """The Add Documents card for this plan: a file starts at the folder files were dropped on, or the open folder."""
    put_in = page.__dict__.pop("_put_in", None)
    __import__("skqt.putback", fromlist=["x"]).mark_plan(getattr(page.host, "ws", None), plan)     # 4.187.8
    vols, many = [], False
    try:                                                  # 4.193.0 (DV2): the structure is the review's (there is no host.M)
        M = host_M(page.host)
        vols, many = DO.options(M, page.lib), DO.several(M)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    dlg = AddDialog(page, plan, page.lib, page.effort_rec(), put_in if put_in is not None else open_place(page), vols, many,
                    home=getattr(page.host, "effort_name", "") or "")
    page._put_was = put_in
    dlg.restore(page.__dict__.pop("_carry", None))               # 4.376.0: more files were picked from inside the window
    return dlg


def host_M(host):
    """The open effort's matrix (its response structure), or None."""
    R = getattr(host, "review", None)
    return getattr(R, "M", None) if R is not None else None


def finish(page, plan, made):
    """After the add, once the page has read the documents again: each new document's file goes to its folder and gets
    the marks its type needs; a new version's file goes to the folder its row said. Returns how many were touched."""
    lib = page.lib
    if isinstance(made, Exception) or not plan or lib is None:
        return 0
    n = 0
    try:
        n = settle(lib, plan)
        if n:
            page.fill_tree(); page.fill()
        __import__("skqt.returnit", fromlist=["x"]).after_add(page, plan)          # 4.377.0: our copies of what goes back
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return n


def settle(lib, plan):
    """4.193.0 (DV2): finish()'s work on the documents alone (docintake.settle; the Acronym Finder's add uses it too)."""
    return DI.settle(lib, plan)
