"""Documents > Add documents (4.173.0, step DH4 of the Documents hub; Nicholas's card answer D4 of 2026-12-10: "As
pictured, plus customer details"). One top line sets the folder (Put in) and the Type for every file; the folder fills
in the type. Part of and Arrived as show on the top line only while a file is a Customer document. Each row says what
the file is (a New document, or a new version of one here; the same file already added is said and cannot be added
twice), then its Type and Folder in words; a click on either makes it a chooser for that file alone. A row asks only
what its type needs: Initial and Kind for a new Customer document; which deliverable for To redline, Form to fill in
and File to submit; Draft of (the whole response, a volume, New volume...) for a new Draft; Compare with for a new
version of a customer document. The button says how many are added. 4.193.0 (DV2, his card V3 of 2026-12-14: "Follow the
structure"): Draft of starts on the whole response with no structure or one volume; with several (several=True) it
starts on Pick a volume and Add waits until every draft has one. The whole response is saved as its own answer
(draftof.WHOLE). kind: the top line's type to start on (the Acronym Finder hands a draft here, V1).

A file already in the effort's folder stays where it is. A new version keeps its document's type; its Folder starts
at its document's folder (a chooser when that is not Put in), and the document is from then on where its newest file is.
After the add, finish() puts each new document's file in its folder and sets the marks the saved role cannot carry
(draft, outline, template, volume). The plan it returns is the one docintake.apply always took.
4.234.0 (step NR1 of the Documents hub; his card N3 of 2026-12-18 20:08 MT, "Folder sets it, else you pick", and call
b): Type starts on No type unless the folder gives one; it is never guessed from a file's name or from looking like
another document. A file that looks like a document here says "New document, looks like a version of <name>" and is
added as a new document unless its row is set to that version. 4.312.0 (UF-1, G10): the row has the button for it, Yes,
it's a new version; it is still his to say, and not asked where the types differ (a Draft that quotes the RFP). No type adds the file with no mark, and the top line says no tool will read it, beside the Type (4.313.0, G8). A file that is
empty, locked or damaged says so here and is left out unless its row says Add it anyway (4.313.0, G9; filecheck).
Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QHBoxLayout, QHeaderView, QInputDialog, QLineEdit,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import delivdoor as DD
import diag
import docfolders as F
import docintake as DI
import docpackages as DP
import docversions as DV
import draftof as DO
import typemarks as T
from . import design as D
from . import releasestrip as RS
from .doctypeui import type_box

COLS = ["File", "This is", "Type", "Folder", "Asked for this file", ""]
C_FILE, C_WHAT, C_TYPE, C_FOLDER, C_ASK, C_OUT = range(len(COLS))
WHOLE, NEW_VOLUME = DO.WHOLE, "*new"              # 4.193.0 (DV2): the whole response is its own answer (it was "")
TOP = "Same as the top line"
NO_TYPE = "No type"
TYPE_ITEMS = [(NO_TYPE, "")] + [(n, k) for k, n in T.TYPES]   # 4.234.0 (NR1, N3): a file can be added with no type


def type_words(k):
    return T.NAMES.get(k or "", NO_TYPE)


def place_words(place):
    return place.replace("/", " / ") if place else "The effort's folder"


def like_of(e):
    """The document here a new file looks like (never another file of the same add), or None."""
    return next((d for d, sc, _how in e.get("cands") or [] if not str(d.get("id", "")).startswith("batch:") and DV.Library.band(sc)), None)


class Differs(QWidget):
    """A cell that follows the top line and reads as words; a click (or Enter) makes it a chooser for this file alone."""
    changed = Signal()

    def __init__(self, items, what):
        super().__init__()
        h = QHBoxLayout(self); h.setContentsMargins(4, 0, 4, 0); h.setSpacing(0)
        self.words = QPushButton(""); self.words.setFlat(True); self.words.setCursor(Qt.PointingHandCursor)
        self.words.setStyleSheet("text-align: left; border: none; padding: 0;")
        self.words.setToolTip(f"From the top line. Click to pick another {what} for this file only.")
        self.words.setAccessibleDescription(f"Pick another {what} for this file only")
        self.box = QComboBox()
        self.box.addItem(TOP, None)
        for n, k in items:
            self.box.addItem(n, k)
        self.box.hide()
        h.addWidget(self.words, 1); h.addWidget(self.box, 1)
        self.words.clicked.connect(self.open)
        self.box.activated.connect(lambda _i: self._picked())
        self.fixed = False

    def open(self):
        if self.fixed:
            return
        self.words.hide(); self.box.show(); self.box.setFocus()

    def _picked(self):
        if self.box.currentData() is None:
            self.follow()
        self.changed.emit()

    def follow(self):
        self.box.setCurrentIndex(0); self.box.hide(); self.words.show()

    def preset(self, key):
        """This file's own choice, set by the window (a new version starts beside its document): nothing is said."""
        i = self.box.findData(key)
        if i < 1:
            return self.follow()
        self.box.setCurrentIndex(i); self.words.hide(); self.box.show()

    def pick(self, key):
        """This file's own choice (tests, and a file whose folder gives another type)."""
        i = self.box.findData(key)
        if i < 1:
            return False
        self.box.setCurrentIndex(i); self.words.hide(); self.box.show()
        self.changed.emit()
        return True

    def value(self):
        return None if self.fixed or self.box.isHidden() else self.box.currentData()

    def differs(self):
        return self.value() is not None

    def say(self, text):
        self.words.setText(text)

    def fix(self, text, tip=""):
        """Words only: nothing to choose (a new version, a file that stays where it is)."""
        self.fixed = True
        self.follow(); self.words.setText(text); self.words.setToolTip(tip); self.words.setCursor(Qt.ArrowCursor)
        self.words.setFocusPolicy(Qt.NoFocus)

    def free(self, what):
        self.fixed = False
        self.words.setCursor(Qt.PointingHandCursor); self.words.setFocusPolicy(Qt.StrongFocus)
        self.words.setToolTip(f"From the top line. Click to pick another {what} for this file only.")


class AddDialog(QDialog):
    """Add documents: Put in and Type on the top line; a row differs only where it must."""

    def __init__(self, page, plan, lib, rec=None, put_in=None, volumes=(), several=False, kind=None):
        super().__init__(page)
        self.setWindowTitle("Add documents")
        self.resize(1240, 640)
        self.plan, self.lib, self.rec = plan, lib, rec
        self.places = [""] + F.places(lib)
        self.volumes = [x for x in volumes if x and x != WHOLE]
        self.several = bool(several)
        self.cust = list(F.role_places(lib, ("customer",)))
        v = QVBoxLayout(self)
        top = QHBoxLayout(); v.addLayout(top)
        top.addWidget(D.label("Put in", "label", wrap=False))
        self.put = QComboBox(); self.put.setAccessibleName("Put in"); self.put.setMinimumWidth(260)
        self.put.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.put.setToolTip("The folder every file goes to. A file already in the effort's folder stays where it is.")
        for p in self.places:
            self.put.addItem(place_words(p), p)
        top.addWidget(self.put)
        top.addSpacing(12)
        top.addWidget(D.label("Type", "label", wrap=False))
        self.type = QComboBox(); self.type.setAccessibleName("Type")
        self.type.setToolTip("What the files are, which decides the tool that reads them. The folder fills it in.")
        for n, k in TYPE_ITEMS:
            self.type.addItem(n, k)
        top.addWidget(self.type)
        self.no_tool = D.label("No tool will read these until you pick a type.", "", wrap=False)         # 4.313.0 (G8)
        D.themed(self.no_tool, lambda t: f"color: {t['warn']}; font-weight: 600;")
        top.addWidget(self.no_tool)
        top.addSpacing(12)
        names = [os.path.basename(e["path"]) for e in plan]
        self.strip = RS.ReleaseStrip(lib, names)               # Part of and Arrived as, for a Customer document
        self.strip.note.hide()
        top.addWidget(self.strip, 1)
        self.table = QTableWidget(len(plan), len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        for c, wdt in enumerate((220, 230, 160, 230, 300, 76)):
            self.table.setColumnWidth(c, wdt)
        hh = self.table.horizontalHeader(); hh.setStretchLastSection(False); hh.setSectionResizeMode(C_ASK, QHeaderView.Stretch)
        v.addWidget(self.table, 1)
        self.problem = D.label("", "crit"); self.problem.hide(); v.addWidget(self.problem)
        foot = QHBoxLayout(); v.addLayout(foot)
        foot.addStretch(1)
        foot.addWidget(D.button("Cancel", None, self.reject))
        self.ok = D.button("Add", "primary", self.accept); self.ok.setDefault(True)
        foot.addWidget(self.ok)
        self.rows = []
        first = self._first_place(put_in)
        if kind in T.NAMES and put_in in (None, "") and self.place_for(kind) is not None:
            first = self.place_for(kind)                    # DF1 (call e): a Draft starts in 01_Proposal
        self.put.setCurrentIndex(max(0, self.put.findData(first)))
        self.type.setCurrentIndex(max(0, self.type.findData(kind if kind in T.NAMES else self._first_type(first))))
        for i, e in enumerate(plan):
            self._row(i, e)
        self.put.currentIndexChanged.connect(lambda _i: self._put_changed())
        self.type.currentIndexChanged.connect(lambda _i: self._type_changed())
        self.show_all()

    # ------------------------------------------------------------ the top line
    def _first_place(self, put_in):
        """The folder asked for (the open folder, a drop on a folder); else Our Documents where the effort has it, else the
        effort's folder (4.234.0: never the customer's folder because the files' names look like the customer's)."""
        if put_in is not None and put_in in self.places:
            return put_in
        try:
            ours = F.rel(self.lib, DI.library_dir(self.lib, "ours", ""))
        except Exception:  # noqa: BLE001
            ours = None
        return ours if ours in self.places else ""

    def _first_type(self, place):
        return T.gives(self.lib, place)                     # 4.234.0 (NR1, N3): the folder's type, else No type

    def place_for(self, kind):
        """DF1 (call e): the folder a type starts in: Draft, the folder that gives Draft, else the volumes' folder
        (01_Proposal); any other type, the first folder that gives it. None when no folder does."""
        got = next((p for p in self.places if p and T.gives(self.lib, p) == kind), None)
        if got is None and kind == "draft":
            got = next((p for p in F.role_places(self.lib, ("volumes",)) if p in self.places), None)
        return got

    def _type_changed(self):
        """The Type picked: Put in moves to that type's folder, unless the folder already gives it."""
        k = self.type.currentData()
        here = self.put.currentData() or ""
        want = self.place_for(k) if k and T.gives(self.lib, here) != k else None    # No type moves nothing
        if want is not None and want != here:
            self.put.blockSignals(True)
            self.put.setCurrentIndex(max(0, self.put.findData(want)))
            self.put.blockSignals(False)
        self.show_all()

    def _put_changed(self):
        k = T.gives(self.lib, self.put.currentData() or "")
        if k:                                               # the folder fills in the type
            self.type.setCurrentIndex(max(0, self.type.findData(k)))
        self.show_all()

    def strip_wanted(self):
        return self.rec is not None and any(self.kind(r) in ("new", "version") and self.is_customer(r) and not w["out"]
                                            for r, w in enumerate(self.rows))

    # ------------------------------------------------------------ one row
    def _row(self, i, e):
        lib = self.lib
        it = QTableWidgetItem(os.path.basename(e["path"])); it.setFlags(it.flags() & ~Qt.ItemIsEditable); it.setToolTip(e["path"])
        self.table.setItem(i, C_FILE, it)
        what = QComboBox()
        if e.get("dup") and not e.get("dup_how"):        # the same file (its fingerprint): said, not asked
            what.addItem(f"Already here: {e['dup'][0]['name']}", ("skip", None))
            what.setEnabled(False)
            what.setToolTip("This very file is already in Documents. It is not added again.")
        elif e.get("dup"):                               # the same words, other bytes: added only if asked
            what.addItem(f"Same text as {e['dup'][0]['name']}, already here", ("skip", None))
            if e["dup"][0].get("id"):
                what.addItem(f"New version of {e['dup'][0]['name']}", ("version", e["dup"][0]["id"]))
        else:
            back = e.get("back") or {}                       # 4.187.8: a deleted document come back
            like = like_of(e) if not back else None          # 4.234.0 (NR1, call b): said, never chosen
            if e.get("cannot"):                              # 4.313.0 (G9): said at the door; kept only if asked
                what.addItem("Cannot be read", ("skip", None))
            what.addItem("Add it anyway, to keep the file" if e.get("cannot") and not back else
                         f"Comes back: {back['name']}, with what was decided" if back else
                         f"New document, looks like a version of {like['name']}" if like else
                         "New document", ("new", None))
            if e.get("replace_of"):
                rd = lib.doc(e["replace_of"])
                if rd is not None:
                    what.addItem(f"Replaces the file of {rd['name']} (edited)", ("replace", rd["id"]))
            for d, _sc, how in e.get("cands", [])[:6]:
                what.addItem(f"New version of {d['name']}  ({how})", ("version", d["id"]))
            if e["choice"] in ("version", "replace") and e.get("doc") and not e.get("cannot"):
                what.setCurrentIndex(max(0, next((k for k in range(what.count()) if what.itemData(k) == (e["choice"], e["doc"])), 0)))
        typ = Differs(TYPE_ITEMS, "type")
        fol = Differs([(place_words(p), p) for p in self.places], "folder")
        ini = QLineEdit(e.get("initial", "")); ini.setMaxLength(6); ini.setFixedWidth(64); ini.setPlaceholderText("Initial")
        ini.setAccessibleName("Initial"); ini.setToolTip("Starts each requirement's reference (RFP-L-4.2.1)")
        ini.setProperty("sk_typed", False)
        ini.textEdited.connect(lambda t, w=ini: w.setProperty("sk_typed", bool(t.strip())))
        ty = type_box(e.get("type", "")); ty.setAccessibleName("Kind"); ty.setToolTip("The customer's kind of document")
        deliv = QComboBox(); deliv.setAccessibleName("Deliverable"); deliv.setToolTip("The deliverable this is the file of")
        vol = QComboBox(); vol.setAccessibleName("Draft of"); vol.setToolTip("The volume this draft is of")
        vol.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        if self.several:                                         # 4.193.0 (DV2): several volumes, so nothing is picked yet
            vol.addItem(DO.PICK, None)
        vol.addItem("Draft of: the whole response", WHOLE)
        for n in self.volumes:
            vol.addItem("Draft of: " + n, n)
        vol.addItem("New volume...", NEW_VOLUME)
        cmp = QCheckBox(""); cmp.setChecked(True)
        says = D.label("", "muted", wrap=False)
        ask = QWidget(); ah = QHBoxLayout(ask); ah.setContentsMargins(4, 0, 4, 0); ah.setSpacing(6)
        yes = D.button("Yes, it's a new version", None, lambda _c=False, r=i: self.is_version(r))    # 4.312.0 (G10)
        for wdg in (yes, ini, ty, deliv, vol, cmp, says):
            ah.addWidget(wdg)
        ah.addStretch(1)
        out = D.button("Remove", "ghost", lambda _c=False, r=i: self.take_out(r), "This file is not added")
        for c, wdg in ((C_WHAT, what), (C_TYPE, typ), (C_FOLDER, fol), (C_ASK, ask), (C_OUT, out)):
            self.table.setCellWidget(i, c, wdg)
        here = F.rel(lib, os.path.dirname(e["path"])) if DI.in_effort(lib, e["path"]) else None
        row = {"what": what, "typ": typ, "fol": fol, "ini": ini, "ty": ty, "deliv": deliv, "vol": vol, "cmp": cmp, "says": says, "yes": yes,
               "out": False, "here": here, "deliv_for": None, "fol_for": None}
        self.rows.append(row)
        if here is None and (e.get("back") or {}).get("place") in self.places:
            fol.preset(e["back"]["place"])                   # 4.187.8: back to the folder it was in
        if here is not None and e["choice"] == "new":        # it stays where it is, and takes that folder's type
            k = T.gives(lib, here)                           # 4.234.0 (NR1, N3): its folder's type, never its category
            if k and k != self.type.currentData():
                typ.pick(k)
        elif e["choice"] == "new" and DV.use_key(e.get("role") or "") in DD.DOOR_MARKS:     # asked for by a deliverable (preset)
            typ.pick(DV.use_key(e["role"]))
        what.currentIndexChanged.connect(lambda _k, r=i: self._what_changed(r))
        typ.changed.connect(lambda r=i: self.show_row(r))
        fol.changed.connect(lambda r=i: self.show_row(r))
        ty.currentTextChanged.connect(lambda _t, r=i: self._kind_changed(r))
        vol.activated.connect(lambda _k, r=i: self._vol_picked(r))
        vol.currentIndexChanged.connect(lambda _k: self.show_top())

    def _what_changed(self, r):
        w = self.rows[r]
        w["fol_for"] = None                                  # another document: the folder starts over
        if w["here"] is None:
            w["fol"].fixed = False; w["fol"].follow()
        self.show_row(r)

    def like(self, r):
        """The document the row may be a new version of: it looks like it, and the row's type does not say otherwise."""
        w, e = self.rows[r], self.plan[r]
        if w["out"] or self.kind(r) != "new" or e.get("dup") or e.get("back"):
            return None
        d, k = like_of(e), self.type_of(r)
        return d if d is not None and (not k or k in T.of(self.lib, d)) else None

    def is_version(self, r):
        d = self.like(r)
        cb = self.rows[r]["what"]
        at = next((k for k in range(cb.count()) if d is not None and tuple(cb.itemData(k)) == ("version", d["id"])), -1)
        if at >= 0:
            cb.setCurrentIndex(at)
            cb.setFocus()                  # the button went: the row's own chooser takes it back
        return at >= 0

    def kind(self, r):
        return (self.rows[r]["what"].currentData() or ("",))[0]

    def doc_of(self, r):
        got = self.rows[r]["what"].currentData() or ("", None)
        return self.lib.doc(got[1]) if got[0] in ("version", "replace") and got[1] else None

    def type_of(self, r):
        """The row's type: its own, else the top line's. None for a new version (it keeps its document's)."""
        if self.kind(r) != "new":
            return None
        v = self.rows[r]["typ"].value()
        return v if v is not None else (self.type.currentData() or "")

    def place_of(self, r):
        """Where the row's file goes: where it already is, its own folder, else Put in. None when it is not added."""
        w = self.rows[r]
        if self.kind(r) not in ("new", "version"):
            return None
        if w["here"] is not None:
            return w["here"]
        v = w["fol"].value()
        return v if v is not None else (self.put.currentData() or "")

    def is_customer(self, r):
        d = self.doc_of(r)
        if d is not None:
            return d.get("category", "customer") == "customer"
        return self.type_of(r) == "customer"

    def category(self, r):
        """Whose the document is, from its type and folder: a Customer document is the customer's; another file in the
        customer's folder is the customer's, for reference; anything else is yours."""
        d = self.doc_of(r)
        if d is not None:
            return d.get("category", "customer")
        k, place = self.type_of(r), self.place_of(r) or ""
        if k == "customer":
            return "customer"
        if k != "draft" and any(place == c or place.startswith(c + "/") for c in self.cust):
            return "bidders"
        return "ours"

    def _kind_changed(self, r):
        w = self.rows[r]
        if not w["ini"].property("sk_typed"):
            taken = [x["ini"].text().strip() for k, x in enumerate(self.rows) if k != r]
            w["ini"].setText(self.lib.suggest_initial(w["ty"].currentText(), taken))

    def _vol_picked(self, r, name=None):
        cb = self.rows[r]["vol"]
        if cb.currentData() != NEW_VOLUME:
            return cb.currentData()
        if name is None:
            name, ok = QInputDialog.getText(self, "New volume", "Name of the volume:")
            name = name if ok else ""
        name = " ".join((name or "").split())
        if not name:
            cb.setCurrentIndex(0)
            return cb.currentData()
        if cb.findData(name) < 0:
            for w in self.rows:                                  # every row can pick it from now on
                w["vol"].insertItem(w["vol"].count() - 1, "Draft of: " + name, name)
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
        cb.addItem("New deliverable", DD.NEW)
        cb.setCurrentIndex(max(0, cb.findData(cur or sugg or DD.NEW)))
        w["deliv_for"] = mark

    def compare_with(self, r):
        """The version a row's new version is compared with after the add, or None when it is not compared."""
        w = self.rows[r]
        d = self.doc_of(r)
        if self.rec is None or w["out"] or self.kind(r) != "version" or d is None:
            return None
        if d.get("category", "customer") != "customer" or not d.get("versions"):
            return None
        return d["versions"][-1]

    def show_row(self, r):
        w, e = self.rows[r], self.plan[r]
        kind, d = self.kind(r), self.doc_of(r)
        typ, fol = w["typ"], w["fol"]
        if kind == "new":
            typ.free("type"); typ.say(type_words(self.type.currentData()))
            if w["here"] is not None:
                fol.fix(place_words(w["here"]), "This file is already in the effort's folder and stays where it is. Move to... moves it later.")
            else:
                fol.free("folder"); fol.say(place_words(self.put.currentData() or ""))
        elif d is not None and kind == "version":
            typ.fix(", ".join(T.NAMES[k] for k in T.of(self.lib, d)) or "No type", f"Kept from {d['name']}")
            if w["here"] is not None:
                fol.fix(place_words(w["here"]), "This file is already in the effort's folder and stays where it is.")
            else:
                fol.free("folder"); fol.say(place_words(self.put.currentData() or ""))
                if w["fol_for"] != d["id"]:                  # it starts beside its document
                    w["fol_for"] = d["id"]
                    where = F.place_of(self.lib, d)
                    fol.preset(where) if where != (self.put.currentData() or "") else fol.follow()
        else:
            typ.fix(""); fol.fix("")
        k = self.type_of(r)
        new = kind == "new" and not w["out"]
        like = self.like(r)                                      # 4.312.0 (G10)
        w["yes"].setVisible(like is not None)
        w["yes"].setToolTip(f"It is added as the next version of {like['name']}, and what was decided there is kept" if like else "")
        w["ini"].setVisible(new and k == "customer"); w["ty"].setVisible(new and k == "customer")
        if new and k == "customer" and not w["ini"].text().strip():
            self._kind_changed(r)
        door = new and k in DD.DOOR_MARKS and self.rec is not None
        if door:
            self._fill_deliv(r, k)
        w["deliv"].setVisible(door)
        w["vol"].setVisible(new and k == "draft")                # DF1: Draft of answers the volume, never the folder
        cv = self.compare_with(r)
        w["cmp"].setVisible(cv is not None)
        if cv is not None:
            w["cmp"].setText("Compare with " + (cv.get("label") or cv.get("file", "the version before")))
            w["cmp"].setToolTip("After the add, see in What changed what this version changed")
        why = ""
        if e.get("cannot"):
            why = "Not read: " + e["cannot"] + "."
        elif new and k == "draft" and not e["path"].lower().endswith(".docx"):
            why = "A draft is a Word file."
        elif kind == "version" and d is not None and d.get("initial"):
            why = f"{d['initial']}, kept"
        elif new and typ.value() == "":                          # 4.313.0 (G8): this file's own No type
            why = "No tool will read it."
        w["says"].setText(why); w["says"].setVisible(bool(why))
        w["says"].setProperty("role", "crit" if why.startswith(("A draft", "Not read")) else "muted")
        w["says"].style().unpolish(w["says"]); w["says"].style().polish(w["says"])
        self.show_top()

    def show_all(self):
        for r in range(len(self.rows)):
            self.show_row(r)
        self.show_top()

    def show_top(self):
        if len(self.rows) < len(self.plan):
            return
        self.strip.setVisible(self.strip_wanted())
        self.no_tool.setVisible(not self.type.currentData() and any(self.type_of(r) == "" and not w["typ"].differs() and not w["out"]
                                                                    for r, w in enumerate(self.rows)))
        n = sum(1 for r, w in enumerate(self.rows) if not w["out"] and self.kind(r) != "skip")
        self.ok.setText(f"Add {n} document" + ("" if n == 1 else "s"))
        wait = self.unpicked()                                   # 4.193.0 (DV2): a draft with no volume yet keeps Add off
        self.ok.setEnabled(n > 0 and not wait)
        self.ok.setToolTip("Pick the volume each draft is of first." if wait else "")

    def unpicked(self):
        """The rows of new drafts whose Draft of is not answered yet (several volumes start on Pick a volume)."""
        return [r for r, w in enumerate(self.rows) if not w["out"] and self.kind(r) == "new" and self.type_of(r) == "draft"
                and w["vol"].currentData() in (None, NEW_VOLUME)]

    def take_out(self, r):
        """Remove: the file is not added. The row leaves the table."""
        self.rows[r]["out"] = True
        self.table.setRowHidden(r, True)
        self.show_top()
        return True

    # ------------------------------------------------------------ the answer
    def problems(self):
        out = [p.replace("pick its type.", "pick its kind.") for p in DI.check(self.lib, self.result_plan())]
        for r, (e, w) in enumerate(zip(self.plan, self.rows)):
            if not w["out"] and self.kind(r) == "new" and self.type_of(r) == "draft" and not e["path"].lower().endswith(".docx"):
                out.append(f"{os.path.basename(e['path'])}: a draft is a Word file. Pick another type for it.")
            elif not w["out"] and self.kind(r) == "new" and self.type_of(r) == "draft" and w["vol"].currentData() in (None, NEW_VOLUME):
                out.append(f"{os.path.basename(e['path'])}: pick the volume it is a draft of.")
        return out

    def accept(self):
        problems = self.problems()
        if problems:
            self.problem.setText("Before adding: " + " ".join(problems[:6]) + (" ..." if len(problems) > 6 else ""))
            self.problem.show()
            return
        if self.strip.pending and self.strip_wanted():        # a package named here is kept with Documents
            self.strip.keep_packages()
            self.lib.save()
        super().accept()

    def result_plan(self):
        """The plan docintake.apply takes, with what finish() needs after it: place, draft, outline, template, volume."""
        for r, (e, w) in enumerate(zip(self.plan, self.rows)):
            choice, doc = w["what"].currentData()
            if w["out"]:
                choice = "skip"
            e["choice"], e["doc"] = choice, doc
            if e.get("dup_how") and choice == "version":
                e["dup"] = None
            for k in ("place", "draft", "outline", "template", "volume", "part_of", "arrived_as", "arrived_on"):
                e.pop(k, None)
            if choice == "version":
                e["place"] = self.place_of(r)
                e["compare"] = self.compare_with(r) is not None and w["cmp"].isChecked()
                if self.strip_wanted() and self.is_customer(r):
                    e["part_of"], e["arrived_as"], e["arrived_on"] = self.strip.part_name(), self.strip.release(), self.strip.day()
                e.pop("deliverable", None)
                continue
            e["compare"] = False
            if choice != "new":
                e.pop("deliverable", None)
                continue
            k = self.type_of(r)
            e["category"] = self.category(r)
            e["role"] = {"customer": "matrix", "": "not_needed"}.get(k, k if k in DD.DOOR_MARKS else "reference")
            e["suggested_role"] = ""                      # picked in this window, so it reads as confirmed
            e["initial"] = DV.clean_initial(w["ini"].text()) if k == "customer" else ""
            e["type"] = w["ty"].currentText() if k == "customer" else ""
            e["place"] = self.place_of(r)
            if k in ("draft", "outline", "template"):
                e[k] = True
            if k == "draft":
                got = w["vol"].currentData()
                e["volume"] = got if got not in (None, NEW_VOLUME) else WHOLE
            if k == "customer" and self.strip_wanted():
                e["part_of"], e["arrived_as"], e["arrived_on"] = self.strip.part_name(), self.strip.release(), self.strip.day()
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
    """The Add documents window for this plan: Put in starts at the folder files were dropped on, or the open folder."""
    put_in = page.__dict__.pop("_put_in", None)
    __import__("skqt.putback", fromlist=["x"]).mark_plan(getattr(page.host, "ws", None), plan)     # 4.187.8
    vols, many = [], False
    try:                                                  # 4.193.0 (DV2): the structure is the review's (there is no host.M)
        M = host_M(page.host)
        vols, many = DO.options(M, page.lib), DO.several(M)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return AddDialog(page, plan, page.lib, page.effort_rec(), put_in if put_in is not None else open_place(page), vols, many)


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
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return n


def settle(lib, plan):
    """4.193.0 (DV2): finish()'s work on the documents alone (docintake.settle; the Acronym Finder's add uses it too)."""
    return DI.settle(lib, plan)
