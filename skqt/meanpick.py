"""A term's meanings, any number of them (4.167.5).

His words, 2026-12-08: "A is my pick but it could be more than two. Rarely, but I still need to have the option to select
from already decided upon ones or pick an unused one from the database or define it new." (A: one row, the meanings
joined by "; ", as "Program Manager; Project Management".)

One window for a term on The list (row command Meanings..., or Choose meanings... on a row of Which meaning wins): every
meaning it has now, ticked; every other meaning known (the customer's lists, the customer's documents, this PC's
database), each with where it is from, not ticked; and a box to type a new one. The ticked ones, in the order shown,
become the row's meaning. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QCheckBox, QDialog, QHBoxLayout, QLineEdit, QScrollArea, QVBoxLayout, QWidget

import diag
from . import design as D

TITLE = "Meanings"
ROW = "Meanings..."


def options(s, term, current):
    """[(meaning, where it is from, ticked)]: the row's meanings first (ticked), then every other one known."""
    import acrfix as F
    import acrmeanings as MN
    out, seen = [], set()
    for m in F.meanings(current):
        if m and not m.startswith("[") and m.casefold() not in seen:
            seen.add(m.casefold()); out.append((m, "Your list", True))
    for x in MN.others(s, term, current):
        m = " ".join(str(x.get("definition", "")).split())
        if m and m.casefold() not in seen:
            seen.add(m.casefold())
            out.append((m, x.get("why") if x.get("customer") else MN.words(x.get("source", "")), False))
    return out


def joined(picked):
    return "; ".join(m for m in picked if m)


class Window(QDialog):
    def __init__(self, page, term, current, parent=None, on_done=None):
        super().__init__(parent or page)
        self.page, self.term, self.on_done = page, term, on_done
        self.setWindowTitle(f"{TITLE}: {term}")
        self.resize(620, 420)
        v = QVBoxLayout(self)
        v.addWidget(D.label(f"Tick every meaning {term} has in this effort. They go on its row in this order, joined by "
                            "\"; \"; Check the drafts takes any one of them as the spelled-out first use.", "muted"))
        sa = QScrollArea(); sa.setWidgetResizable(True)
        inner = QWidget(); self.col = QVBoxLayout(inner); self.col.addStretch(1)
        sa.setWidget(inner); v.addWidget(sa, 1)
        self.boxes = []
        for m, src, on in options(page.session, term, current):
            self.add_box(m, src, on)
        h = QHBoxLayout()
        self.new = QLineEdit(); self.new.setPlaceholderText("A new meaning")
        self.new.returnPressed.connect(self.add_new)
        h.addWidget(self.new, 1); h.addWidget(D.button("Add", "ghost", self.add_new))
        v.addLayout(h)
        b = QHBoxLayout(); b.addStretch(1)
        b.addWidget(D.button("Cancel", "ghost", self.reject))
        self.b_apply = D.button("Apply", "primary", self.apply)
        b.addWidget(self.b_apply)
        v.addLayout(b)

    def add_box(self, meaning, src, on):
        c = QCheckBox(f"{meaning}  ({src})" if src else meaning)
        c.setChecked(bool(on)); c.meaning = meaning
        self.col.insertWidget(self.col.count() - 1, c)
        self.boxes.append(c)
        return c

    def add_new(self):
        m = " ".join(self.new.text().split())
        if not m:
            return None
        for c in self.boxes:
            if c.meaning.casefold() == m.casefold():
                c.setChecked(True); self.new.clear()
                return c
        self.new.clear()
        return self.add_box(m, "New", True)

    def picked(self):
        return [c.meaning for c in self.boxes if c.isChecked()]

    def apply(self):
        if self.new.text().strip():
            self.add_new()
        got = joined(self.picked())
        if not got:
            try:
                self.page.host.toast("Tick at least one meaning, or type a new one.")
            except Exception:  # noqa: BLE001
                diag.swallowed()
            return None
        if self.on_done is not None:
            self.on_done(got)
        else:
            self.page.edit_definition(text=got, term=self.term)
        diag.activity("acronym_meanings_set", n=len(self.picked()))
        self.accept()
        return got


def open_window(page, term=None, run=True):
    term = term or (page.selected() or [None])[0]
    L = getattr(page, "L", None)
    if term is None or L is None or term not in L.rows:
        return None
    w = Window(page, term, L.rows[term].get("Definition", "") or "")
    page.meanpick = w
    if run:
        w.open()
    return w
