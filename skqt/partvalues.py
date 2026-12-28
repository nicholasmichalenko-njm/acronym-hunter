"""What a Quick Part holds beside its look (4.363.0, pick B1 and LU-4): every value it keeps, the pages it fills, the
effort types it is for and its status. These were on a second page of Quick Parts; they are on a row's right-click now.

  window(page, iid)              Every Value...: each value, changed one by one; Save, or Save as a New Version
  pages(page, ids, n)            Pages It Fills...: typed (Draw with Word counts them)
  effort_types(page, ids, ets)   the effort types a profile offers it for
  status(page, ids, key)         Draft, Approved or Retired
  words(lib, it)                 what a row says of these
  categories(page), in_category(page, rows)   the numbered categories of the tab, and one category's rows

Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QInputDialog, QHBoxLayout, QVBoxLayout

import diag
import libcats as LC
import templatelib as TL
from counted import s as _pl
from . import design as D
from .libedit import Editor

STATUS = dict(TL.STATUSES)


def _ids(ids):
    return [i[2:] if i.startswith("q:") else i for i in ids if not i.startswith("d:")]


def _again(page):
    page.lib.fresh()
    keep = page.cur
    page.fill_rows()
    page.select(keep)


# ------------------------------------------------------------------ the numbered categories
def _category(lib, pid):
    it = lib.get(pid[2:])
    return (lib.menu_of(it)[0] if it else "") or LC.NO_CATEGORY


def fill_categories(page, rows):
    """The list beside Find: the categories of this tab's Quick Parts, each with how many."""
    n = {}
    for r in rows:
        c = _category(page.lib, r["shown"])
        n[c] = n.get(c, 0) + 1
    keep = page.cat.currentData()
    page.cat.blockSignals(True); page.cat.clear(); page.cat.addItem("Every category", None)
    for c in sorted(n, key=lambda c: (c == LC.NO_CATEGORY, c.casefold())):
        page.cat.addItem(f"{c} ({n[c]})", c)
    page.cat.setCurrentIndex(max(0, page.cat.findData(keep)))
    page.cat.blockSignals(False)
    page.cat.setVisible(bool(n))


def in_category(page, rows):
    c = page.cat.currentData()
    return rows if c is None else [r for r in rows if _category(page.lib, r["shown"]) == c]


# ------------------------------------------------------------------ on the row
def words(lib, it):
    out = []
    if LC.status(it) != "approved":
        out.append(STATUS[LC.status(it)])
    if it.get("pages"):
        n = int(it["pages"])
        out.append(f"fills {n} page{_pl(n)} ({'measured' if it.get('pages_how') == 'measured' else 'typed'})")
    return " · ".join(out)


def pages(page, ids, n=None):
    ids = _ids(ids)
    if not ids:
        return False
    it = page.lib.get(ids[0])
    if n is None:
        n, ok = QInputDialog.getInt(page, "Pages It Fills", f"Pages {page.lib.base_of(it)} fills (0 takes them off):", int(it.get("pages") or 1), 0, 500)
        if not ok:
            return False
    ok = all([page.lib.set_pages(i, n or None, "typed") for i in ids])
    _again(page)
    return ok


def status(page, ids, key):
    n = LC.set_status(page.lib, _ids(ids), key)
    diag.activity("part_status", n=n)
    _again(page)
    return n


def types_after(have, states):
    """A part's effort types once the boxes are answered: True is on, False is off, None leaves it as the part had it."""
    if states.get(LC.ALL) or (states.get(LC.ALL) is None and LC.ALL in have):
        return [LC.ALL]
    return [e for e in dict.fromkeys(list(have) + list(states)) if e != LC.ALL and (e in have if states.get(e) is None else states[e])]


def answer_types(lib, ids, states):
    """Each part's effort types from the boxes' answers, all of the parts or none. Returns how many changed."""
    with lib.transaction():
        return sum(LC.set_effort_types(lib, [i], types_after(LC.effort_types(lib.get(i)), states)) for i in ids)


def effort_types(page, ids, ets=None):
    """ets: [LC.ALL] or ids (tests). Returns how many changed."""
    from .importbrowser import effort_type_names
    ids = _ids(ids)
    if not ids:
        return 0
    if ets is None:
        d = QDialog(page); d.setWindowTitle("Effort Types"); v = QVBoxLayout(d)
        v.addWidget(D.label(f"The effort types {'this Quick Part is' if len(ids) == 1 else f'these {len(ids)} Quick Parts are'} for. A profile offers "
                            "the parts for its effort type first.", "muted"))
        haves = [LC.effort_types(page.lib.get(i)) for i in ids]
        every = QCheckBox("Every effort type"); v.addWidget(every)
        boxes = {LC.ALL: every}
        for eid, nm in dict(effort_type_names(page.cfg())).items():
            boxes[eid] = QCheckBox(nm); v.addWidget(boxes[eid])
        for k, c in boxes.items():                       # filled in: some of the parts picked have it, and keep it as it is
            n = sum(k in h for h in haves)
            c.setTristate(0 < n < len(ids))
            c.setCheckState(Qt.Checked if n == len(ids) else Qt.PartiallyChecked if n else Qt.Unchecked)
        if any(c.isTristate() for c in boxes.values()):
            v.addWidget(D.label("A filled box is on for some of them. Left as it is, each part keeps its own.", "muted"))
        b = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); b.accepted.connect(d.accept); b.rejected.connect(d.reject)
        v.addWidget(b)
        if d.exec() != QDialog.Accepted:
            return 0
        states = {k: None if c.checkState() == Qt.PartiallyChecked else c.isChecked() for k, c in boxes.items()}
        n = answer_types(page.lib, ids, states)
    else:
        n = LC.set_effort_types(page.lib, ids, ets)
    _again(page)
    return n


def menu(page, m, ids):
    """The lines a row's right-click gets for Quick Parts."""
    if len(ids) == 1:
        m.addAction("Every Value...").triggered.connect(lambda: window(page, ids[0][2:]))
    m.addAction("Pages It Fills...").triggered.connect(lambda: pages(page, ids))
    m.addAction("Effort Types...").triggered.connect(lambda: effort_types(page, ids))
    sm = m.addMenu("Status")
    for k, t in TL.STATUSES:
        a = sm.addAction(t); a.setCheckable(True)
        a.setChecked(all(LC.status(page.lib.get(i)) == k for i in _ids(ids)))
        a.triggered.connect(lambda _c=False, kk=k: status(page, ids, kk))


# ------------------------------------------------------------------ every value
class ValuesWindow(QDialog):
    def __init__(self, page, iid):
        super().__init__(page)
        self.page, self.iid, self.pending = page, iid, None
        it = page.lib.get(iid)
        self.setWindowTitle(f"{page.lib.shown_name(it)}: Every Value"); self.resize(720, 620)
        v = QVBoxLayout(self)
        v.addWidget(D.label("What the app keeps of this Quick Part. Its look is changed with Change it... or Edit in Word.", "muted"))
        self.editor = Editor(self.edited, page.host.status); v.addWidget(self.editor, 1)
        self.editor.set_item(page.lib, it, dict(page.lib.values(it) or {}))
        row = QHBoxLayout(); v.addLayout(row)
        self.b_save = D.button("Save", "primary", lambda: self.save(), "Keep the changes in this version")
        self.b_new = D.button("Save as a New Version", None, lambda: self.save_version(), "Keep the changes as the next version; this one stays as it is")
        row.addStretch(1); row.addWidget(D.button("Cancel", None, self.reject)); row.addWidget(self.b_new); row.addWidget(self.b_save)
        self.b_save.setEnabled(False); self.b_new.setEnabled(False)

    def edited(self, values):
        self.pending = values
        self.b_save.setEnabled(True); self.b_new.setEnabled(True)

    def gone(self):
        """The part was taken out while this window was open: says so, and the window stays with what was typed."""
        if self.page.lib.get(self.iid) is not None:
            return False
        self.page.host.status("This Quick Part is no longer in the library. Nothing was saved.")
        return True

    def save(self):
        if self.pending is None or self.gone():
            return False
        ok = self.page.lib.update(self.iid, self.pending)
        diag.activity("library_item_edited")
        self.page.host.status(f"Saved: {self.page.lib.shown_name(self.page.lib.get(self.iid))}.")
        _again(self.page)
        self.accept()
        return ok

    def save_version(self, label=None):
        if self.pending is None or self.gone():
            return None
        if label is None:
            label, ok = QInputDialog.getText(self, "Save as a New Version", "A label for the new version (optional), for example 11 pt body:")
            if not ok:
                return None
        new, state = self.page.lib.save_version(self.iid, self.pending, label=label)
        self.page.after_change(new, "same" if state != "version" else state, "values")
        self.accept()
        return new


def window(page, iid, run=True):
    d = ValuesWindow(page, iid)
    page.values_window = d
    if run:
        d.exec()
    return d
