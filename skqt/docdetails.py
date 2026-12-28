"""Details..., on an effort document's right-click (4.338.0; step AD-2 of claude/stationkeeper-documents-hub-direction.md, call
c: "Source, short name and kind, date, tags and Draft Of sit in one Details window, efforts only"). It takes the place of
the menu's Source, Initial and kind..., Arrived as, Draft of..., More about this document... and the panel on the right.
Only the lines the document has are shown: a customer document has a short name (it starts each requirement's reference),
a kind and the release it came in; a draft has the volume it is of. Save checks everything first, then changes only what
is different. Rules only; nothing leaves the PC."""
from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QInputDialog,
                               QLineEdit, QVBoxLayout)

import diag
import docpackages as DP
import docversions as DV
import draftof as DO
from . import design as D

NEW_VOLUME = "*new"
NOT_UNDER = "(not under another document)"


class Details(QDialog):
    def __init__(self, page, d):
        super().__init__(page)
        from .doctypeui import follow, type_box
        self.page, self.lib, self.id = page, page.lib, d["id"]
        self.setWindowTitle(f"Details: {d.get('name', '')}"); self.setMinimumWidth(480)
        v = QVBoxLayout(self)
        self.form = QFormLayout(); v.addLayout(self.form)
        self._rows = []
        customer = d.get("category", "customer") == "customer"
        self.source = QComboBox()
        for words, k in (("Customer", "customer"), ("Internal", "ours")):
            self.source.addItem(words, k)
        self.was_source = "customer" if d.get("category", "customer") in DP.CUSTOMER_SIDE else "ours"
        self.source.setCurrentIndex(self.source.findData(self.was_source))
        self._row("Source", self.source)
        self.short = self.kind = self.arrived = self.date = self.draft = self.under = None
        if customer:
            now = DV.type_of(d.get("type") or DV.guess_type(d.get("name", "")))
            self.short = QLineEdit(d.get("initial") or self.lib.suggest_initial(now)); self.short.setMaxLength(8)
            self.short.setToolTip("It starts each requirement's reference, such as RFP-L-4.2.1")
            self.kind = type_box(now)
            follow(self.short, self.kind, lambda t: self.lib.suggest_initial(t) if t != d.get("type") or not d.get("initial") else d["initial"])
            self._row("Short Name", self.short); self._row("Kind", self.kind)
        rel = DP.first_release(d)
        if DP.has_groups(self.lib) and DP.of(self.lib, d) and (rel or not DP.is_amendment(d)):
            self.arrived = QComboBox()
            for k, n in DP.packages(self.lib):
                self.arrived.addItem(n, k)
            self.was_arrived = DP.of(self.lib, d)
            self.arrived.setCurrentIndex(max(0, self.arrived.findData(self.was_arrived)))
            self._row("Arrived As", self.arrived)
        when = QDate.fromString(str(rel[2]) if rel else "", "yyyy-MM-dd")
        if when.isValid():
            self.date = QDateEdit(when); self.date.setCalendarPopup(True); self.was_date = when
            self._row("Date", self.date)
        if d.get("draft"):
            self.draft = QComboBox()
            now = d.get("volume") or ""
            if not now:
                self.draft.addItem(DO.words(""), "")
            self.draft.addItem(DO.WHOLE_WORDS, DO.WHOLE)
            from .draftofask import _M
            for n in DO.options(_M(page), self.lib):
                self.draft.addItem(n, n)
            self.draft.addItem("New Volume...", NEW_VOLUME)
            self.was_draft = now
            self.draft.setCurrentIndex(max(0, self.draft.findData(now)))
            self.draft.activated.connect(lambda _i: self._new_volume())
            self._row("Draft Of", self.draft)
        others = [x for x in self.lib.docs if x["id"] != self.id] if customer and d.get("type") in DV.NUMBERED or d.get("under") else []
        if others:
            self.under = QComboBox(); self.under.addItem(NOT_UNDER, "")
            for x in others:
                self.under.addItem(x["name"], x["id"])
            self.under.setCurrentIndex(max(0, self.under.findData(d.get("under", ""))))
            self._row("Filed Under", self.under)
        self.tags = QLineEdit(", ".join(d.get("tags") or [])); self.tags.setPlaceholderText("Words to find it by, with a comma between")
        self._row("Tags", self.tags)
        self._doors(v, d)
        self.problem = D.label("", "warn"); self.problem.setWordWrap(True); self.problem.hide(); v.addWidget(self.problem)
        bb = QDialogButtonBox()
        bb.addButton("Save", QDialogButtonBox.AcceptRole); bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(lambda: self.accept() if self.save() else None); bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def _row(self, words, w):
        w.setAccessibleName(words)
        self.form.addRow(words, w); self._rows.append(words)

    def shown(self):
        return list(self._rows)

    def _doors(self, v, d):
        """What only some documents have: each closes this window and opens its own place."""
        from . import usedfor as UF
        row = QHBoxLayout()
        page, doors = self.page, []
        if self.lib.returns_of(d):
            doors.append(("Open Its Deliverable", lambda: UF.open_tile(page, d)))
        if d.get("draft") and page.host.ws is not None and __import__("incoming").row_words(page.host.ws, d):    # 4.358.0 (ID-1)
            from . import incomingwin as IW
            doors.append((IW.DOOR, lambda: IW.see(page, d["id"])))
        if d.get("type") == "Amendment":
            doors.append(("Apply Its Instructions...", page.conform))
        if DP.no_longer(d):
            doors.append(("Back in Force", lambda: __import__("skqt.docgroups", fromlist=["x"]).back_in_force(page, d["id"])))
        try:
            import ctxdocs as CX
            n = len(CX.Store(page.host.ws.root).load().of_doc(d["id"]))
        except Exception:  # noqa: BLE001
            n = 0
        if n:
            doors.append((f"See Where Its Text Went ({n})...", page.show_taken))
        for words, fn in doors:
            row.addWidget(D.button(words, "ghost", lambda fn=fn: (self.reject(), fn())))
        self.doors = [w for w, _f in doors]
        if doors:
            row.addStretch(1); v.addLayout(row)

    def _new_volume(self, name=None):
        if self.draft.currentData() != NEW_VOLUME:
            return
        if name is None:
            name, ok = QInputDialog.getText(self, "New Volume", "Name of the volume:")
            name = name if ok else ""
        name = " ".join((name or "").split())
        if name and self.draft.findData(name) < 0:
            self.draft.insertItem(self.draft.count() - 1, name, name)
        self.draft.setCurrentIndex(max(0, self.draft.findData(name or self.was_draft)))

    # ------------------------------------------------------------------ Save
    def save(self):
        """Every change at once; False with the reason shown when something cannot be kept (nothing is saved then)."""
        page, lib, d = self.page, self.lib, self.lib.doc(self.id)
        if d is None:
            return True
        ident = None
        if self.short is not None:
            ident = (DV.clean_initial(self.short.text()), self.kind.currentText())
            if ident == (d.get("initial", ""), d.get("type", "")):
                ident = None
            why = lib.check_identity(*ident, self.id) if ident else ""
            if why:
                self.problem.setText(why); self.problem.show()
                return False
        changed = False
        if self.under is not None and self.under.currentData() != d.get("under", ""):
            if not lib.set_under(self.id, self.under.currentData()):
                self.problem.setText("Not filed there: a document cannot be under itself or one of its own."); self.problem.show()
                return False
            changed = True
        tags = DV.clean_tags(self.tags.text().split(","))
        if tags != (d.get("tags") or []):
            lib.set_tags(self.id, tags); changed = True
        if self.arrived is not None and self.arrived.currentData() != self.was_arrived:
            changed = bool(DP.set_package(lib, [self.id], self.arrived.currentData())) or changed
        if self.date is not None and self.date.date() != self.was_date and DP.first_release(d):
            d["versions"][0]["arrived_on"] = self.date.date().toString("yyyy-MM-dd")
            lib.save(); changed = True
        if ident:                                          # as Customer Versions sets it: the matrix's references follow
            dp = page.host.docs_page
            dp.refresh(); dp.identity(*ident, doc_id=self.id)
            page.refresh(); d = page.lib.doc(self.id); changed = True
        if self.draft is not None and self.draft.currentData() not in (self.was_draft, NEW_VOLUME, ""):
            from . import draftofask as DOA
            DOA.change(page, d, answer=self.draft.currentData()); changed = True
        if self.source.currentData() != self.was_source:
            from . import usedfor as UF
            UF.set_source(page, self.source.currentData(), ids=[self.id]); changed = True
        if changed:
            diag.activity("document_details_saved")
            page.refresh(); page.select(self.id)
        return True


def run(page, d):
    if d is None:
        return False
    return Details(page, d).exec() == QDialog.Accepted
