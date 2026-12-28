"""Technical Editing > Facts and Numbers (4.355.0, LU-1; the Wall of Truth page of 3.3.0): the effort's approved facts, numbers, names and terms in one table, and the check of
the drafts against them. + Truth... adds one (what it is, the approved value, the words it appears beside in a draft,
the wrong forms, its owner); Add the Global facts brings in the company facts every effort shares, from the Global Wall of
Truth's Facts tab, and Put on the Global Wall (4.260.0, WT4) puts a truth there (a term on its Terms tab); Check the drafts
reads each volume's newest draft on Documents, and the Word files in the Volumes folder, and lists every disagreement with its
volume, section and sentence; under To Look At, the sentences that give the approved number and a different one. 4.362.0
(skqt/wallfinds.py): two volumes that give different numbers with nothing on the wall, and our other files and pictures
that still have an old name or value.
Export the wall makes the page to post and hand to writers."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
                               QHeaderView, QLineEdit, QPushButton, QScrollArea, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
import os

import diag
import effortrec as R
import teamsheet as TSH
import walloftruth as WT
from . import design as D
from . import wallfinds as WF
from counted import s as _pl
from saydate import day as say_day


def _table(cols, widths, stretch):
    t = QTableWidget(0, len(cols)); t.setHorizontalHeaderLabels(cols)
    t.verticalHeader().setVisible(False); t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers); t.setWordWrap(True)
    for i, w in enumerate(widths):
        if w:
            t.setColumnWidth(i, w)
    t.horizontalHeader().setSectionResizeMode(stretch, QHeaderView.Stretch)
    return t


class WallPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.findings, self.got, self.of = [], None, None   # of: the effort they are of
        self.last = None                                     # (drafts, labels, their text): what the last check read
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0)
        sc = QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QScrollArea.NoFrame); outer.addWidget(sc)
        inner = QWidget(); inner.setObjectName("page"); sc.setWidget(inner)
        v = QVBoxLayout(inner); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        page_v = v
        self.body = QWidget(); v = QVBoxLayout(self.body); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["m"])
        page_v.addWidget(self.body)
        self.wall = D.Card("The wall", "One approved way to state each fact. Double-click a row to change it; a new value keeps the "
                           "old one, so the check finds it still in a draft.",
                           actions=[D.button("Add the Global facts", None, lambda: self.add_team(),
                                             "The Global facts (company facts every effort shares, on the Global Wall of Truth) that this effort does not have yet"),
                                    D.button("Export the wall...", None, lambda: self.export_wall(), "A page or two in Word to post and hand to writers"),
                                    D.button("+ Truth...", "primary", lambda: self.truth_dialog())])
        self.table = _table(["Kind", "What", "Write it as", "Beside these words", "Not", "Owner", "Confirmed"],
                            [80, 190, 160, 0, 170, 110, 100], 3)
        self.table.setMinimumHeight(260)
        self.table.cellDoubleClicked.connect(lambda r, _c: self.truth_dialog(self.row_id(r)))
        self.wall.add(self.table)
        row = QHBoxLayout()
        for text, fn, tip in (("Confirm", lambda: self.confirm(), "The selected truths are still right: date them today"),
                              ("Put on the Global Wall", lambda: self.to_global(), "On the Global Wall of Truth for every effort: a fact is added "
                               "with Add the Global facts, a term goes on an effort's wall once found there"),
                              ("Remove", lambda: self.remove(), "")):
            row.addWidget(D.button(text, "ghost" if text == "Remove" else None, fn, tip))
        row.addStretch(1)
        self.wall.body.addLayout(row)
        self.note = self.wall.add(D.label("", "muted"))
        v.addWidget(self.wall)
        self.check_card = D.Card("Check the drafts", "Every number beside a truth's words that does not match, every old value still "
                                 "in use, and every wrong form, in each volume's newest draft; two volumes that give different numbers; and an old name or value in our other files and in pictures.",
                                 actions=[D.button("Check the drafts", None, lambda: self.check(), "Reads the drafts, then our other files on Documents and the pictures. Nothing in any file is changed"),
                                          D.button("Export...", None, lambda: self.export_findings(), "The findings as a workbook for the editors")])
        self.check_btn = next(b for b in self.check_card.findChildren(QPushButton) if b.text() == "Check the drafts")
        self.finds = WF.Finds(self)
        self.summary = self.check_card.add(D.label("Not checked yet.", "muted"))
        self.check_card.add(self.finds.panel)
        self.found = _table(["Truth", "Volume", "Section", "Problem", "Sentence"], [160, 150, 150, 230, 0], 4)
        self.found.setMinimumHeight(240)
        self.check_card.add(self.found)
        self.check_card.add(self.finds.pairs_box)
        self.look_box = QWidget(); lv = QVBoxLayout(self.look_box); lv.setContentsMargins(0, 0, 0, 0); lv.setSpacing(D.SPACE["xs"])
        lv.addWidget(D.label("To Look At", "label"))
        lv.addWidget(D.label("The approved number beside a different one, or an old last name by itself. The app cannot tell whether it is wrong.", "muted"))
        self.look = _table(["Truth", "Volume", "Section", "What it says", "Sentence"], [160, 150, 150, 230, 0], 4)
        self.look.setMinimumHeight(160); lv.addWidget(self.look)
        self.look_box.setVisible(False); self.check_card.add(self.look_box)
        self.look.cellDoubleClicked.connect(lambda k, _c: self.open_look(k))
        self.check_card.add(self.finds.files_box)
        frow = QHBoxLayout()
        self.right_btn = D.button("Right as written", "ghost", lambda: self.ignore(), "Leave the selected findings out of the next check")
        frow.addWidget(self.right_btn)
        frow.addStretch(1)
        self.check_card.body.addLayout(frow)
        v.addWidget(self.check_card)
        from . import teamsheetview as TV                  # 4.249.0: This effort | Global (the Global Wall of Truth's terms)
        TV.install(self, page_v)
        page_v.addStretch(1)

    # ------------------------------------------------------------ state
    def rec(self):
        return R.Record(self.host.ws.root) if self.host.ws is not None else None

    def refresh(self):
        r = self.rec()
        self.body.setEnabled(r is not None)           # the Global side works with no effort open (Words and Terms opens it)
        __import__("skqt.teamsheetview", fromlist=["x"]).show(self)
        try:                                             # 4.260.0 (WT4): this PC's old Global facts move to the workbook once
            TSH.move_pc_facts(self.host.config_dir)
        except Exception:  # noqa: BLE001  the folder unreachable: they stay on this PC and move next time
            diag.swallowed()
        root = r.folder if r is not None else ""
        if root != self.of:                              # 4.355.0: another effort: the last check was not of its drafts
            self.of, self.findings, self.got, self.last = root, [], None, None
            self.finds.drop()
            self.show_findings(); self.summary.setToolTip("")
        keep = set(self.selected_ids())                  # the selection stays after Confirm or Put on the Global Wall
        self.table.setRowCount(0)
        if r is None:
            return
        for t in WT.items(r):
            k = self.table.rowCount(); self.table.insertRow(k)
            vals = (t["kind"], t["label"], t["value"], ", ".join(t.get("context", [])),
                    "; ".join(t.get("wrong", []) + [o["value"] for o in t.get("old", [])]), t.get("owner", ""), t.get("confirmed", ""))
            for c, text in enumerate(vals):
                it = QTableWidgetItem(text)
                if c == 0:
                    it.setData(Qt.UserRole, t["id"])
                if c == 2:
                    f = it.font(); f.setBold(True); it.setFont(f)
                if c == 6 and WT.stale(t):
                    it.setForeground(D.color("warn")); it.setToolTip("Not confirmed for over 30 days")
                self.table.setItem(k, c, it)
        self.table.resizeRowsToContents()
        for k in range(self.table.rowCount()):
            if self.row_id(k) in keep:
                self.table.selectRow(k)
        try:
            new = TSH.facts_new(r)
        except Exception:  # noqa: BLE001
            diag.swallowed()
            new = 0
        n = self.table.rowCount()
        from .emptyview import blank
        blank(self, self.body.layout(), not n, ("No truths yet", "One approved way to state each fact, checked in every draft.",
                                                "+ Truth...", lambda: self.truth_dialog(),
                                                ("Add the Global facts", lambda: self.add_team(), "The company facts every effort shares")),
              (self.wall,))
        self.check_card.setVisible(bool(n) or self.last is not None or bool(self.drafts()))   # 4.362.0: no fact needed to compare volumes
        self.note.setText((f"{n} truth{'s' if n != 1 else ''}" if n else "No truths yet: + Truth... adds the first.")
                          + (f"  ·  The Global facts have {new} more for this effort (Add the Global facts)." if new else "")
                          + (f"  ·  {sum(1 for t in WT.items(r) if WT.stale(t))} not confirmed for 30 days" if any(WT.stale(t) for t in WT.items(r)) else ""))

    def row_id(self, r):
        it = self.table.item(r, 0)
        return it.data(Qt.UserRole) if it is not None else None

    def selected_ids(self):
        return [self.row_id(i.row()) for i in self.table.selectionModel().selectedRows()] if self.table.selectionModel() else []

    # ------------------------------------------------------------ the wall
    def truth_dialog(self, tid=None, answer=None, prefill=None):
        """+ Truth... (tid None) or change one. answer (tests): {"label", "kind", "value", "context", "wrong", "owner",
        "source", "notes"}. prefill (4.23.1): the same keys, for a new truth started from another page (a term in
        Acros & Abs): the dialog opens filled in and the person saves it. Returns the id."""
        r = self.rec()
        if r is None:
            return None
        t = WT.get(r, tid) if tid else None
        if t is None and prefill:
            t0 = dict({"label": "", "kind": "Term", "value": "", "context": [], "wrong": [], "owner": "", "source": "", "notes": ""}, **prefill)
        else:
            t0 = t
        if answer is None:
            d = QDialog(self); d.setWindowTitle("Truth" if t else "New truth"); d.setMinimumWidth(600)
            f = QFormLayout(d)
            label = QLineEdit(t0["label"] if t0 else ""); label.setPlaceholderText("What the truth is about"); f.addRow("What", label)
            kind = QComboBox(); kind.addItems(list(WT.KINDS)); kind.setCurrentText(t0["kind"] if t0 else "Number"); f.addRow("Kind", kind)
            value = QLineEdit(t0["value"] if t0 else ""); value.setPlaceholderText("The value, written the way it must always be written"); f.addRow("Write it as", value)
            ctx = QLineEdit(", ".join(t0.get("context", [])) if t0 else ""); ctx.setPlaceholderText("Words that appear near it, with commas between them")
            ctx.setToolTip("The check looks for numbers within a few words of these")
            f.addRow("Beside these words", ctx)
            wrong = QLineEdit(", ".join(t0.get("wrong", [])) if t0 else ""); wrong.setPlaceholderText("Forms never to use, with commas between them")
            f.addRow("Never write", wrong)
            from .people import name_combo, combo_name
            own = name_combo(self.host, t0.get("owner", "") if t0 else ""); f.addRow("Owner (who confirms it)", own)
            src = QLineEdit(t0.get("source", "") if t0 else ""); src.setPlaceholderText("Where the value comes from"); f.addRow("Source", src)
            notes = QLineEdit(t0.get("notes", "") if t0 else ""); f.addRow("Notes", notes)
            if t and t.get("old"):
                f.addRow(D.label("Before: " + "; ".join(f"{o['value']} (until {say_day(o['until'])})" for o in t["old"]), "muted"))
            bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel); bb.accepted.connect(d.accept); bb.rejected.connect(d.reject)
            f.addRow(bb)
            if d.exec() != QDialog.Accepted:
                return None
            answer = {"label": label.text(), "kind": kind.currentText(), "value": value.text(), "context": ctx.text(),
                      "wrong": wrong.text(), "owner": combo_name(own), "source": src.text(), "notes": notes.text()}
        if t:
            WT.update(r, t["id"], **answer)
            out = t["id"]
        else:
            out = WT.add(r, answer.get("label", ""), answer.get("value", ""), answer.get("kind", "Number"), answer.get("context") or (),
                         answer.get("wrong") or (), answer.get("owner", ""), answer.get("source", ""), answer.get("notes", ""))
            if not out:
                self.host.status("A truth needs what it is and how to write it.")
        if out:
            diag.activity("truth_saved")
            self.host.changed()
        self.refresh()
        return out

    def confirm(self, ids=None):
        r = self.rec()
        n = sum(1 for i in (ids if ids is not None else self.selected_ids()) if i and WT.confirm(r, i))
        self.refresh()
        return n

    def to_global(self, ids=None):
        """Put on the Global Wall (WT4, design 8): the selected truths go on the Global Wall of Truth. Returns how many
        changed it."""
        r = self.rec()
        n = 0
        try:
            for i in (ids if ids is not None else self.selected_ids()):
                if i and TSH.put(WT.get(r, i), getattr(self.host, "effort_name", "") or "") != "same":
                    n += 1
        except PermissionError:
            self.host.status(TSH.LOCKED)
        except OSError:
            diag.swallowed()
            self.host.status("The Global Wall of Truth could not be written: is the Global Standards folder reachable?")
        if n:
            diag.activity("truth_to_global", n=n)
            self.host.toast(f"{n} truth{_pl(n)} put on the Global Wall: every effort reads them")
        self.refresh()
        return n

    def add_team(self):
        r = self.rec()
        try:
            n = TSH.from_facts(r) if r is not None else 0
        except Exception:  # noqa: BLE001
            diag.swallowed()
            n = 0
        diag.activity("truth_from_team", n=n)
        self.host.status(f"{n} truth{_pl(n)} added from the Global facts." if n else "Nothing new in the Global facts for this effort.")
        self.refresh()
        return n

    def remove(self, ids=None):
        r = self.rec()
        n = sum(1 for i in (ids if ids is not None else self.selected_ids()) if i and WT.remove(r, i))
        self.refresh()
        return n

    def export_wall(self, path=None):
        r = self.rec()
        if r is None:
            return ""
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, "Export the Wall of Truth", self.host.out_path("wall_of_truth"), "Word (*.docx)")
            if not path:
                return ""
        marking = None
        try:
            import branding as BR
            mk = BR.marking(BR.identity(r)["sensitivity"])
            marking = (mk[0], "502B85" if mk[1] == "cui" else "9A4508") if mk else None
        except Exception:
            diag.swallowed()
        WT.export_word(path, r, self.host.effort_name, marking)
        diag.activity("truth_wall_exported", n=len(WT.items(r)))
        self.host.toast("Wall of Truth exported")
        return path

    # ------------------------------------------------------------ the check
    def drafts(self):
        """[(volume, .docx path)] the check reads (walloftruth.drafts_to_read)."""
        h = self.host
        return WT.drafts_to_read(h.ws, h.review.M if h.review is not None else None, h.home_page.theme_drafts())

    def check(self, drafts=None):
        r = self.rec()
        if r is None:
            return []
        drafts = drafts if drafts is not None else self.drafts()
        if not drafts:
            self.findings, self.last = [], None
            self.finds.drop()
            self.show_findings({"facts": len(WT.items(r)), "read": [], "unread": [], "absent": []})
            self.summary.setToolTip("")
            return []
        labels = self.host.review.labels() if self.host.review is not None else []
        read = WT.read_drafts(drafts, labels)
        try:                                               # 4.248.0: the Global Wall of Truth's rows found in the drafts
            if TSH.onto_wall(r, TSH.found_in_text("\n".join(x for _v, secs in read["parts"] for x in secs.values()))):
                self.refresh()
        except Exception:  # noqa: BLE001  the sheet unreadable: the wall keeps what it has
            diag.swallowed()
        self.last = (drafts, labels, read)
        self.finds.more = None
        self.finds.start(drafts)
        self.again()
        self.summary.setToolTip("Read:\n" + "\n".join(f"{v}: {os.path.basename(p)}" for v, p in drafts if v not in read["unread"]))
        diag.activity("truth_checked", n=len(self.findings))
        return self.findings

    def again(self):
        """4.362.0: the findings worked out again from what the last check read (Use This, or the other files are in)."""
        r = self.rec()
        if r is None or self.last is None:
            return
        drafts, labels, read = self.last
        more = self.finds.more or WF.NOTHING
        got = WT.checked(r, drafts, labels, pictures=more["pics"], read=read)
        self.findings = sorted(got["findings"] + self.finds.look(), key=lambda f: bool(f.get("look")))     # the sure ones first, as in the tables
        self.finds.pairs = WF.FP.pairs(r, read["paras"])
        self.finds.show_groups()
        self.show_findings(got)

    def open_look(self, k):
        """A place in another file, under To Look At, opens the file on Documents."""
        rows = [f for f in self.findings if f.get("look")]
        return self.finds.open_doc(rows[k]["doc"]) if 0 <= k < len(rows) and rows[k].get("doc") else False

    def show_findings(self, got=None):
        """The two tables and the line over them. got: what the check returned (walloftruth.checked); without it the line
        keeps to the counts."""
        self.got = got = got or self.got
        sure = [f for f in self.findings if not f.get("look")]
        look = [f for f in self.findings if f.get("look")]
        for t, rows, tone in ((self.found, sure, "crit"), (self.look, look, "warn")):
            t.setRowCount(0)
            for f in rows:
                k = t.rowCount(); t.insertRow(k)
                for c, text in enumerate((f["label"], f["volume"], f["section"] or "(before the first heading)", f["problem"], f["sentence"])):
                    it = QTableWidgetItem(text)
                    if c == 3:
                        it.setForeground(D.color(tone))
                    t.setItem(k, c, it)
            t.resizeRowsToContents()
        self.found.setVisible(bool(sure)); self.look_box.setVisible(bool(look))          # each group shows only when it has something
        self.right_btn.setVisible(bool(sure or look or self.finds.rows()))
        self.summary.setText(self.said(len(sure), len(look), got, len(self.finds.pairs), self.finds.rows(), self.finds.more, self.finds.busy()))

    @staticmethod
    def said(sure, look, got, pairs=0, files=(), more=None, reading=False):
        """The line over the findings: what disagrees, what to look at, what was checked, and what could not be."""
        if got is None:
            return "Not checked yet."
        if not got["read"] and not got["unread"]:
            return "No drafts yet: add each volume's Word file on Documents, with the type Draft."
        n, m, more = len(got["read"]), got["facts"], more or WF.NOTHING
        parts = [f"{n} draft{_pl(n)}"] + [f"{k} {word}{_pl(k)}" for k, word in ((len(more["files"]), "other file"), (more["pictures"], "picture"), (m, "fact")) if k]
        what = (", ".join(parts[:-1]) + " and " if parts[1:] else "") + parts[-1] + " checked."
        lead, k = "", len(files)
        if sure or look or pairs or k:
            parts = [f"{sure} place{_pl(sure)} disagree{'s' if sure == 1 else ''} with the wall"] if sure else []
            parts += [f"{pairs} pair{_pl(pairs)} of volumes give{'s' if pairs == 1 else ''} different numbers"] if pairs else []
            parts += [f"{look} place{_pl(look)} to look at"] if look else []
            parts += [f"{k} other file{_pl(k)} still ha{'s' if k == 1 else 've'} an old name or value"] if k else []
            line = (", ".join(parts[:-1]) + ", and " if parts[1:] else "") + parts[-1] + ". " + what
        else:
            agree = "Every draft agrees: "
            if got["unread"]:                             # 4.356.0 (D73): the draft not read leads, and only the ones read agree
                lead, agree = "Could not read: " + ", ".join(got["unread"]) + ". ", f"The {n} draft{_pl(n)} read agree{'s' if n == 1 else ''}: "
            line = lead + (agree if n and m else "No two volumes give different numbers for the same thing. " if n > 1 else "") + what
        if got["absent"] and n:
            left = len(got["absent"]) - 3
            line += " In no draft: " + ", ".join(got["absent"][:3]) + (f" and {left} more" if left > 0 else "") + "."
        unread = ([] if lead else got["unread"]) + more["unread"]
        if unread:
            line += " Could not read: " + ", ".join(unread[:5]) + (f" and {len(unread) - 5} more" if len(unread) > 5 else "") + "."
        if more["stopped"]:
            line += " Stopped before every file was read."
        if reading:
            line += " Our other files and pictures are still being read."
        return line

    def ignore(self, rows=None):
        """Right as written: the rows picked in either table (rows, tests: places in self.findings)."""
        r = self.rec()
        if rows is None:
            sure = sum(1 for f in self.findings if not f.get("look"))
            rows = [i.row() for i in self.found.selectionModel().selectedRows()] + [sure + i.row() for i in self.look.selectionModel().selectedRows()]
            keys = self.finds.drop_rows({i.row() for i in self.finds.files.selectionModel().selectedRows()})
        else:
            keys = set()
        keys |= {self.findings[k]["key"] for k in rows if 0 <= k < len(self.findings)}
        n = sum(1 for k in keys if WT.ignore(r, k))
        self.findings = [f for f in self.findings if f["key"] not in keys]      # a sentence with two problems goes whole
        if self.finds.more:
            self.finds.more["look"] = [f for f in self.finds.look() if f["key"] not in keys]
        self.finds.show_groups()
        self.show_findings()
        return n

    def export_findings(self, path=None):
        n = len(self.findings) + len(self.finds.pairs) + len(self.finds.rows())
        if not n:
            self.host.status("Check the drafts first.")
            return ""
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, "Export the findings", self.host.out_path("wall_of_truth_check"), "Excel (*.xlsx)")
            if not path:
                return ""
        WT.export_findings(path, self.findings, self.host.effort_name, self.finds.pairs, self.finds.rows())
        self.host.toast(f"{n} finding{_pl(n)} exported")
        return path
