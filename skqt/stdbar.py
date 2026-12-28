"""The bar at the top of every page of a template set, of Rules and of Words and Terms (4.175.0, RA1 of
claude/stationkeeper-the-record-and-the-app-direction.md, 5b to 5e; 4.333.0, TS-2 of
claude/stationkeeper-template-sets-direction.md: the switch Global Standards | This effort is gone, because the menu's
pages are the effort's own and a Global set is opened from Template Sets).

  an effort's page      "Starts from the Global set Efforts", a link to that set; the workbook a change goes to.
  a Global set's page   All Sets, and Styles, Formatting and Quick Parts as tabs; the workbook, and the version line:
                        who has it, and Use it now. A save is shared at once (globalview.share_now).
  Rules                 the effort's, and one link to the rules for every effort and program.
  the buttons           Add..., Bring in from a Word file..., Open in Excel: each shown where the page does it
                        (the page's std_actions()).
  the template line     the set's Word template: made or not, still what the set says or not, Make (settplview)
  the notices           how many cells of the workbook the app could not use (it opens the list: tab, row, column, what
                        was typed, what is allowed) and how many columns of the person's own the workbook holds.

4.364.0 (item 282, his pick "I6 One More menu per page"): a page's own bar (Rename..., More) joins the three buttons here,
so Styles, Formatting, Quick Parts and Templates have one bar with one More, which also holds the template line's two
entries (settplview). While such a page is empty, its middle offers the way in and the bar does not offer it again.

Setup of the shared folder stays in Settings. Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QFrame, QHBoxLayout, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

import diag
import effortset as ES
from . import design as D, effortsetview as EV, setplace as SP

PAGES = frozenset(EV.STANDARDS | {"refs", "effortfmt"} | set(SP.PART_OF))
SHARED_ONLY = frozenset({"refs"})                 # the team's lists: one set, no copy of an effort's own
ADD, BRING, EXCEL = "Add...", "Bring in from a Word file...", "Open in Excel"
ALL = "All Sets"
JOINED = frozenset({"styles", "effortfmt", "designs", "templates"})      # the pages whose own bar is in this one
EMPTY_HAS = {"styles": "bring", "designs": "bring", "templates": "add"}  # what the middle of the page offers while it is empty


def again(page):
    """A page whose list was just filled: the bar over it looks again (a page can also stand alone, with no bar)."""
    bar = getattr(page.host, "std_bar", None)
    if bar is not None:
        bar.again(page)


def entering(host, step):
    """Before a page reads its values: leaving the standards pages puts the effort's own set back in view and shares what
    was saved in the Global one. Returns True when a Global set left view."""
    left = False if step in PAGES else SP.leave(host)
    SP.opening(host, step)
    return left


class StdBar(QFrame):
    def __init__(self, host):
        super().__init__()
        self.host, self.step, self.page = host, "", None
        self.setObjectName("stdbar")
        D.themed(self, lambda t: f"QFrame#stdbar{{background:{t['surface']};border-bottom:1px solid {t['border']};}}"
                                 f"QPushButton#stdSide{{border:1px solid {t['border_strong']};padding:4px 12px;background:{t['surface']};"
                                 f"color:{t['text']};border-radius:0;min-height:22px}}"
                                 f"QPushButton#stdSide:checked{{background:{t['accent_soft']};color:{t['accent']};font-weight:600}}"
                                 f"QPushButton#stdLink{{border:none;background:transparent;color:{t['accent']};text-align:left;padding:2px 0;margin-right:12px}}")
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["xl"], D.SPACE["s"], D.SPACE["xl"], D.SPACE["s"]); v.setSpacing(D.SPACE["s"])
        top = QHBoxLayout(); top.setSpacing(0); v.addLayout(top)
        self.b_all = self._link(ALL, lambda: self.host.go("tplsets"), "Every template set"); top.addWidget(self.b_all)
        self.tabs = {}
        for k, t in SP.KINDS:                                    # a Global set's three pages
            b = QPushButton(t); b.setObjectName("stdSide"); b.setCheckable(True); b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False, k=k: self.open_tab(k)); top.addWidget(b); self.tabs[k] = b
        self.b_from = self._link("", lambda: self.open_from(), "Open the Global set. A change there does not change this effort by itself.")
        top.addWidget(self.b_from)
        self.b_rules = self._link("", lambda: self.pick("effort" if self.side() == "shared" else "shared"), "")
        top.addWidget(self.b_rules)
        top.addSpacing(D.SPACE["m"])
        self.where = D.label("", "muted"); self.where.setMinimumWidth(80); top.addWidget(self.where, 1)
        self.b_version = QPushButton(""); self.b_version.setObjectName("stdLink")
        self.b_version.setToolTip("Who is on which version, and a newer version to use")
        self.b_version.clicked.connect(lambda _c=False: self.open_version()); top.addWidget(self.b_version)
        from .adaptive import FlowLayout
        row = self.row = FlowLayout(spacing=D.SPACE["s"]); v.addLayout(row)      # 4.364.0: wraps in a narrow window
        self.b_add = D.button(ADD, None, lambda: self.act("add"))
        self.b_bring = D.button(BRING, None, lambda: self.act("bring"), "A Word file or template is read (never changed); you tick what comes in")
        self.b_excel = D.button(EXCEL, None, lambda: self.open_excel())
        for b in (self.b_add, self.b_bring, self.b_excel):
            row.addWidget(b)
        self.b_back = D.button("Back to Formatting", None, lambda: self.host.go("setfmt" if SP.in_set(self.host) else "effortfmt"),
                               "The page this one is part of")
        self.b_layout = D.button("Page Layout", None, lambda: self.host.go("formatstd"),
                                 "Page setups, page numbers, headers and footers, sections, the contents, lists, tables and captions")
        self.b_nums = D.button("Page Numbers", None, lambda: self.host.go("pagenums"),
                               "What each part of the volume reads at the foot of its pages, and a draft checked against it")
        self.b_every = D.button("Every Setting", None, lambda: self.host.go("prodstd"), "The full editor on this set: every value, table and part")
        row.addWidget(self.b_back); row.addWidget(self.b_every); row.addWidget(self.b_layout); row.addWidget(self.b_nums)
        self.b_refused = QPushButton(""); self.b_refused.setObjectName("stdLink")
        self.b_refused.setToolTip("The cells of the workbook the app could not use, and what each accepts. No cell is changed.")
        self.b_refused.clicked.connect(lambda _c=False: self.open_refused()); row.addWidget(self.b_refused)
        self.own = D.label("", "muted", wrap=False)
        self.own.setToolTip("Columns you added to the workbook. They are kept as you wrote them and are never sent to Word.")
        row.addWidget(self.own)
        self.tpl = __import__("skqt.settplview", fromlist=["x"]).TemplateLine(host); v.addWidget(self.tpl)     # 4.335.0 (TS-4)
        self.actions = {}
        self.joined = {}                                          # {step: the page's own bar, now in this row}
        self._middle = ""
        self.setVisible(False)

    def _link(self, text, fn, tip):
        b = QPushButton(text); b.setObjectName("stdLink"); b.setCursor(Qt.PointingHandCursor); b.setToolTip(tip)
        b.clicked.connect(lambda _c=False: fn())
        return b

    # ------------------------------------------------------------------ what is in view
    def side(self):
        """"shared" (a Global set) or "effort": the set a change on this page goes to."""
        if self.step in SHARED_ONLY or ES.viewing_global() or not SP.effort_open(self.host):
            return "shared"
        return "effort"

    def book(self, side=None):
        """The workbook of the side in view (its path; it may not be written yet)."""
        import teamlib as T
        h = self.host
        if (side or self.side()) == "effort":
            return T.effort_book_path(h.effort_path, h.effort_name, h.config_dir)
        with ES.as_set(ES.set_here()):
            return T.book_path(h.config_dir)

    def where_words(self):
        if self.step in SHARED_ONLY:                              # 4.336.0: each list there says its own file
            return "One set for every effort and program. A change here reaches all of them."
        name = os.path.basename(self.book())
        if self.side() == "shared":
            return f"A change here goes to {name} and to everyone."
        return f"A change here goes to {name}."

    def version_words(self):
        """The version line: the number, and how many people are on it when the shared folder is connected."""
        import globalfolder as GF
        import globalstd as GS
        cfg = self.host.config_dir
        try:
            n = GS.state(cfg)["version"]
            folder = GF.folder()
            if not n:
                return "Global: this PC's own. No version yet."
            said = f"Global version {n}."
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
            return "Global"

    def _people(self):
        try:
            return [n for n in self.host.authors.names() if n]
        except Exception:  # noqa: BLE001
            return []

    def refused(self):
        """The cells of the workbook in view that the last reading could not use; with a tab named by the page, that tab's."""
        import teamlib as T
        with ES.as_set(ES.set_here()):
            g, e = T.refused(self.host.config_dir, self.host.ws)
        rows = g if self.side() == "shared" else e
        tabs = self.actions.get("tabs")
        return [r for r in rows if not tabs or r.get("tab") in tabs], rows

    def own_columns(self):
        import bookguard as BG
        import teamlib as T
        if self.side() == "shared":
            with ES.as_set(ES.set_here()):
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
            self.tpl.show_for(""); self.setVisible(False)
            return False
        self.step, self.page = step, page
        self.join(step, page)
        try:
            self.actions = dict(page.std_actions()) if hasattr(page, "std_actions") else {}
        except Exception:  # noqa: BLE001
            diag.swallowed(); self.actions = {}
        self.fill()
        self.setVisible(True); self.tpl.show_for(step)
        return True

    def join(self, step, page):
        """The page's own bar, put after the three buttons the first time the page opens and shown with its page."""
        if step in JOINED and step not in self.joined:
            bar = self.joined[step] = page.bar
            if step in __import__("skqt.settplview", fromlist=["x"]).ON:
                bar.more_sep()
                for text, fn in self.tpl.entries():
                    bar.more(text, fn)
            self.row.insertWidget(self.row.indexOf(self.b_refused), bar)
        for k, bar in self.joined.items():
            bar.setVisible(k == step and (k != "effortfmt" or SP.effort_open(self.host)))
        self.tpl.b_more.setVisible(step not in self.joined)

    def again(self, page):
        """The page in view went from empty to filled, or back: the way in moves to the bar, or to the middle."""
        if page is self.page and self.in_middle() != self._middle:
            self.fill()

    def in_middle(self):
        """"add" or "bring" while the empty page offers it in its middle."""
        empty = getattr(self.page, "empty", None)
        return EMPTY_HAS.get(self.step, "") if empty is not None and not empty.isHidden() else ""

    def fill(self):
        h, side = self.host, self.side()
        sets = self.step not in SHARED_ONLY and self.step != "rules"
        in_set, own = sets and side == "shared", sets and side == "effort"
        self.b_all.setVisible(in_set)
        for k, b in self.tabs.items():
            b.setVisible(in_set); b.setChecked(SP.PART_OF.get(self.step) == k)
        self.b_from.setVisible(own)
        if own:
            s = __import__("globalsets").starting(h.config_dir, h.ws.root)
            self.b_from.setText(f"Starts from the Global set {s.get('name') or 'Efforts'}".replace("&", "&&"))
        self.b_rules.setVisible(self.step == "rules" and SP.effort_open(h))
        self.b_rules.setText(f"Back to {h.effort_name}'s Rules".replace("&", "&&") if side == "shared" else "Rules for Every Effort and Program")
        self.where.setText(self.where_words())
        self.b_version.setText(self.version_words()); self.b_version.setVisible(side == "shared")
        there = self._middle = self.in_middle()                 # an empty page has its one way in, in its middle
        self.b_add.setVisible(callable(self.actions.get("add")) and there != "add")
        self.b_add.setToolTip(self.actions.get("add_tip") or "A new one, or a copy of the one selected to change")
        self.b_bring.setVisible(callable(self.actions.get("bring")) and there != "bring")
        self.b_back.setVisible(self.step in ("formatstd", "layoutstd", "prodstd", "pagenums") and (in_set or own))
        self.b_every.setVisible(self.step == "setfmt")
        self.b_layout.setVisible(self.step in ("prodstd", "effortfmt", "setfmt"))
        self.b_nums.setVisible(self.step in ("prodstd", "effortfmt", "setfmt"))
        tabs = self.actions.get("tabs") or ()
        self.b_excel.setVisible(bool(tabs) and self.actions.get("excel", True))
        self.b_excel.setToolTip(f"Opens {os.path.basename(self.book())}. This page's rows are on its "
                                + (f"{tabs[0]} tab." if len(tabs) == 1 else ", ".join(tabs[:-1]) + f" and {tabs[-1]} tabs.") if tabs else "")
        mine, _all = self.refused()
        n = len(mine) if tabs or self.step not in SHARED_ONLY else 0
        self.b_refused.setText(f"{n} cell{'s' if n != 1 else ''} in the workbook could not be used" if n else "")
        self.b_refused.setVisible(bool(n))
        k = self.own_columns() if tabs else 0
        self.own.setText(f"{k} column{'s' if k != 1 else ''} of your own" if k else "")
        self.own.setVisible(bool(k))

    # ------------------------------------------------------------------ whose set
    def open_tab(self, kind):
        """One of the Global set's three pages."""
        self.tabs[kind].setChecked(True)
        return self.host.go(SP.front(kind))

    def open_from(self):
        """The Global set the open effort starts from, on the page this one is part of."""
        s = __import__("globalsets").starting(self.host.config_dir, self.host.ws.root)
        return SP.open_set(self.host, s.get("id", ""), SP.PART_OF.get(self.step, "prodstd"))

    def pick(self, side):
        """Rules, Words and Terms and the tests: the effort's own ("effort"), or the Global set it starts from ("shared")
        on the same page. Returns the side now in view."""
        was = self.side()
        if side == "effort" and SP.effort_open(self.host) and self.step not in SHARED_ONLY:
            SP.leave(self.host)
        elif side != "effort" and not ES.viewing_global():
            sid = __import__("globalsets").starting(self.host.config_dir, self.host.ws.root).get("id", "") if SP.effort_open(self.host) else ""
            ES.view_global(True, "" if self.step == "rules" else sid)
        if self.side() != was:
            if side == "effort":
                diag.activity("standards_side_effort")
            else:
                diag.activity("standards_side_shared")
            self.host.go({"effortfmt": "setfmt", "setfmt": "effortfmt"}.get(self.step, self.step))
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
                    with ES.as_set(ES.set_here()):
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
        d = QDialog(self.host); d.setWindowTitle("Global version: who has it"); d.resize(760, 520)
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
