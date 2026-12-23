"""The bar at the top of every standards page (4.175.0, RA1 of claude/stationkeeper-the-record-and-the-app-direction.md,
sections 5b to 5e; Nicholas's card answers of 2026-12-10: "A switch on each standards page", "A line on every
standards page", "Three buttons, same on every page", "Refuse it, and the app lists misses").

  the switch    Global Standards | This effort. It names the workbook a change goes to. With an effort open a
                standards page opens on This effort; with none only Global Standards shows. The side stays while the
                person moves between standards pages and goes back to This effort when they leave them (entering).
                A save to the Global Standards is still shared at once (globalview.share_now).
  the line      "Global Standards, version 14. 3 of 4 people are on it." It opens who has it, and Use it now.
  three buttons Add..., Bring in from a Word file..., Open in Excel: each shown where the page does it
                (the page's std_actions()).
  the notices   how many cells of the workbook the app could not use (it opens the list: tab, row, column, what was
                typed, what is allowed) and how many columns of the person's own the workbook holds.

Setup of the shared folder stays in Settings. Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QFrame, QHBoxLayout, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

import diag
import effortset as ES
from . import design as D, effortsetview as EV

PAGES = frozenset(EV.STANDARDS | {"refs", "effortfmt"})   # 4.305.0 (SF-3): effortfmt, the effort's side of Formatting
SHARED_ONLY = frozenset({"refs"})                 # the team's lists: one set, no copy of an effort's own
ADD, BRING, EXCEL = "Add...", "Bring in from a Word file...", "Open in Excel"
GLOBAL, EFFORT = "Global Standards", "This effort"


def entering(host, step):
    """Before a page reads its values: leaving the standards pages puts This effort back in view and shares what was
    saved in the Global Standards. Returns True when the Global Standards left view."""
    if (step in PAGES and step != "effortfmt") or not ES.view_global(False):
        return False
    __import__("skqt.globalview", fromlist=["x"]).share_now(host)
    return True


def _effort_open(host):
    return bool(getattr(host, "effort_name", "")) and getattr(host, "ws", None) is not None and bool(ES.active())


def opens_on_effort(host):
    """4.305.0 (SF-3): Formatting in the menu opens on the effort's page: an effort is open, its role has the page, and
    the Global Standards are not in view."""
    return _effort_open(host) and not ES.viewing_global() and host.blocked("effortfmt") is None


def _program(host):
    try:
        return __import__("skqt.programsview", fromlist=["x"]).is_open(host)
    except Exception:  # noqa: BLE001
        return False


class StdBar(QFrame):
    def __init__(self, host):
        super().__init__()
        self.host, self.step, self.page = host, "", None
        self.setObjectName("stdbar")
        D.themed(self, lambda t: f"QFrame#stdbar{{background:{t['surface']};border-bottom:1px solid {t['border']};}}"
                                 f"QPushButton#stdSide{{border:1px solid {t['border_strong']};padding:4px 12px;background:{t['surface']};"
                                 f"color:{t['text']};border-radius:0;min-height:22px}}"
                                 f"QPushButton#stdSide:checked{{background:{t['accent_soft']};color:{t['accent']};font-weight:600}}"
                                 f"QPushButton#stdLink{{border:none;background:transparent;color:{t['accent']};text-align:left;padding:2px 0}}")
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["xl"], D.SPACE["s"], D.SPACE["xl"], D.SPACE["s"]); v.setSpacing(D.SPACE["s"])
        top = QHBoxLayout(); top.setSpacing(0); v.addLayout(top)
        self.b_global = QPushButton(GLOBAL); self.b_effort = QPushButton(EFFORT)
        for b, side in ((self.b_global, "shared"), (self.b_effort, "effort")):
            b.setObjectName("stdSide"); b.setCheckable(True); b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False, s=side: self.pick(s)); top.addWidget(b)
        self.b_global.setToolTip("Change the Global Standards: the foundation every effort starts from. A save is shared at once.")
        self.b_effort.setToolTip("Change this effort's own standards. The Global Standards stay as they are.")
        top.addSpacing(D.SPACE["m"])
        self.where = D.label("", "muted"); self.where.setMinimumWidth(80); top.addWidget(self.where, 1)
        self.b_version = QPushButton(""); self.b_version.setObjectName("stdLink")
        self.b_version.setToolTip("Who is on which version, and a newer version to use")
        self.b_version.clicked.connect(lambda _c=False: self.open_version()); top.addWidget(self.b_version)
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"]); v.addLayout(row)
        self.b_add = D.button(ADD, None, lambda: self.act("add"))
        self.b_bring = D.button(BRING, None, lambda: self.act("bring"), "A Word file or template is read (never changed); you tick what comes in")
        self.b_excel = D.button(EXCEL, None, lambda: self.open_excel())
        for b in (self.b_add, self.b_bring, self.b_excel):
            row.addWidget(b)
        self.b_effortfmt = D.button("What the Customer Requires", None, lambda: self.host.go("effortfmt"),   # MP1; 4.305.0 (SF-3)
                                    "The customer's formatting rules, beside what this effort uses")
        row.addWidget(self.b_effortfmt)
        row.addSpacing(D.SPACE["m"])
        self.b_refused = QPushButton(""); self.b_refused.setObjectName("stdLink")
        self.b_refused.setToolTip("The cells of the workbook the app could not use, and what each accepts. No cell is changed.")
        self.b_refused.clicked.connect(lambda _c=False: self.open_refused()); row.addWidget(self.b_refused)
        self.own = D.label("", "muted", wrap=False)
        self.own.setToolTip("Columns you added to the workbook. They are kept as you wrote them and are never sent to Word.")
        row.addWidget(self.own); row.addStretch(1)
        self.actions = {}
        self.setVisible(False)

    # ------------------------------------------------------------------ what is in view
    def side(self):
        """"shared" (the Global Standards) or "effort": the set a change on this page goes to."""
        if self.step in SHARED_ONLY or ES.viewing_global() or not _effort_open(self.host):
            return "shared"
        return "effort"

    def book(self, side=None):
        """The workbook of the side in view (its path; it may not be written yet)."""
        import teamlib as T
        h = self.host
        if (side or self.side()) == "effort":
            return T.effort_book_path(h.effort_path, h.effort_name, h.config_dir)
        with ES.as_global():
            return T.book_path(h.config_dir)

    def where_words(self):
        name = os.path.basename(self.book())
        if self.side() == "shared":
            return f"A change here goes to {name} and is shared with everyone at once."
        return f"A change here goes to {name}: {self.host.effort_name}'s own standards."

    def version_words(self):
        """The version line: the number, and how many people are on it when the shared folder is connected."""
        import globalfolder as GF
        import globalstd as GS
        cfg = self.host.config_dir
        try:
            n = GS.state(cfg)["version"]
            folder = GF.folder()
            if not n:
                return "Global Standards: this PC's own. No version yet."
            said = f"Global Standards, version {n}."
            if folder and os.path.isdir(folder):
                cur = (GF.current(folder) or {}).get("version", 0)
                rows = GF.receipts(folder, self._people())
                if rows and cur:
                    on = sum(1 for r in rows if r["version"] == cur)
                    said += f" {on} of {len(rows)} {'person is' if len(rows) == 1 else 'people are'} on it." if cur == n else \
                            f" Version {cur} is ready."
            return said
        except Exception:  # noqa: BLE001  the line is a courtesy; the page still opens
            diag.swallowed()
            return "Global Standards"

    def _people(self):
        try:
            return [n for n in self.host.authors.names() if n]
        except Exception:  # noqa: BLE001
            return []

    def refused(self):
        """The cells of the workbook in view that the last reading could not use; with a tab named by the page, that tab's."""
        import teamlib as T
        g, e = T.refused(self.host.config_dir, self.host.ws)
        rows = g if self.side() == "shared" else e
        tabs = self.actions.get("tabs")
        return [r for r in rows if not tabs or r.get("tab") in tabs], rows

    def own_columns(self):
        import bookguard as BG
        import teamlib as T
        if self.side() == "shared":
            own = T.state(self.host.config_dir).get("own_cols") or {}
        else:
            own = ((self.host.ws.get("effort_book") or {}) if self.host.ws is not None else {}).get("own_cols") or {}
        return BG.own_count(own, self.actions.get("tabs") or list(own))

    # ------------------------------------------------------------------ shown for a page
    def show_for(self, step):
        """After a page opened: the bar for it, or hidden on a page that is not a standards page."""
        page = self.host.pages.get(step) if step in PAGES else None
        if page is None or self.host.stack.currentWidget() is not page or (getattr(page, "std_hidden", None) and page.std_hidden()):
            self.step, self.page, self.actions = "", None, {}
            self.setVisible(False)
            return False
        self.step, self.page = step, page
        try:
            self.actions = dict(page.std_actions()) if hasattr(page, "std_actions") else {}
        except Exception:  # noqa: BLE001
            diag.swallowed(); self.actions = {}
        self.fill()
        self.setVisible(True)
        return True

    def fill(self):
        can_effort = _effort_open(self.host) and self.step not in SHARED_ONLY
        side = self.side()
        self.b_effort.setText(self.host.effort_name.replace("&", "&&") or EFFORT)     # 4.305.0 (SF-3): the effort's name, never This effort
        self.b_effort.setVisible(can_effort)
        self.b_global.setChecked(side == "shared"); self.b_effort.setChecked(side == "effort")
        self.where.setText(self.where_words())
        self.b_version.setText(self.version_words())
        self.b_add.setVisible(callable(self.actions.get("add")))
        self.b_add.setToolTip(self.actions.get("add_tip") or "A new one, or a copy of the one selected to change")
        self.b_bring.setVisible(callable(self.actions.get("bring")))
        self.b_effortfmt.setVisible(self.step == "prodstd" and side == "effort")   # MP1: Formatting on This effort
        tabs = self.actions.get("tabs") or ()
        self.b_excel.setVisible(bool(tabs))
        self.b_excel.setToolTip(f"Opens {os.path.basename(self.book())}. This page's rows are on its "
                                + (f"{tabs[0]} tab." if len(tabs) == 1 else ", ".join(tabs[:-1]) + f" and {tabs[-1]} tabs.") if tabs else "")
        mine, _all = self.refused()
        n = len(mine)
        self.b_refused.setText(f"{n} cell{'s' if n != 1 else ''} in the workbook could not be used" if n else "")
        self.b_refused.setVisible(bool(n))
        k = self.own_columns() if tabs else 0
        self.own.setText(f"{k} column{'s' if k != 1 else ''} of your own" if k else "")
        self.own.setVisible(bool(k))

    # ------------------------------------------------------------------ the switch
    def pick(self, side):
        """Global Standards or This effort. Returns the side now in view."""
        was = self.side()
        if side == "effort" and not (_effort_open(self.host) and self.step not in SHARED_ONLY):
            side = "shared"
        if side == "shared":
            ES.view_global(True)
        elif ES.view_global(False):
            __import__("skqt.globalview", fromlist=["x"]).share_now(self.host)     # what was saved there reaches everyone
        if self.step == "effortfmt" and side == "shared":      # 4.305.0 (SF-3): the two sides of Formatting are two pages
            self.host.go("prodstd")
            return self.side()
        if self.step == "prodstd" and side == "effort" and was == "shared" and self.host.blocked("effortfmt") is None:
            self.host.go("effortfmt")
            return self.side()
        if self.side() != was:
            if side == "shared":
                diag.activity("standards_side_shared")
            else:
                diag.activity("standards_side_effort")
            fn = getattr(self.page, "refresh", None)
            if callable(fn):
                fn()
        self.fill()
        return self.side()

    # ------------------------------------------------------------------ the three buttons
    def act(self, what):
        fn = self.actions.get(what)
        if not callable(fn):
            return None
        if what == "add":
            diag.activity("standards_add")
        else:
            diag.activity("standards_bring_in")
        got = fn()
        self.fill()
        return got

    def open_excel(self):
        """The workbook of the side in view, in Excel. One never written yet is written first."""
        import teamlib as T
        h = self.host
        p = self.book()
        try:
            if not os.path.isfile(p):
                if self.side() == "effort":
                    T.effort_tick(h.ws, h.effort_path, h.effort_name)
                else:
                    with ES.as_global():
                        T.tick(h.config_dir)
        except Exception:  # noqa: BLE001
            diag.swallowed()
        if not os.path.isfile(p):
            h.status(f"{os.path.basename(p)} is not written yet. It is written the next time the app saves the standards.")
            return ""
        diag.activity("standards_open_in_excel")
        tabs = self.actions.get("tabs") or ()
        h.status(f"Opened {os.path.basename(p)}." + (f" This page's rows are on its {tabs[0]} tab." if tabs else "")
                 + " What you save there is read when Excel closes it.")
        return __import__("skqt.teamlibview", fromlist=["x"])._open(p)

    # ------------------------------------------------------------------ the version line and the refused cells
    def open_version(self, run=True):
        """Who has which version, and Use it now. Returns the dialog."""
        from .globalpage import GlobalPage
        d = QDialog(self.host); d.setWindowTitle("Global Standards: who has it"); d.resize(760, 520)
        v = QVBoxLayout(d)
        d.page = GlobalPage(self.host)
        d.page.edit_card.setVisible(False)
        d.page.refresh()
        d.page.who_card.setVisible(not d.page.who_count.isHidden())
        v.addWidget(d.page, 1)
        row = QHBoxLayout(); row.addStretch(1); row.addWidget(D.button("Close", "ghost", d.accept)); v.addLayout(row)
        self.version_dialog = d
        if run:
            d.exec()
            self.fill()
            fn = getattr(self.page, "refresh", None)       # Use it now changed the standards under the page
            if callable(fn):
                fn()
        return d

    def open_refused(self, run=True):
        """Every cell the app could not use: tab, row, column, what was typed, what the cell accepts. Returns the dialog."""
        mine, every = self.refused()
        rows = mine + [r for r in every if r not in mine]
        d = QDialog(self.host); d.setWindowTitle("Cells the app could not use"); d.resize(900, 460)
        v = QVBoxLayout(d)
        name = os.path.basename(self.book())
        v.addWidget(D.label(f"{name}: {len(rows)} cell{'s' if len(rows) != 1 else ''} could not be used. No cell was changed. "
                            "Correct each one in Excel; the app reads the workbook again when Excel closes it."
                            + (f" The first {len(mine)} are this page's." if mine and len(mine) < len(rows) else ""), None))
        t = QTableWidget(len(rows), 5); t.setHorizontalHeaderLabels(["Tab", "Row", "Column", "What was typed", "What it accepts"])
        t.setEditTriggers(QAbstractItemView.NoEditTriggers); t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.verticalHeader().setVisible(False); t.horizontalHeader().setStretchLastSection(True)
        for i, r in enumerate(rows):
            who = f" ({r['name']})" if r.get("name") else ""
            for j, text in enumerate((r["tab"], f"{r['row']}{who}", r["column"], r["typed"], r["allowed"])):
                t.setItem(i, j, QTableWidgetItem(str(text)))
        t.resizeColumnsToContents()
        d.table = t; v.addWidget(t, 1)
        row = QHBoxLayout(); row.addWidget(D.button(EXCEL, None, lambda: self.open_excel())); row.addStretch(1)
        row.addWidget(D.button("Close", "ghost", d.accept)); v.addLayout(row)
        self.refused_dialog = d
        if run:
            d.exec()
        return d
