"""In our drafts (3.92.0): one volume's Word draft against the effort's acronym list. The findings on the left (counts you
click: used before it is spelled out, spelled out again, not in the list), the fix on the right shown as it will be
tracked, Fix in the copy (Enter) or Leave it (X), and the volume's Acronyms table check. Every fix goes into a copy of the
draft as tracked changes (written again from the draft each time, so Undo is exact); the draft is never changed.
acrfix holds the rules. 4.155.0 (FU1): the findings in reading order; each answer (Fix, or Leave as it is) is kept for the
volume (firstusefix), so the next draft asks only what is new, and written for the macros' Apply first-use fixes.
Keys: Enter = Fix and go on (4.281.0: Leave and next only once set in Settings).
4.169.0 (NT4; his pick T3, "Its own tab"): the review is the body of Acronyms > First use, not a window. Its commands
are on that tab's one bar (Fix is the main button, then Leave as it is, Fix all of this kind, Next first use; 4.197.0
(FU4): Save fixes for Word is gone, every answer is written for Word at once and Word's answers are read back); Undo the last fix and Open the copy's folder are on its last line; Flag for the author... is on a finding's
right-click. A term not in the list is decided on Decide, and the volume's Acronyms table is checked on List.
4.250.0 (AM5; his comments C40 to C43 and his card of 2026-12-20 09:24 MT, "Accept / Deny, Undo, Missing group"): Fix and
Leave as it is are Accept and Deny (the answers kept are still "fix" and "leave", as Word reads them); the findings are
grouped by kind with a heading row each, Missing first use first, under the states To decide, Accepted and Denied; Undo
the last decision (Ctrl+Z) takes back the last Accept, Deny or Accept all; Flag for the author... and Count first use
from here left a finding's right-click (the start moves from the Counted from line). Keys: Enter = Accept. 4.281.0 (his
words 2026-12-21: "I don't want them assigned by default"): Deny and the next finding (D, X, L, N) have a key only once one
is set on Settings > Keyboard shortcuts.
Rules only (No AI); nothing leaves the PC."""
import html, os

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QListWidget, QListWidgetItem, QMenu, QPushButton, QTextBrowser, QVBoxLayout, QWidget

import acrfix as F
import firstusefix as FX
import firstusestart as FS
import acrpage as P
import diag
import keys as K
from . import design as D
from . import purposebox as PB
from .firstusepages import Pages as FirstUsePages, stamp
from counted import s as _pl

KIND = {"before": "Used before it is spelled out", "again": "Spelled out again", "once": "Used once",
        "few": "Below the first-use number", "differs": "Spelled out differently",       # FT-A (FT1, FT3)
        "unlisted": "Not in the list"}
INLINE = 60 * 1024                                     # 4.329.1: a larger draft is read for first use off the window's thread
WRITE_KINDS = ("once", "few")                         # FT-A: written out at each place, below the number
# 4.250.0 (AM5, his card 2026-12-20 09:24 MT "Accept / Deny, Undo, Missing group"; C41, C43): the findings grouped by
# kind, Missing first use first (a term used but never spelled out in the volume), under the states To decide,
# Accepted and Denied. Accept and Deny keep the answers "fix" and "leave", as the Word form reads them
GROUPS = ((PB.UNDONE, PB.HEADS[PB.UNDONE]), ("missing", "Missing first use"), ("before", KIND["before"]), ("differs", KIND["differs"]),
          ("again", KIND["again"]), ("few", KIND["few"]), ("once", KIND["once"]),
          (PB.KEPT, PB.HEADS[PB.KEPT]), (PB.GONE, PB.HEADS[PB.GONE]))      # 4.315.0 (BD-E): the choices made on purpose
GROUP = dict(GROUPS)
TO_DECIDE, ACCEPTED, DENIED = "To decide", "Accepted", "Denied"
COUNTS = (TO_DECIDE, ACCEPTED, DENIED)                # 4.169.0: Not in the list is on Decide
ACCEPT, DENY, ACCEPT_ALL = "Accept", "Deny", "Accept all of this kind"
UNDO = "Undo the last decision"
EXPORT, CHANGE, SUGGESTED = "Export copy with first-use changes", "Change the fix...", "Back to the suggested fix"   # FT-B
# UO-A (open item 177; his answer UO2, "Ask each place, no default"): a used-once finding's two answers, in place of
# Fix and Leave as it is. Kept as Fix and Leave as it is (the Word form reads them so until Stationkeeper Macros M-UO)
WRITE_OUT, KEEP = "Write it out here", "Keep the acronym"
HERE, MOVE, BACK = "Count first use from here", "Count from another paragraph...", "Back to the first Heading 1"
NEED, SHOW = "Change the number...", "Show"                           # FT-A (FT3, FT2)


class DraftsCheck(QWidget):
    def __init__(self, page, path=None, volume=""):
        super().__init__(page)
        self.page, self.host = page, page.host
        self.volume, self.kept = volume, 0                   # 4.155.0 (FU1): answers are kept per volume
        self.path, self.report, self.taken, self.left, self.filter = None, None, [], [], TO_DECIDE
        self.history = []                                    # AM5 (C41): each decision, to Undo: [(finding, answer before)]
        self.on_current = None                               # UO-A: the bar's words follow the finding shown
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["s"])
        self.where = D.label("Pick a volume above: its draft is read against the acronym list.", "muted"); v.addWidget(self.where)
        # 4.194.0 (FU2, his answer FUD2 "First Heading 1, shown and movable"): where first use is counted from
        self.counted = D.label("", "muted"); self.counted.setTextFormat(Qt.RichText); v.addWidget(self.counted)
        self.counted.linkActivated.connect(self._counted_link)
        # FT-A (his answer FT2, "A Not counted list with Show links"): the parts first use leaves out
        self.not_counted = D.label("", "muted"); self.not_counted.setTextFormat(Qt.RichText); self.not_counted.setWordWrap(True)
        self.not_counted.linkActivated.connect(lambda h: self.show_part(h[5:]) if h.startswith("show:") else None)
        v.addWidget(self.not_counted)
        crow = QHBoxLayout(); v.addLayout(crow)
        self.count_btns = {}
        for name in (*COUNTS, PB.CHIP):
            b = QPushButton(name); b.setCheckable(True); b.setObjectName("chip")
            b.clicked.connect(lambda _c=False, n=name: self.set_filter(n))
            crow.addWidget(b); self.count_btns[name] = b
        self.purpose = PB.Purpose(self)                      # 4.315.0 (BD-E)
        self.pages = FirstUsePages(self)                     # 4.311.0 (WP-C): the draft's own pages, their line beside the counts
        crow.addSpacing(D.SPACE["m"]); crow.addWidget(self.pages.line, 1); crow.addStretch(0)
        v.addWidget(self.purpose.line)
        body = self.body = QHBoxLayout(); v.addLayout(body, 1)
        self.list = QListWidget(); self.list.setMinimumWidth(320); self.list.currentRowChanged.connect(lambda _r: self.show_card())
        self.list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list.customContextMenuRequested.connect(lambda pos: self.row_menu().exec(self.list.viewport().mapToGlobal(pos)))
        body.addWidget(self.list, 1)
        body.addWidget(self.pages.view)
        self.card = QTextBrowser(); self.card.setOpenLinks(False)
        self.card.anchorClicked.connect(self._card_link)     # FT-B: Change the fix..., Back to the suggested fix
        body.addWidget(self.card, 2)
        self.copy_line = D.label("", "muted"); self.copy_line.setTextFormat(Qt.RichText); v.addWidget(self.copy_line)
        self.copy_line.linkActivated.connect(lambda h: self.undo() if h == "undo" else None)
        for seq, fn in ((Qt.Key_Return, self.take), (Qt.Key_Enter, self.take), (QKeySequence.Undo, self.undo)):
            sc = QShortcut(QKeySequence(seq), self); sc.setContext(Qt.WidgetWithChildrenShortcut); sc.activated.connect(fn)
        for name, fn in (("acr:fu_leave", self.leave), ("acr:fu_next", self.next_one)):     # 4.281.0: none until set
            K.make(name, self, fn, context=Qt.WidgetWithChildrenShortcut)
        if path:
            self.load(path)

    def words(self, f=None):
        """UO-A: the two answers' words for a finding: (Write it out here, Keep the acronym) for Used once and below the
        number, else (Accept, Deny) (4.250.0, AM5)."""
        f = f if f is not None else self.current()
        if f is not None and f.get("kind") in PB.KINDS:
            return PB.BACK, PB.NOT
        return (WRITE_OUT, KEEP) if f is not None and f.get("kind") in WRITE_KINDS else (ACCEPT, DENY)

    @staticmethod
    def group(f):
        """AM5 (C43): the group a finding is listed under; Used before it is spelled out with no spelled-out place at
        all is Missing first use."""
        k = "missing" if f.get("kind") == "before" and not f.get("spelled") else f.get("kind")
        return GROUP.get(k, KIND.get(k, k))

    def group_heads(self):
        """The groups listed now, in their order."""
        got = {self.group(f) for f in getattr(self, "rows", [])}
        return [name for _k, name in GROUPS if name in got]

    def row_actions(self):
        """What a finding's right-click offers: (words, what it does)."""
        fix, leave = self.words()
        f = self.current()
        if f is not None and f["kind"] in PB.KINDS:            # 4.315.0 (BD-E): a choice's own two answers
            return [(fix, self.take), (leave, self.leave)][f["kind"] != PB.UNDONE:]
        # 4.250.0 (AM5): no Flag for the author (C42) and no Count first use from here (C40: counting starts from a
        # heading, chosen with Count from another paragraph... on the Counted from line, never from a find)
        return [(fix, self.take), (leave, self.leave), (CHANGE, lambda: self.change_fix()),
                (PB.MARK, lambda: self.purpose.mark())]    # FT-B (FT5)

    def row_menu(self):
        m = QMenu(self.list)
        for text, fn in self.row_actions():
            m.addAction(text, fn)
        return m

    # ------------------------------------------------------------ the draft
    def copy_path(self):
        stem, _ext = os.path.splitext(self.path)
        return f"{stem} (first use).docx"                 # FT-B (FT4): written by Export copy with first-use changes

    def load(self, path, figures=None):
        """figures (UO-A): the figures the page's reading found in this draft (draftfigs), so a term used again in a
        figure is not Used once, and one used once only in a picture is."""
        s = self.page.session
        from .acrlayout import list_entries, first_use_terms
        read = stamp(path)                                     # 4.311.0 (WP-C): the pages must be of the text read here
        vol = self.volume or os.path.splitext(os.path.basename(path))[0]
        args = (path, __import__("acrdoubt").entries_for(list_entries(s), path, vol) if s else [], __import__("acrkeep").reads(s) if s else None,   # 4.96.0
                first_use_terms(s) if s else None,                                      # 4.150.0 (FU0): acronyms only
                FS.get(self._ws(), vol))                                                # 4.194.0 (FU2)
        need = FS.need(self._ws(), vol)                                                 # FT-A
        from . import offthread as OT                          # 4.329.1: never on the window's thread, as Select a file
        try:                                                   # (a small one is read at once, with no cover)
            big = os.path.getsize(path) > INLINE
            self.report = OT.run(self.host, "Reading for first use", os.path.basename(path),
                                 lambda: F.check(*args, need=need)) if big else F.check(*args, need=need)
        except Exception:                                      # noqa: BLE001  not a Word file it can read
            diag.swallowed()
            self.host.status("That draft does not read as a Word file.")
            return None
        if path != self.path and self.filter == PB.CHIP:       # 4.315.0 (BD-E): another draft opens on what it asks
            self.filter = TO_DECIDE
        self.path, self.taken, self.left, self.history = path, [], [], []
        if figures is not None:
            self.report["figures"] = figures
            F.settle_once(self.report)
        self.report["findings"] = FX.ordered(self.report["findings"])            # 4.155.0 (FU1): in reading order
        FX.apply_changed(self._ws(), self.vol(), self.report["findings"])          # FT-B (FT5): his changed fixes
        self.purpose.load()                                    # 4.315.0 (BD-E): the choices, as rows among the findings
        had = FX.answers(self._ws(), self.vol())
        self.from_word = FX.merge_word(self._ws(), getattr(self.host, "effort_path", ""), self.vol())   # 4.197.0 (FU4)
        try:                                                   # 4.211.1 (UO-B): Word's new answers on Used once mark the list too
            new = {k: a for k, a in FX.answers(self._ws(), self.vol()).items() if had.get(k) != a}
            __import__("writtenout").from_answers(s, self.vol(), self.report["findings"], new, FX.key)
        except Exception:                                      # noqa: BLE001  the answers stay kept for First use
            diag.swallowed()
        self._kept(s)
        self.purpose.settle()
        self._share()
        name = os.path.splitext(os.path.basename(path))[0]
        if s is not None and s.ws is not None and not self.volume:   # a volume's uses are kept by Read again (acrfound)
            use = dict(s.ws.get("acronym_volume_use", {}) or {})
            for t, n in self.report["use"].items():
                use.setdefault(t, {})[name] = n
            s.ws.set("acronym_volume_use", use)
            P.note(s.ws, f"{name} checked", to_fix=len([f for f in self.report["findings"] if f["kind"] not in ("unlisted", PB.KEPT, PB.GONE)]))
        diag.activity("acronym_drafts_checked", items=len(self.report["findings"]))
        self.where.setText(f"{os.path.basename(path)}: checked against the list. Export copy with first-use changes "
                           f"writes your fixes into {os.path.basename(self.copy_path())} as tracked changes; the draft is not changed.")
        self.fill()
        self.pages.load(path, read)
        return self.report

    def again(self):
        """4.315.0 (BD-E): the same draft read again, the list where it was."""
        at, state, was = self.list.currentRow(), self.filter, self.report or {}
        self.load(self.path, was.get("figures"))
        self.filter = state
        self.fill(max(0, at - 1))

    def open_folder(self):
        if self.path:
            import subprocess
            if os.name == "nt" and not os.environ.get("AH_TEST"):
                subprocess.Popen(["explorer", os.path.dirname(self.path)])
        return self.path

    # ------------------------------------------------------------ the list
    def vol(self):
        return self.volume or os.path.splitext(os.path.basename(self.path or ""))[0]

    def _ws(self):
        s = self.page.session
        return getattr(s, "ws", None) if s is not None else None

    def _kept(self, s):
        """The answers given on an earlier draft: a Fix goes into this copy again, a Leave is not asked again."""
        got = FX.answers(self._ws(), self.vol())
        self.fixed = []                                      # 4.197.0 (FU4): fixed in Word, so not asked again
        for f in self.report["findings"]:
            a = got.get(FX.key(f))
            if a == FX.FIX and f["kind"] in (*FX.KINDS, PB.UNDONE):
                self.taken.append(f)
            elif a == FX.LEAVE and f["kind"] not in PB.KINDS:
                self.left.append(f)
            elif a == FX.FIXED:
                self.fixed.append(f)
        self.kept = len(self.taken) + len(self.left) + len(self.fixed)

    def _keep(self, f, what):
        FX.answer(self._ws(), self.vol(), f, what)
        if f["kind"] in PB.KINDS:                              # 4.315.0 (BD-E)
            self.purpose.answer(f, what)
        self._share()
        if f.get("kind") == "few":                             # FT-A: Written out once every place of it is written out
            got = FX.answers(self._ws(), self.vol())
            places = [x for x in (self.report or {}).get("findings", []) if x.get("kind") == "few" and x["term"] == f["term"]]
            try:
                __import__("writtenout").answer(self.page.session, f["term"], self.vol(),
                                                all(got.get(FX.key(x)) == FX.FIX for x in places))
            except Exception:                                  # noqa: BLE001  the answer stays kept for First use
                diag.swallowed()
        if f.get("kind") == "once":                            # 4.211.1 (UO-B): Written out on the effort list
            try:
                __import__("writtenout").answer(self.page.session, f["term"], self.vol(), what == FX.FIX)
            except Exception:                                  # noqa: BLE001  the answer stays kept for First use
                diag.swallowed()

    def _share(self):
        """4.197.0 (FU4): every finding and its answer, written for the Word form as answers change (no Save step)."""
        if self.report is None or not self.path:
            return
        try:
            FX.write_shared(getattr(self.host, "effort_path", ""), self._ws(), self.vol(), self.path, self.report["findings"])
            self.purpose.share()
        except Exception:                                      # noqa: BLE001  the answer stays kept in the effort
            diag.swallowed()

    # ------------------------------------------------------------ where first use is counted from (4.194.0, FU2)
    def start_here(self, f=None):
        """A finding's right-click: first use is counted from its paragraph, for this volume."""
        f = f or self.current()
        if f is None or not self.path:
            return None
        i = (f.get("first") or (f.get("para", 1) - 1, 0, 0))[0]
        if f.get("kind") == "again" and f.get("spelled"):
            i = f["spelled"][0][0]
        lines = F.draft_text(self.path).split("\n")
        return self.set_start(lines[i] if 0 <= i < len(lines) else None)

    def move_start(self, pick=None):
        """Count from another paragraph...: the draft's paragraphs, in order, to pick the start from."""
        if not self.path:
            return None
        got = FS.choices(self.path)
        if not got:
            return None
        items = [f"{n}. {t if len(t) <= 90 else t[:87] + '...'}" for n, t in got]
        st = (self.report or {}).get("start") or {}
        now = next((k for k, (n, _t) in enumerate(got) if n == st.get("para")), 0)
        if pick is None:
            from PySide6.QtWidgets import QInputDialog
            text, ok = QInputDialog.getItem(self, "Count first use from", "First use is counted from this paragraph on. "
                                            "Kept for this volume, and found again by its words in the next draft.",
                                            items, now, False)
            if not ok:
                return None
            pick = items.index(text)
        return self.set_start(got[pick][1])

    def set_start(self, words):
        """Keeps the start for this volume (None: the first Heading 1 again) and reads the draft again."""
        ws = self._ws()
        if ws is None or not self.path:
            return None
        path = self.path
        FS.put(ws, self.vol(), words)
        diag.activity("first_use_start_moved", n=0 if words is None else 1)
        owner = self.parent()
        while owner is not None and getattr(owner, "review", None) is not self:
            owner = owner.parent()
        if self.volume and owner is not None:       # Acronyms > First use
            owner.check(only=[self.volume])          # the volume's counts, Changes and Decide read with the new start
        if self.report is None or self.path != path or words is None \
                or (self.report.get("start") or {}).get("words") != FS.norm(words)[:300]:
            self.load(path)
        st = (self.report or {}).get("start") or {}
        self.host.status(FS.line(st) + ".")
        return st

    # ------------------------------------------------------------ FT-A: the number, and what is not counted
    def _counted_link(self, h):
        if h == "move":
            return self.move_start()
        if h == "need":
            return self.ask_need()
        return self.set_start(None)

    def not_counted_html(self):
        """FT-A (FT2): "Not counted: Cover and title pages (pages 1 to 3) Show · ..." and the terms on the list that need
        no first use (below the number, also in a table, picture or heading)."""
        rep = self.report or {}
        parts = rep.get("not_counted") or []
        out = ""
        if parts:
            names = F.not_counted_line(parts)
            out = "Not counted: " + " &nbsp;·&nbsp; ".join(
                f"{html.escape(n)} <a href='show:{html.escape(p['part'])}'>{SHOW}</a>" if p.get("paras") else html.escape(n)
                for n, p in zip(names, parts))
        nf = rep.get("no_first_use") or {}
        if nf:
            out += ("<br>" if out else "") + "On the list, no first use (in a table, picture or heading too): " + ", ".join(
                f"{html.escape(t)} ({n} in the text)" for t, n in sorted(nf.items(), key=lambda x: x[0].casefold()))
        return out

    def part_lines(self, part):
        """The paragraphs of one part left out, with their page when Word saved it: ["Page 2: Volume 1", ...]."""
        p = next((x for x in (self.report or {}).get("not_counted") or [] if x["part"] == part), None)
        if p is None or not self.path:
            return []
        lines = F.draft_text(self.path).split("\n")
        return [F.show(lines[i]).strip() for i in p["paras"] if 0 <= i < len(lines) and lines[i].strip()]

    def show_part(self, part):
        """Show: the paragraphs of one part left out, in a window."""
        got = self.part_lines(part)
        if os.environ.get("AH_TEST"):
            return got
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QListWidget as LW, QVBoxLayout as VB
        d = QDialog(self); d.setWindowTitle(f"Not counted: {part}"); d.resize(640, 420)
        v = VB(d); v.addWidget(D.label(f"First use does not look at these paragraphs of {html.escape(os.path.basename(self.path or ''))}. "
                                       "A term in them is still counted as a use.", "muted"))
        lw = LW(); lw.addItems(got or ["(none)"]); v.addWidget(lw, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Close); bb.rejected.connect(d.reject); v.addWidget(bb)
        d.exec()
        return got

    def set_need(self, n, volume_only=False):
        """FT-A (FT3): the body-use number for the effort, or this volume alone (None: back to the effort's), then the
        draft is read again."""
        ws = self._ws()
        if ws is None:
            return None
        FS.put_need(ws, n, self.vol() if volume_only else "")
        diag.activity("first_use_need_set", n=FS.need(ws, self.vol()))
        if self.path:
            self.load(self.path)
        return FS.need(ws, self.vol())

    def ask_need(self):
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QRadioButton, QSpinBox, QVBoxLayout as VB
        ws = self._ws()
        if ws is None:
            return None
        d = QDialog(self); d.setWindowTitle("First-use number")
        v = VB(d)
        v.addWidget(D.label("A term needs a first use when it is used at least this many times in the body text. "
                            "Below it, each use is written out (tables, pictures and headings never count).", "muted"))
        sp = QSpinBox(); sp.setRange(1, 9); sp.setValue(FS.need(ws, self.vol())); v.addWidget(sp)
        eff = QRadioButton("For this effort"); vol = QRadioButton(f"For {self.vol()} only")
        (vol if FS.own_need(ws, self.vol()) else eff).setChecked(True); v.addWidget(eff); v.addWidget(vol)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); v.addWidget(bb)
        if d.exec() != QDialog.Accepted:
            return None
        if eff.isChecked() and FS.own_need(ws, self.vol()):
            FS.put_need(ws, None, self.vol())                  # the volume goes back to the effort's number
        return self.set_need(sp.value(), vol.isChecked())

    def next_one(self):
        """The next finding in the list (a group's heading row is passed over)."""
        n = self.list.count()
        at = self.list.currentRow()
        for step in range(1, n + 1):
            it = self.list.item((at + step) % n)
            if it is not None and it.data(Qt.UserRole) is not None:
                self.list.setCurrentRow((at + step) % n)
                break
        return self.current()

    def select(self, i):
        """AM5: the i-th finding of self.rows made current (the list also holds each group's heading row)."""
        for r in range(self.list.count()):
            if self.list.item(r).data(Qt.UserRole) == i:
                self.list.setCurrentRow(r)
                return self.current()
        return None

    def open_findings(self):
        done = {id(f) for f in self.taken + self.left + getattr(self, "fixed", [])}
        return [f for f in (self.report or {}).get("findings", []) if id(f) not in done
                and f["kind"] not in (PB.KEPT, PB.GONE) and not self.purpose.waits(f)]

    def shown(self, state=None):
        """The findings under a state (To decide, Accepted, Denied), grouped by kind in GROUPS order, each group in
        reading order (4.250.0, AM5)."""
        state = state or self.filter
        if state == ACCEPTED:
            got = list(self.taken) + list(getattr(self, "fixed", []))
        elif state == DENIED:
            got = list(self.left)
        elif state == PB.CHIP:
            return self.purpose.listed()
        else:
            got = self.open_findings()
        got = [f for f in got if f["kind"] != "unlisted"]       # 4.169.0 (NT4): decided on Decide
        at = {name: i for i, (_k, name) in enumerate(GROUPS)}
        order = {id(f): i for i, f in enumerate((self.report or {}).get("findings", []))}
        return sorted(got, key=lambda f: (at.get(self.group(f), 99), order.get(id(f), 0)))

    def state_of(self, f):
        """The state a finding is listed under: To decide, Accepted (fixed in Word too) or Denied."""
        if any(x is f for x in self.taken + getattr(self, "fixed", [])):
            return ACCEPTED
        if any(x is f for x in self.left):
            return DENIED
        return PB.CHIP if f["kind"] in (PB.KEPT, PB.GONE) else TO_DECIDE

    def pick(self, f):
        """4.311.0 (WP-C): a finding picked on the draft's pages, listed under its own state."""
        if not any(x is f for x in self.rows):
            self.filter = self.state_of(f)
            self.fill(f)
        return self.select(next((i for i, x in enumerate(self.rows) if x is f), 0))

    def set_filter(self, name):
        self.filter = name
        self.fill()
        return name

    def fill(self, at=0):
        """at: the row, or the finding, made current (4.311.0: after a decision the list goes on from where it was)."""
        for name, b in self.count_btns.items():
            b.setText(f"{name} {len(self.shown(name)) if name != PB.CHIP else self.purpose.count()}"); b.setChecked(name == self.filter)
        self.rows = self.shown()
        self.purpose.fill(self.filter == PB.CHIP)
        fixed = {id(f) for f in getattr(self, "fixed", [])}
        self.list.blockSignals(True); self.list.clear()
        head = None
        for i, f in enumerate(self.rows):
            g = self.group(f)
            if g != head:                                    # AM5: a heading row for each group, with its count
                head = g
                h = QListWidgetItem(f"{g} ({sum(1 for x in self.rows if self.group(x) == g)})", self.list)
                h.setFlags(Qt.NoItemFlags)
                fn = h.font(); fn.setBold(True); h.setFont(fn)
            it = QListWidgetItem(f"    {f['term']}" + (f" · paragraph {f['para']}" if f["para"] or f["kind"] != PB.GONE else "")
                                 + ("  · Fix (changed)" if f.get("changed") and f["kind"] != PB.UNDONE else "")
                                 + ("  · fixed in Word" if id(f) in fixed else ""), self.list)
            it.setData(Qt.UserRole, i)
        self.list.blockSignals(False)
        if self.rows:
            self.select(min(at, len(self.rows) - 1) if isinstance(at, int)
                        else next((i for i, f in enumerate(self.rows) if f is at), 0))
        self.show_card()
        self.pages.draw()
        st = (self.report or {}).get("start")
        self.counted.setVisible(st is not None)
        if st is not None:
            self.counted.setText(html.escape(FS.line(st), quote=False) + f" &nbsp; <a href='move'>{MOVE}</a>"
                                 + (f" &nbsp; <a href='back'>{BACK}</a>" if st.get("how") in ("chosen",) else "")
                                 + f"<br>{html.escape(FS.need_line(self._ws(), self.vol()))} &nbsp; <a href='need'>{NEED}</a>")
        self.not_counted.setText(self.not_counted_html())
        self.not_counted.setVisible(bool(self.not_counted.text()))
        ch = sum(1 for x in self.taken if x.get("changed") and x["kind"] != PB.UNDONE)   # FT-B (FT5): a changed fix says so once answered
        self.copy_line.setText(f"Answered: {len(self.taken)} accepted" + (f" ({ch} Fix (changed))" if ch else "")
                               + f", {len(self.left)} denied."
                               + (f" {len(self.fixed)} fixed in Word." if getattr(self, "fixed", None) else "")
                               + (f" {self.kept} answered on an earlier draft." if self.kept else "")
                               + (f" &nbsp; <a href='undo'>{UNDO}</a>" if self.history else ""))

    def current(self):
        it = self.list.currentItem()
        i = it.data(Qt.UserRole) if it is not None else None
        return self.rows[i] if i is not None and 0 <= i < len(getattr(self, "rows", [])) else None

    def show_card(self):
        f = self.current()
        if callable(self.on_current):
            self.on_current(f)
        self.pages.select(f)
        if f is None:
            self.card.setHtml("<p style='color:gray'>Nothing to fix here.</p>" if self.report else "")
            return
        if f["kind"] in PB.KINDS:                              # 4.315.0 (BD-E)
            return self.card.setHtml(self.purpose.card(f))
        t, dfn = html.escape(f["term"]), html.escape(f["definition"])
        if f["kind"] == "before":
            fix = (f"<p>At its first use (paragraph {f['para']}): <span style='color:{D.tokens()['accent']};text-decoration:underline'>{dfn} (</span>"
                   f"{t}<span style='color:{D.tokens()['accent']};text-decoration:underline'>)</span></p>"
                   + ("<p>Where it is spelled out later: <span style='color:{D.tokens()['crit']};text-decoration:line-through'>"
                      f"{dfn} (</span>{t}<span style='color:{D.tokens()['crit']};text-decoration:line-through'>)</span></p>" if f["spelled"] else ""))
        elif f["kind"] in WRITE_KINDS:
            fix = self._once_card(f, t, dfn)
        elif f["kind"] == "differs":                          # FT-A (FT1)
            tk = D.tokens()
            fix = (f"<p>The draft says <b>{html.escape(f.get('draft_words', ''))}</b>; the list says <b>{html.escape(F.meanings(f['definition'])[0])}</b>.</p>"
                   f"<p>Fix: <span style='color:{tk['crit']};text-decoration:line-through'>{html.escape(f.get('draft_words', ''))}</span>"
                   f"<span style='color:{tk['accent']};text-decoration:underline'>{html.escape(F.meanings(f['definition'])[0])}</span> ({t})</p>"
                   f"<p>Leave as it is: the draft's words stay. Either way it counts as spelled out here.</p>")
        elif f["kind"] == "again":
            fix = ("".join(f"<p>Paragraph {i + 1}: <span style='color:{D.tokens()['crit']};text-decoration:line-through'>{dfn} (</span>{t}"
                           f"<span style='color:{D.tokens()['crit']};text-decoration:line-through'>)</span></p>" for i, _a, _b in f["spelled"]))
        else:
            fix = "<p>Not in the effort's list. Add it on the Acronyms page (select its words there), or leave it.</p>"
        if f.get("edits") and f["kind"] in ("before", "again"):
            fix = ""                                         # FT-B (FT5): the now and after below say it
        self.card.setHtml(f"<h2>{t}</h2><p><b>{self.group(f)}</b>{' &nbsp; Fix (changed)' if f.get('changed') else ''}</p>"
                          f"<p style='color:gray'>…{html.escape(f['where'])}…</p>"
                          f"<h3>The fix</h3>{fix}{self.before_after(f)}{self.purpose.note(f)}"
                          f"<p style='color:gray'>Export copy with first-use changes puts every accepted fix in a copy as tracked "
                          f"changes: accept or reject them in Word.</p>")

    def before_after(self, f):
        """FT-B (his answer FT5): each place now and after the fix, words taken out red and struck through, words put
        in green and underlined; Change the fix... (and Back to the suggested fix once changed)."""
        if not f.get("edits"):
            return ""
        tk = D.tokens()
        out = ""
        for e in f["edits"]:
            now, aft = F.show(e.get("context", "")), F.show(F.after(e))
            parts = F.diff(now, aft)
            was = "".join(html.escape(x) if k == "same" else
                          f"<span style='color:{tk['crit']};text-decoration:line-through'>{html.escape(x)}</span>"
                          for k, x in parts if k != "ins")
            new = "".join(html.escape(x) if k == "same" else
                          f"<span style='color:{tk['accent']};text-decoration:underline'>{html.escape(x)}</span>"
                          for k, x in parts if k != "del")
            out += (f"<p style='margin:2px 0'><b>Now</b> (paragraph {e.get('para', '')}): …{was}…</p>"
                    f"<p style='margin:2px 0 8px 0'><b>After the fix</b>: …{new}…</p>")
        links = f"<a href='change'>{CHANGE}</a>" + (f" &nbsp; <a href='suggested'>{SUGGESTED}</a>" if f.get("changed") else "")
        return out + f"<p>{links}</p>"

    def _card_link(self, url):
        h = url.toString() if hasattr(url, "toString") else str(url)
        if h == "change":
            return self.change_fix()
        if h == "purpose":
            return self.purpose.mark()
        if h == "suggested":
            return self.back_to_suggested()
        return None

    def _once_card(self, f, t, dfn):
        """UO-A: Used once: where it is and what each answer changes there."""
        tk = D.tokens()
        ins = f"<span style='color:{tk['accent']};text-decoration:underline'>"
        dl = f"<span style='color:{tk['crit']};text-decoration:line-through'>"
        dfn = html.escape(F.meanings(f["definition"])[0])
        place = f"in {html.escape(f['figure'])}" if f.get("figure") else f"paragraph {f['para']}"
        if f.get("figure"):
            out = f"{WRITE_OUT}: {dl}{t}</span> {ins}{dfn}</span>. No change can reach a picture: change it in the graphic."
        elif f.get("bare"):
            out = f"{WRITE_OUT}: {dl}{t}</span>{ins}{dfn}</span>"
        else:
            out = f"{WRITE_OUT}: {dfn} {dl}({t})</span>"
        if f.get("figure") or not f.get("bare"):
            keep = f"{KEEP}: no change."
        elif f.get("outside"):
            keep = f"{KEEP}: no change (a table, heading or caption is never a first use)."
        else:
            keep = f"{KEEP}: {ins}{dfn} (</span>{t}{ins})</span>"
        if f.get("kind") == "few":                           # FT-A (FT3): below the number
            n = sum(1 for x in (self.report or {}).get("findings", []) if x.get("kind") == "few" and x["term"] == f["term"])
            need = (self.report or {}).get("need") or FS.NEED
            keep = f"{KEEP}: no change here."
            return (f"<p>{t} is used {n} times in the body text of this volume ({place} is one), fewer than its first-use "
                    f"number, {need}. Write it out at each place, or keep the acronym.</p><p>{out}</p><p>{keep}</p>")
        return (f"<p>{t} appears once in this volume ({place}). "
                f"Write it out there, or keep the acronym.</p><p>{out}</p><p>{keep}</p>")

    # ------------------------------------------------------------ fixes
    def kept_once(self):
        """Used once, Keep the acronym: spelled out in the copy, but never at a choice made on purpose (4.315.0, BD-E)."""
        return [f for f in self.left if f["kind"] == "once" and f.get("bare") and not self.purpose.touches(f)]

    def write(self):
        kept = [dict(f, keep=True) for f in self.kept_once()]   # UO-A: Keep the acronym
        if self.taken or kept:
            F.fix(self.path, self.copy_path(), list(self.taken) + kept)
        elif os.path.exists(self.copy_path()):
            os.remove(self.copy_path())
        return self.copy_path()

    def _answer_of(self, f):
        if f["kind"] in PB.KINDS:                              # 4.315.0 (BD-E): as listed now, never an answer of an earlier mark
            return {ACCEPTED: FX.FIX, DENIED: FX.LEAVE}.get(self.state_of(f))
        return FX.answers(self._ws(), self.vol()).get(FX.key(f))

    def _place(self, f, what):
        """f moved to the list its answer puts it in (Accepted, Denied, fixed in Word or to decide), and kept."""
        for lst in (self.taken, self.left, getattr(self, "fixed", [])):
            while f in lst:
                lst.remove(f)
        if what == FX.FIX:
            self.taken.append(f)
        elif what == FX.LEAVE:
            self.left.append(f)
        elif what == FX.FIXED:
            self.fixed.append(f)
        self._keep(f, what)

    def _decide(self, fs, what):
        """AM5 (C41): one decision on one finding or several (Accept all), kept so Undo can take it back."""
        self.history.append([(f, self._answer_of(f)) for f in fs])
        at = next((i for i, x in enumerate(self.rows) if any(x is f for f in fs)), 0)
        for f in fs:
            self._place(f, what)
        self.fill(at)

    def take(self, f=None):
        """Accept (was Fix): the finding's fix goes in the copy at Export."""
        f = f or self.current()
        if f is None or f["kind"] in ("unlisted", PB.KEPT, PB.GONE):
            return None
        self._decide([f], FX.FIX)                            # FT-B (FT4): no file is written until Export copy
        return f

    def take_all(self):
        """Accept all of this kind: every finding listed under the current one's group."""
        f = self.current()
        if f is None:
            return 0
        if f["kind"] in (*WRITE_KINDS, *PB.KINDS, "differs"):   # UO-A (UO2), FT-A (FT1): each place is his to decide
            return 0
        g = self.group(f)
        done = {id(x) for x in self.fixed}                   # fixed in Word stays so (review: never back to Accept)
        same = [x for x in self.rows if self.group(x) == g and x["kind"] != "unlisted" and id(x) not in done]
        self._decide(same, FX.FIX)
        return len(same)

    def leave(self, f=None):
        """Deny (was Leave as it is): no change, not asked again."""
        f = f or self.current()
        if f is None or f["kind"] == "unlisted":
            return None
        self._decide([f], FX.LEAVE)                          # UO-A: Keep the acronym spells it out in the copy, at Export
        return f

    def undo(self):
        """Undo the last decision (Accept, Deny or Accept all): each finding gets back the answer it had."""
        if not self.history:
            return None
        last = self.history.pop()
        for f, was in reversed(last):
            self._place(f, was)
        self.fill(last[0][0] if last else 0)
        return last[0][0] if len(last) == 1 else [f for f, _w in last]

    # ------------------------------------------------------------ FT-B: the copy, and a changed fix
    def export_copy(self):
        """Export copy with first-use changes (his answer FT4): the copy with every Fix as tracked changes, written
        beside the draft and opened in Word. Nothing answered Fix: nothing is written."""
        if not self.path or self.report is None:
            return None
        kept = self.kept_once()
        if not self.taken and not kept:
            self.host.status("Nothing is answered Fix yet, so there is no copy to export.")
            return None
        try:
            out = self.write()
        except PermissionError:
            self.host.status(f"{os.path.basename(self.copy_path())} is open in Word. Close it, then export again.")
            return None
        except Exception as e:                                 # noqa: BLE001  a draft that does not read as Word
            diag.swallowed()
            self.host.status(f"The copy was not written: {e}")
            return None
        diag.activity("first_use_copy_exported", n=len(self.taken))
        open_in_word(out)
        self.host.status(f"{os.path.basename(out)}: {len(self.taken)} fix{_pl(len(self.taken), 'es')} as tracked changes, opened in Word.")
        return out

    def change_fix(self, f=None, typed=None):
        """Change the fix... (his answer FT5): what he types at each place becomes the fix, kept for the volume by the
        finding, answered Fix, and written for Word as its edits. typed: the after words, one per edit (None asks)."""
        f = f or self.current()
        if f is None or not f.get("edits") or f["kind"] in PB.KINDS:
            return None
        if typed is None:
            typed = ask_typed(self, f)
            if typed is None:
                return None
        base = f.get("suggested") if f.get("changed") else f["edits"]
        new = [F.edit_from(e, t) for e, t in zip(f["edits"], typed)]
        FX.set_changed(self._ws(), self.vol(), f, new)
        f["suggested"], f["edits"], f["changed"] = base, new, True
        diag.activity("first_use_fix_changed", n=len(new))
        return self.take(f)

    def back_to_suggested(self, f=None):
        f = f or self.current()
        if f is None or not f.get("changed"):
            return None
        FX.set_changed(self._ws(), self.vol(), f, None)
        f["edits"] = f.pop("suggested", f["edits"])
        f.pop("changed", None)
        self._share()
        self.fill()
        return f


def open_in_word(path):
    """The copy opened in Word (Windows); nothing in the tests."""
    if os.name == "nt" and not os.environ.get("AH_TEST"):
        try:
            os.startfile(path)                                 # noqa: S606  the user's own file, opened in Word
        except OSError:
            diag.swallowed()


def ask_typed(parent, f):
    """Change the fix...: each place's words after the fix, to edit. None when he cancels."""
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QPlainTextEdit
    d = QDialog(parent); d.setWindowTitle(f"Change the fix: {f['term']}"); d.resize(640, 160 + 90 * len(f["edits"]))
    v = QVBoxLayout(d)
    v.addWidget(D.label("Type the words as they should read after the fix. What you type goes in the copy as tracked "
                        "changes and is kept for this volume's next draft.", "muted"))
    boxes = []
    for e in f["edits"]:
        b = QPlainTextEdit(F.show(F.after(e))); b.setMaximumHeight(80); v.addWidget(b); boxes.append(b)
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); v.addWidget(bb)
    if d.exec() != QDialog.Accepted:
        return None
    return [b.toPlainText().replace("\n", " ") for b in boxes]


def open_drafts(page, path=None, volume=""):
    """The review by itself, on one draft (the tests, and a file that is in no volume's folder)."""
    w = DraftsCheck(page, path, volume)
    page.drafts_window = w
    return w
