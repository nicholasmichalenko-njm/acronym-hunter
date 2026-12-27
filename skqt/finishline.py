"""The finish line in each tool (4.299.0, BD-B; claude/stationkeeper-where-things-stand-direction.md): one line under the page
title says where the tool's job stands ("In progress: 3 of 5 done on Draft 3"); a click opens "Complete means", the job's
list. The app ticks its own lines; a person ticks the by-eye ones, kept with their name and the draft. A proposal manager
can leave out a line that does not apply. Nothing here locks anything. What the lines are: donelist.py; what they hold:
donefacts.py, and the effort's work record. Nothing leaves the PC.

JOB_OF {page: job}. FinishLine(window): show_for(step), refresh(), soon() (after a change, once the person pauses),
decided(left, total) (Decide's count, written a moment later so deciding stays fast)."""
import os

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtWidgets import QApplication, QCheckBox, QDialog, QFrame, QGridLayout, QMenu, QPushButton, QScrollArea, QVBoxLayout, QWidget

import diag
import donefacts as DF
import donelist as DL
import effortdata as ED
import roleaccess as RA
import techword as TW
import workrecord as WR
from . import design as D
from .titlecase import keep

JOB_OF = {"library": "documents", "assign": "shred", "matrix": "matrix", "outline": "setup", "setups": "setup",
          "acronyms": "acronyms", "acrlist": "acronyms", "draftacr": "acronyms", "techedit": "techedit", "audit": "formatting",
          "graphicsreview": "graphics", "redline": "redline", "rcheck": "redline", "exceptions": "redline",
          "deliverables": "submit", "finalcheck": "submit"}
TONE = {DL.COMPLETE: "ok", DL.IN_PROGRESS: "warn", DL.LOOK_AGAIN: "accent", DL.WAITING: "muted", DL.NOT_STARTED: "muted"}
TITLE, SAYS = "Complete means", "Ticks itself as you work. A new draft unticks only what it changed."
LEAVE = "Leave out a line"
WIDE = 560                                               # px of words before they are cut in the middle
PAUSE = 800                                              # ms after the last change


class FinishLine(QPushButton):
    def __init__(self, main):
        super().__init__("")
        self.main, self.step, self.s, self.panel, self._due, self._work = main, "", None, None, None, None
        self.setObjectName("finishLine"); self.setCursor(Qt.PointingHandCursor); self.setFlat(True)
        self.setToolTip("What complete means for this tool, and what is left")
        keep(self)                                       # a state and a draft's name, as written
        self._style()
        self.clicked.connect(lambda _c=False: self.open())
        self.timer = QTimer(self, singleShot=True, interval=PAUSE, timeout=self._paused)
        QApplication.instance().aboutToQuit.connect(self.flush)
        self.setVisible(False)

    def _style(self):
        tone = TONE.get((self.s or {}).get("state"), "muted")
        D.themed(self, lambda t, k=tone: f"QPushButton#finishLine{{border:none;background:transparent;color:{t[k]};text-align:left;"
                                         f"padding:1px 0;font-weight:600}}QPushButton#finishLine:hover{{text-decoration:underline}}"
                                         f"QPushButton#finishLine:focus{{border-bottom:2px solid {t[k]}}}")

    # ------------------------------------------------------------ which job, on what
    def job(self):
        h = self.main
        if getattr(h, "ws", None) is None or not getattr(h, "effort_name", ""):
            return None
        if __import__("skqt.programsview", fromlist=["x"]).is_open(h):    # a program has no proposal to finish
            return None
        return JOB_OF.get(self.step)

    def draft(self):
        return self.draft_of(self.step)

    def draft_of(self, step):
        """The draft the page is on, for a job done draft by draft."""
        h = self.main
        return {"techedit": lambda: h.techedit_page.draft.currentData(), "audit": lambda: h.audit_page.shown_path()}[step]() or ""

    def listing(self):
        """The effort's acronym list as the Acronyms page holds it now, or None (then it is read from its file)."""
        L = getattr(getattr(getattr(self.main, "acronym_page", None), "session", None), "effort", None)
        same = L is not None and os.path.normcase(L.path or "") == os.path.normcase(getattr(self.main, "effort_path", "") or "")
        return L if same else None

    def me(self):
        from .modes import settings
        return ((settings() or {}).get("my_name") or "").strip() or None

    def read(self):
        """(record, place, status), or None when this page has no line now."""
        job = self.job()
        if job is None:
            return None
        ws, h = self.main.ws, self.main
        rec, place = WR.Record(ws), None
        if job in DL.BY_DRAFT:
            path = self.draft()
            if not path:
                return None
            place = WR.where(ws, path)
            facts = DF.by_draft(job, ws, rec, place, path, DF.customer_rows(ws)) if job == "formatting" else {}
            if getattr(h, "effort_path", None):             # 4.341.0 (TW-3): what was done in Word since the draft was read
                facts = dict(facts, **TW.facts(ED.folder(h.effort_path), job, path, place))
        else:
            facts = DF.facts(job, ws, getattr(h, "effort_path", "") or "", h.review.M if h.review is not None else None,
                             self.listing() if job == "acronyms" else None)
        self.basis = facts.get("basis") or {}
        return rec, place, DL.status(job, facts, rec, place, DL.left_out(ws))

    # ------------------------------------------------------------ showing it
    def show_for(self, step):
        self.flush()
        self.step = step
        if self.panel is not None:
            self.panel.close()
        return self.refresh()

    def refresh(self):
        try:
            got = self.read()
        except Exception:  # noqa: BLE001  a line that cannot be read is not shown; the page works on
            diag.swallowed()
            got = None
        self.s = got[2] if got else None
        if got:
            rec, place, s = got
            DL.remember(rec, s["job"], s, place)
            self.setText(self.fontMetrics().elidedText(s["says"], Qt.ElideMiddle, WIDE) + "  ▾")   # a long file name
            self.setToolTip(s["says"] + "\nClick for what complete means and what is left"); self.setAccessibleName(s["says"] + ". Open what complete means")
            self._style()
            self._board(s, place)
        self.setVisible(bool(got))
        __import__("skqt.nextline", fromlist=["x"]).show(self.main, self.step)       # 4.313.0 (G12): the job here has nothing left
        if self.panel is not None and self.panel.isVisible() and got:
            self.panel.fill(got[2])
        return self.s

    def _board(self, s, place):
        """4.302.0 (BD-C): the board's row and the menu's words say what this line says."""
        import standboard as SB
        from . import navrail as NR
        b = getattr(self.main, "board", None)
        if b is not None:
            SB.put(b, s, place["doc"] if place else "")
            NR.show_left(self.main)

    def worked(self, step=None):
        """4.302.0 (BD-C): the person did some work here: the board's orange button comes back to it. step: the page the
        work was on, when it can end after the person has left it."""
        job = self.job()
        if job is not None and step in (None, self.step):
            self._work = (self.main.ws, job, self.step, self._draft_now(job))

    def _draft_now(self, job):
        """4.356.0 (D58, 15): the draft worked on, told as it is worked on: the effort may close before the place is kept."""
        try:
            return self.draft_of(self.step) if job in DL.BY_DRAFT else ""
        except Exception:  # noqa: BLE001  the place is kept without its draft
            diag.swallowed()
            return ""

    def _keep_work(self):
        got, self._work = self._work, None
        if not got:
            return
        import sincelast
        import standboard as SB
        from . import standcard as SC
        ws, job, step, draft = got
        at = {"job": job}
        try:
            if ws is self.main.ws:
                at.update(SC.place(self.main, step))
            if draft:
                at["doc"] = WR.where(ws, draft)["doc"]
            SB.worked(ws, self.me() or sincelast.me(), at)
        except Exception:  # noqa: BLE001
            diag.swallowed()

    def soon(self, work=True):
        """Something the lines count changed: read again once the person pauses. work: the person changed it."""
        if work:
            self.worked()
        if self.isVisible() or self._due:
            self.timer.start()

    def _paused(self):
        self.flush()
        self.refresh()

    def decided(self, left, total, docs=None):
        """docs (4.302.0): asked for {document: [left, total]} when the count is written."""
        if self.job() == "acronyms" and total:
            self._due = (self.main.ws, left, total, docs)
            self.timer.start()

    def flush(self):
        due, self._due = self._due, None
        if due:
            try:
                ws, left, total, docs = due
                rec = WR.Record(ws)
                was = ((rec.job("acronyms", DL.EFFORT) or {}).get("lines") or {}).get("decided")
                if DF.decided(rec, left, total, self.me(), docs() if docs else None) and was:
                    self.worked()                        # a count that moved is work; the first one read is not
            except Exception:  # noqa: BLE001
                diag.swallowed()
        self._keep_work()

    # ------------------------------------------------------------ the list
    def open(self):
        if self.refresh() is None:
            return None
        self.panel = Panel(self)
        self.panel.fill(self.s)
        self.panel.adjustSize()
        self.panel.move(self.mapToGlobal(QPoint(0, self.height() + 4)))
        self.panel.show()
        return self.panel

    def tick(self, line, on, part="", basis=None):
        rec, place, s = self.read()
        ok = DL.tick(rec, s["job"], line, on, place, basis if part else self.basis.get(line), self.me(), part)
        if not ok:
            self.main.status(NOT_KEPT)
        if ok and part and s["job"] == "shred":            # 4.325.0: Shred's own check box is the same tick
            try:
                DF.mark_shredded(self.main.ws, part, on); self.main.assign_page.show_queue()
            except Exception:  # noqa: BLE001  4.329.0: the tick is kept; Shred reads it at its next refresh
                diag.swallowed()
        self.worked(); self._keep_work()
        diag.activity("done_line_ticked", n=int(bool(on)))
        self.refresh()
        return ok

    def may_leave_out(self):
        return self.main.profile()[0] in (RA.PM, RA.ADMIN)

    def leave_out(self, line, on=True):
        if self.s is None or not self.may_leave_out():
            return False
        DL.leave_out(self.main.ws, self.s["job"], line, on)
        self.refresh()
        return True


NOT_KEPT = "The effort's work record cannot be written now, so the tick was not kept. Try again in a moment."


def shredded(host, file, on):
    """A document ticked on Shred: the line under the title and the board hold the same tick (4.325.0)."""
    line = getattr(host, "finish_line", None)
    try:
        rec = WR.Record(host.ws)
        DF.shredded(rec, host.ws, file, on, line.me() if line is not None else None)
        if not rec.saved:                                  # 4.329.0: said, as the line under the title says it
            host.status(NOT_KEPT)
        if line is not None:
            line.soon()
    except Exception:  # noqa: BLE001  the check box holds its own mark, which the line reads too
        diag.swallowed()


class Panel(QDialog):
    """The list, under the line. It closes when a click lands outside it."""

    def __init__(self, line):
        super().__init__(line.main, Qt.Popup)
        self.line = line
        self.setObjectName("finishPanel"); self.setMinimumWidth(520)
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["l"], D.SPACE["m"], D.SPACE["l"], D.SPACE["m"]); v.setSpacing(D.SPACE["s"])
        v.addWidget(D.label(TITLE, "title", wrap=False)); v.addWidget(D.label(SAYS, "muted", wrap=False))
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); v.addWidget(self.scroll, 1)
        self.b_leave = D.button(LEAVE, "ghost", lambda: self.leave_menu(), "A line that does not apply to this effort is not counted")
        v.addWidget(self.b_leave, 0, Qt.AlignLeft); self.b_leave.setVisible(line.may_leave_out())   # shown only once it is in the panel
        self.rows = {}

    def fill(self, s):
        """rows {line, or line:document: (the tick or mark, the words on the right)}"""
        body = QWidget(); g = QGridLayout(body); g.setContentsMargins(0, 0, D.SPACE["s"], 0)
        g.setHorizontalSpacing(D.SPACE["m"]); g.setVerticalSpacing(D.SPACE["s"]); g.setColumnStretch(1, 1)
        on = next((k for k, (m, _r) in self.rows.items() if m.hasFocus()), None)
        self.rows = {}
        for x in s["lines"]:
            parts = x.get("parts")
            self._row(g, x["line"], x["words"], x, tick=x["eye"] and x["counts"] and parts is None)
            for p in parts or [] if x["counts"] else []:
                self._row(g, f"{x['line']}:{p['key']}", p["name"], p, tick=True, part=p, line=x["line"])
            for says in (x.get("says") or [])[:4] + ([x["word"]] if x.get("word") and x["counts"] else []):
                g.addWidget(D.label(says, "muted"), g.rowCount(), 1, 1, 2)
        was = self.scroll.takeWidget()                   # the box just ticked is in it: let its click finish first
        if was is not None:
            was.hide(); was.deleteLater()
        self.scroll.setWidget(body)
        if on in self.rows:                              # the keyboard stays on the line it was on
            self.rows[on][0].setFocus()
        self.scroll.setMinimumHeight(min(body.sizeHint().height() + 4, 460))

    def _row(self, g, key, words, x, tick, part=None, line=None):
        r = g.rowCount()
        off = not x.get("counts", True)
        tone = "muted" if off else "ok" if x["done"] else "accent" if x["again"] else "warn"
        right = D.label(x["detail"], None, wrap=False); D.themed(right, lambda t, k=tone: f"color:{t[k]}")
        if tick:
            m = QCheckBox(words); m.setChecked(x["done"])
            m.toggled.connect(lambda on, li=line or key, p=part: self.line.tick(li, on, p["key"] if p else "", p["basis"] if p else None))
            g.addWidget(m, r, 1 if part else 0, 1, 1 if part else 2)
        else:
            m = D.label("–" if off else "✓" if x["done"] else "○", None, wrap=False); D.themed(m, lambda t, k=tone: f"color:{t[k]};font-weight:600")
            m.setAccessibleName("Not counted" if off else "Done" if x["done"] else "Not done")
            g.addWidget(m, r, 0, Qt.AlignTop)
            g.addWidget(D.label(words, "muted" if off else None), r, 1)
        g.addWidget(right, r, 2, Qt.AlignRight | Qt.AlignTop)
        self.rows[key] = (m, right)

    def leave_menu(self):
        s, m = self.line.s, QMenu(self)
        out = DL.left_out(self.line.main.ws).get(s["job"], [])
        for x in s["lines"]:
            a = m.addAction(x["words"]); a.setCheckable(True); a.setChecked(x["line"] in out)
            a.toggled.connect(lambda on, li=x["line"]: self.line.leave_out(li, on))
        self.menu = m
        m.popup(self.b_leave.mapToGlobal(QPoint(0, self.b_leave.height())))
        return m
