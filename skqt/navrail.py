"""The menu as the effort's path (3.96.0; canvas "Navigation", boards 1 and 3; claude/stationkeeper-navigation-3.93.md):
the effort switcher at the top (start or switch, Efforts and Programs, My Work); the Dashboard and the steps (4.0.0: six),
each with what is left (done, a count, next, a date); Team and Settings at the foot; Ctrl+K goes to any page or tool by
name. Inside the Shred step its tabs are a visual stepper with counts (4.0.0: Extract, Requirements, Acros & Abs, Acro List) and
its other pages are ways to see it (Our structure, List, Sort, L to M, Coverage). Every page in a step ends with
one next step (the bar at the bottom). navsteps holds the rules; nothing leaves the PC."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import diag
import shredwords as SW
import navsteps as NS
from . import design as D

RAIL_HEAD = "Effort"           # 4.50.0: the first group, under THE EFFORT'S PATH (THE PROGRAM while a program is open)
TECH_EDIT = "Technical Editing"             # 4.229.0 (TE1); MP1: one Effort entry by this name, its three pages tabs
FORMATTING = "Standards and Formatting"      # 4.46.0 (decision 71): the menu group that holds Templates, Page Layout, Styles, Quick Parts
# 4.175.0 (RA1; his words of 2026-12-10 16:07 MT, claude/stationkeeper-the-record-and-the-app-direction.md, 5a): the two
# labels of 4.126.0 (The customer's ask, Our response) are gone. Documents sits under Overview; a thin line with no
# words parts the two from the tools below. MP1 (claude/stationkeeper-effort-menu-direction.md section 6, call b): the line
# moved; it parts his pillars (Overview to Technical Editing) from Drafts, Redlining and Submit
LINE_BEFORE = "drafts"

# the Shred step's ways to see it: (page, label, the Shred page's own view or None). 4.0.0: the Matrix is Matrix & Outline's
VIEWS = (("assign", "On the page", None), ("shredlist", "As a table", None))   # 4.54.0 (decision 62): one Shred, two views   # 4.3.0: placing, L to M and
VIEW_OF = {"assign": "assign", "shredlist": "shredlist"}  # Coverage: Matrix & Outline
# 4.0.0: the Shred step's tabs as a stepper: (page, label)
CHIPS = (("subpass", "Submission Formatting Requirements"), ("comppass", "Compliance"), ("delivpass", "Deliverables"), ("assign", "Requirements"), ("requirements", "Submission Checklist"), ("evalcrit", "Evaluation Criteria"), ("acronyms", "Acronyms"))
CHIP_OF = {"acrlist": "acronyms", "lists": "acronyms"}   # 4.1.0: no Extract; Rules & Dates and Evaluation moved in; the Acro List
                                                          # opens from Acros & Abs
STEP_TITLES = {"home": ("Overview", "Where the effort is, what is left, and your next step"),
               "library": ("Documents", "The solicitation package: complete, current and readable"),
               "assign": ("Shred", "What every piece of the customer's text is, and its acronyms"),
               "matrix": ("Matrix", "What we answer, and where in our structure"),
               "outline": ("Outline", "The structure of our response"),
               "techedit": (TECH_EDIT, "Copy review, the style sheet and readability, to Chicago style"),   # MP1
               "graphicsreview": ("Graphics Review", "Authors mark up the effort's graphics; designers resolve and upload new versions"),   # 4.285.0
               "deliverables": ("Submit", "Everything that goes back to the customer, checked before it goes, and after"),   # MP1
               "setups": ("Setup", "Who writes what, when and how long; the setup in Word"),
               "authors": ("Authors", "Who has what out, what is back and what is late"),
               "drafts": ("Drafts", "The team's drafts read back: where each section stands"),
               "finalcheck": ("Submission Check", "Everything done so far, checked before it goes"),
               "redline": ("Redlining", "A customer's document as a Word file to mark up and return"),
               "tools": ("Quick tools", "Any tool on any file, with no effort needed; and what is not filed yet"),
               "calendar": ("Calendar", "The month, the day's list and the next dated things"),
               "tasks": ("Tasks", "This effort's tasks by gate, and yours across efforts"),
               "graphics": ("Graphics", "Every graphic, the customer's and ours: its version, its words read, its acronyms swept")}


class ClickFrame(QFrame):
    """A card or chip that opens something when clicked (a frame, so its layout sets its size)."""
    from PySide6.QtCore import Signal
    clicked = Signal()

    def __init__(self, name):
        super().__init__()
        self.setObjectName(name); self.setCursor(Qt.PointingHandCursor)
        from .motion import lift                     # 4.241.0 (LF2): a card that opens something lifts on hover
        lift(self)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(e)

    def click(self):
        self.clicked.emit()


def _circle(n, state, t):
    if state == "done":
        return f"background:{t['rail_done']};color:{t['rail_done_text']};border:none;"
    if state == "now":
        return f"background:{t['rail_sel_bar']};color:{t['rail_now_text']};border:none;"
    return f"background:transparent;color:{t['rail_text']};border:2px solid {t['rail_ring']};"


SUB = {}   # 4.25.5: Graphics; 4.27.1           # 4.12.0: a menu entry that sits under another (Redline under Documents), indented


class StepButton(QPushButton):
    """A menu entry: its icon and its name (4.258.0, AM1: what is left is in its tip, not beside the name; collapsed, only
    the icon shows and the name is in the tip)."""
    def __init__(self, key, text, n=None):
        super().__init__(text.replace("&", "&&"))
        self.key, self.n, self.name, self.mini = key, n, text, False
        self.left = self.role_tip = self.stage_tip = self.beta_tip = ""
        from . import railicons as RI
        t = D.tokens()
        self.setIcon(RI.icon(key, t["rail_text"], t["rail_active_text"])); self.setIconSize(QSize(RI.SIZE, RI.SIZE))
        self.setObjectName("rail"); self.setCheckable(True)
        self.setProperty("path", n is not None)
        if n is not None:
            self.setStyleSheet("QPushButton#rail { padding-left: 42px; }")
        elif key in SUB:                                       # 4.12.0: under its entry, past the step numbers
            self.setStyleSheet("QPushButton#rail { padding-left: 58px; font-size: 12px; }")
            self.setToolTip(f"Part of {SUB[key]}")
        h = QHBoxLayout(self); h.setContentsMargins(8, 0, D.SPACE["m"], 0); h.setSpacing(0)
        self.circle = QLabel("◎" if key == "home" else str(n or "")); self.circle.setFixedSize(24, 24)
        self.circle.setAlignment(Qt.AlignCenter); self.circle.setObjectName("railStepNo")
        self.circle.setVisible(n is not None)
        h.addWidget(self.circle, 0, Qt.AlignVCenter); h.addStretch(1)
        self.badge = QLabel(""); self.badge.setObjectName("railBadge"); self.badge.setVisible(False)
        h.addWidget(self.badge, 0, Qt.AlignVCenter)
        self.stage_dot = QLabel(); self.stage_dot.setFixedSize(8, 8); self.stage_dot.setVisible(False)
        h.addWidget(self.stage_dot, 0, Qt.AlignVCenter)
        self.set_state("later", "")

    def set_mini(self, on):
        """Collapsed to its icon (the name in its tip) or opened with its name."""
        self.mini = bool(on)
        self.setText("" if self.mini else self.name.replace("&", "&&"))
        self.setProperty("mini", self.mini)
        self.setStyleSheet("QPushButton#rail { padding: 7px 0px; text-align: center; }" if self.mini else "")
        self.stage_dot.setVisible(not self.mini and bool(self.stage_tip))
        self.tip()

    def tip(self):
        """The entry's tip: its name when collapsed, what is left on it, then why it is greyed or holds the stage's tools."""
        head = (f"{self.name}: {self.left}" if self.left else self.name) if self.mini else self.left
        self.setToolTip("\n".join(x for x in (head, self.beta_tip, self.role_tip, self.stage_tip) if x))

    def set_state(self, state, badge):
        t = D.tokens()
        self.state = state
        if self.key == "home":
            self.circle.setStyleSheet(f"QLabel#railStepNo{{border:2px solid {t['rail_sel_bar']};border-radius:12px;color:{t['rail_sel_bar']};"
                                      "font-size:11px;font-weight:700;background:transparent;}")
        else:
            self.circle.setStyleSheet("QLabel#railStepNo{border-radius:12px;font-size:11px;font-weight:700;" + _circle(self.n, state, t) + "}")
        col = {"done": t["rail_ok"], "now": t["rail_go"]}.get(state, t["rail_dim"])    # 4.240.0: waiting on you, orange
        # 4.29.3 (Nicholas 2026-11-13 11:06): Documents carries no count in the menu (new files are said on Documents
        # itself), and a word that would run over the entry's name is left off; the entry's tip still says it.
        if self.key == "library" and badge != "done":
            badge = ""
        # 4.258.0 (AM1, his C30 and C31 of 2026-12-16: "No other text in thes emenu items other than the menu label and
        # its icon"): what is left goes to the entry's tip; the badge stays empty
        self.left = badge or ""
        self.badge.setText(""); self.badge.setVisible(False)
        self.tip()
        self.badge.setStyleSheet(f"QLabel#railBadge{{color:{col};font-size:11px;background:transparent;}}")


def _rule(rv):
    rule = QFrame(); rule.setFixedHeight(1); rule.setStyleSheet(f"background:{D.tokens()['rail_rule']};"); rv.addWidget(rule)
    return rule


def build(w, rv, rail, beta):
    """The menu's entries into the rail's layout; w.step_btns maps each entry to its button. 4.60.0: Quick tools, a
    line, the effort switcher and the effort's pages (no numbers, no heading), a line, Standards and Formatting under
    its heading, then Settings at the bottom."""
    w.steps_now = []
    w.group_heads, w.group_items, w.menu_line = {}, {}, None
    for group, items in rail:
        th = None
        if group == RAIL_HEAD:
            _rule(rv); rv.addWidget(w.rail_effort)
        elif group == FORMATTING:
            _rule(rv)
            th = QLabel(group.upper()); th.setObjectName("railPathHead")
            th.setStyleSheet(f"QLabel#railPathHead{{color:{D.tokens()['rail_group']};font-size:11px;letter-spacing:1px;padding:10px 6px 2px 6px;background:transparent;}}")
            rv.addWidget(th)
        elif group == "Settings":
            rv.addStretch(1); _rule(rv)
        w.group_heads[group] = th
        w.group_items[group] = []
        for key, text in items:
            b = StepButton(key, text, None)
            if key in beta:
                b.beta_tip = "Beta: still being proven on real documents"; b.tip()
            b.clicked.connect(lambda _=False, k=key: w.rail_go(k))
            w.steps.addButton(b); w.step_btns[key] = b
            if group == RAIL_HEAD and key == LINE_BEFORE:
                w.menu_line = _rule(rv)
            rv.addWidget(b); w.group_items[group].append(b)
    hint = QLabel("Ctrl+K  Go to any page or tool"); hint.setObjectName("railHint")
    hint.setStyleSheet("QLabel#railHint{color:#8EA2BD;font-size:11px;padding:4px 10px;background:transparent;}")
    rv.addWidget(hint)
    w.rail_hint = hint
    from .motion import rail_marker                 # 4.241.0 (LF2): the marker slides to the item picked
    w.rail_marker = rail_marker(rv.parentWidget(), w.steps)


NS_NUM = {k: i for i, (k, _n, _w) in enumerate(NS.STEPS, 1)}


def refresh_steps(w, force=False):
    """What is left on each step, in the menu (and for the bar at the bottom and the Dashboard). Worked out again at
    most every two seconds while the same effort is open, unless forced."""
    import time
    key = (w.effort_name if w.ws is not None else "", id(w.review.M) if getattr(w, "review", None) is not None else 0)
    last = getattr(w, "_steps_at", None)
    if not force and last and last[0] == key and time.monotonic() - last[1] < 2.0:
        return w.steps_now
    w._steps_at = (key, time.monotonic())
    sts = []
    w.path_facts = None
    if w.ws is not None:
        try:
            acr = None
            ses = getattr(getattr(w, "acronym_page", None), "session", None)
            w.acr_later = {}
            if ses is not None:
                c = ses.counts()
                import acrlater as LT                # 4.56.0: a term marked Later is not to decide; named by its reason
                by = LT.counts(ses)
                acr = max(0, c.get("choice", 0) + c.get("candidate", 0) - sum(by.values()))
                w.acr_later = by
            import menufocus as MF
            from .modes import settings
            f = NS.facts(w.ws, w.effort_path, w.review.M if w.review is not None else None, acr,
                         drafts_on="drafts" not in MF.hidden(settings()))
            sts = NS.steps(f)
            w.path_facts = f
        except Exception:  # noqa: BLE001  the menu must never stop the window
            diag.swallowed()
    w.steps_now = sts
    by = {s["key"]: s for s in sts}
    for key, b in w.step_btns.items():
        s = by.get(key)
        b.set_state(s["state"] if s else "later", NS.menu_badge(s) if s else "")
    return sts


def refresh_access(w, rail_of, members):
    """Grey (or hide, when the person asked) the entries that are not for this person's role."""
    import roleaccess as RA
    import menufocus as MF
    from .modes import settings
    prof, _src = w.profile()
    hide = bool((settings() or {}).get("hide_other_roles"))
    aside = MF.hidden(settings())
    from . import programsview as PV                                # 4.50.0: a program never shows the effort's steps
    prog = PV.is_open(w)
    aside = set(aside) | (set(PV.PG.OUT) if prog else set()) | until_work(w)
    head = getattr(w, "group_heads", {}).get(RAIL_HEAD)
    for key, b in w.step_btns.items():
        keys = [k for k in members(key) if k not in RA.ALWAYS] or members(key)   # 4.283.0: an always-open view (Shred's list) no longer lights an entry
        ok = any(RA.allowed(prof, k) for k in keys)
        b.setProperty("offrole", not ok)
        b.style().unpolish(b); b.style().polish(b)
        b.role_tip = "" if ok else f"For {', '.join(RA.roles_for(key))}. Your role here: {prof}."; b.stage_tip = ""; b.tip()
        b.setVisible((ok or not hide) and key not in aside)
    if head is not None:                                            # 4.52.0: it sits above Overview; shown with any entry but it
        head.setVisible(any(not b.isHidden() for b in w.group_items.get(RAIL_HEAD, []) if b.key != "home"))
    line = getattr(w, "menu_line", None)                            # 4.175.0: the line goes with either side of it (MP1: above Drafts)
    if line is not None:
        items = w.group_items.get(RAIL_HEAD, [])
        at = next((i for i, b in enumerate(items) if b.key == LINE_BEFORE), -1)
        line.setVisible(at > 0 and any(not b.isHidden() for b in items[:at]) and any(not b.isHidden() for b in items[at:]))
    for grp in (FORMATTING,):                                        # 4.28.0: a heading goes when none of its entries show (MP1: no Technical Editing heading)
        th = getattr(w, "group_heads", {}).get(grp)
        if th is not None:
            th.setProperty("wanted", any(not b.isHidden() for b in w.group_items[grp]))
            th.setVisible(th.property("wanted") and not getattr(w, "rail_mini", False))   # 4.258.0: no heading collapsed
    refresh_stage_tools(w, rail_of, prof)
    refresh_steps(w)
    return prof


def until_work(w):
    """4.60.0 (Nicholas 2026-11-23: "I don't want them to disappear or appear just because an effort has been created"):
    no entry waits for work any more. With nothing open an effort's page says so and offers the way in."""
    return set()


def refresh_stage_tools(w, rail_of, prof=None):
    """The entries holding the tools the effort's stage needs get a dot in the stage's color; the effort and its stage
    show in the switcher at the top of the menu."""
    import roleaccess as RA
    import stagecolors as SC
    from .modes import settings
    st = settings() or {}
    tools, color, name = [], "", ""
    from . import programsview as PV                                # 4.50.0: a program has no stages
    prog = PV.is_open(w)
    quick = w.ws is not None and __import__("quickhomes").is_quick(w.efforts, w.effort_name)   # 4.93.0: kept under its file's name
    w.rail_effort.cap.setText("Quick work" if quick else "Working on")      # 4.294.0 (PB-A): an effort or a program
    if prog:
        name = "Program"
    elif quick:
        name = "Not an effort yet"
    elif w.ws is not None:
        try:
            import effortrec as _R
            r = _R.Record(w.ws.root)
            cur = r.stages[r.index()]
            color, name = SC.color_of(cur, r.index()), cur["name"]
            if st.get("stage_tools", True):
                tools = list(dict.fromkeys(rail_of.get(k, k) for k in RA.stage_tools(cur)))
                tools = [k for k in tools if k in w.step_btns]
        except Exception:  # noqa: BLE001
            diag.swallowed()
    w.rail_effort.set(w.effort_name if w.ws is not None else "", name, color)
    w.stage_tools_now = tools
    for k, b in w.step_btns.items():
        on = k in tools
        b.stage_dot.setVisible(on and not b.mini)
        b.stage_dot.setStyleSheet(f"background:{color};border-radius:4px;" if on else "")
        b.stage_tip = f"Tools for {name} are here." if on else ""; b.tip()
    return tools


# ------------------------------------------------------------------ inside a step: the stepper, the views, the bar
class Stepper(QWidget):
    """The Shred step's tabs as steps (4.0.0; Review's until 3.98.0): each with its name and a count (4.46.0: no number); done ones
    in green, the current outlined."""
    def __init__(self, w):
        super().__init__()
        self.w = w
        from .adaptive import FlowLayout
        from PySide6.QtWidgets import QSizePolicy
        fl = FlowLayout(self, 10); fl.setContentsMargins(0, 6, 0, 6)       # the views wrap under the steps when narrow
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.chips = {}
        for i, (k, label) in enumerate(CHIPS, 1):
            steps = QWidget(); h = QHBoxLayout(steps); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(0)   # 4.82.0: each step wraps by
            fl.addWidget(steps)                                                                             # itself: seven do not fit one row
            if i > 1:
                ln = QFrame(); ln.setFixedSize(18, 2); ln.setObjectName("stepLine"); h.addWidget(ln, 0, Qt.AlignVCenter)
                self.chips[k + ":line"] = ln
            b = ClickFrame("stepChip")
            bl = QHBoxLayout(b); bl.setContentsMargins(8, 3, 10, 3); bl.setSpacing(6)
            no = QLabel(""); no.setFixedSize(8, 8); no.setObjectName("stepNo")   # 4.46.0 (decision 16): no number, they are ways to see the shred, not steps; the mark keeps the state's color
            nm = QLabel(label); nm.setObjectName("stepName")
            ct = QLabel(""); ct.setObjectName("stepCount")
            for x in (no, nm, ct):
                bl.addWidget(x); x.setAttribute(Qt.WA_TransparentForMouseEvents)
            b.no, b.nm, b.ct = no, nm, ct
            b.clicked.connect(lambda key=k: w.go(key))
            h.addWidget(b); self.chips[k] = b
        see = QWidget(); vh = QHBoxLayout(see); vh.setContentsMargins(0, 0, 0, 0); vh.setSpacing(8)
        vh.addWidget(D.label("See it as", "muted", wrap=False))
        fl.addStretch(); fl.addWidget(see)
        self.views = {}
        seg = QFrame(); seg.setObjectName("viewSeg"); sh = QHBoxLayout(seg); sh.setContentsMargins(0, 0, 0, 0); sh.setSpacing(0)
        for k, label, _v in VIEWS:
            b = QPushButton(label); b.setCheckable(True); b.setObjectName("viewBtn"); b.setCursor(Qt.PointingHandCursor)
            b.setToolTip({"assign": "The customer's pages, each piece boxed",
                          "shredlist": "Every piece as a row that sorts by type, section or page; a type can be set here too"}[k])
            b.clicked.connect(lambda _=False, key=k: self.see(key))
            sh.addWidget(b); self.views[k] = b
        vh.addWidget(seg)

    def see(self, key):
        """A way to see the shred: on the page or as a table (4.54.0; 4.3.0: placing is Matrix & Outline's). From the table,
        the page opens on the table's piece."""
        lp = getattr(self.w, "shredlist_page", None)
        ok = lp.open_current() if key == "assign" and lp is not None and self.w.stack.currentWidget() is lp and lp.ids() else self.w.go(key)
        if key == "assign" and ok is not False:
            self.show_for("assign")
        return ok

    def view_now(self, step):
        return VIEW_OF.get(step)

    def _deliv(self):
        """The Deliverables pass: how many deliverables came from marks in the Shred."""
        try:
            import delivmark as DM, effortrec as RR
            n = DM.count(RR.Record(self.w.ws.root)) if getattr(self.w, "ws", None) is not None else 0
        except Exception:  # noqa: BLE001
            n = 0
        return (f"{n} on the list" if n else "none marked", "done" if n else "todo")

    def counts(self):
        f = getattr(self.w, "path_facts", None) or {}
        r = f.get("reqs")
        acr = f.get("acronyms") or 0
        tot = f.get("acr_total") or 0
        rv = getattr(self.w, "review", None)
        by = {}
        if rv is not None:                           # 4.1.0: the pieces on Rules & Dates and Evaluation
            import shredtypes as ST
            by = ST.counts(rv.M.items)[1]
        nr, ne = by.get("rule", 0) + by.get("date", 0), by.get("evaluation", 0)
        ns = sum(1 for m in (rv.M.setup.get("struct_marks") or {}).values() if m.get("level") in ("volume", "h1", "h2", "h3")) if rv is not None and isinstance(getattr(rv.M, "setup", None), dict) else 0
        nreq = rv is not None and isinstance(getattr(rv.M, "setup", None), dict) and rv.M.setup.get("struct_closed")
        return {"structpass": (f"{ns} marked" if ns else "not required" if nreq else "none marked", "done" if ns or nreq else "todo"),   # 4.70.0; 4.71.0
                "comppass": ((lambda k: (f"{k} in the matrix" if k else "none marked", "done" if k else "todo"))(by.get("requirement", 0) + by.get("instruction", 0) + by.get("evaluation", 0))),   # 4.72.0
                "delivpass": self._deliv(),                                      # 4.76.0
                "subpass": (lambda k: (f"{k} on the calendar" if k else "none marked", "done" if k else "todo"))(
                    __import__("keydatemark").count(rv.M) if rv is not None and isinstance(getattr(rv.M, "setup", None), dict) else 0),   # 4.82.0
                "assign": (SW.left(r["undecided"]) if r else SW.NONE,
                           "warn" if r and r["undecided"] else "done" if r else "todo"),
                "requirements": (f"{nr} from the shred" if nr else "none from the shred", "done" if nr else "todo"),
                "evalcrit": (f"{ne} from the shred" if ne else "none from the shred", "done" if ne else "todo"),
                "acronyms": (__import__("acrlater").words(acr, getattr(self.w, "acr_later", {})) if acr or any(getattr(self.w, "acr_later", {}).values())
                             else f"{tot} in the list" if tot else "not scanned", "warn" if acr else "done" if tot else "todo")}

    def show_for(self, step):
        t = D.tokens()
        step = CHIP_OF.get(step, step)
        cur = "assign" if step in VIEW_OF else step if step in self.chips else "assign"
        cs = self.counts()
        for k, _l in CHIPS:
            b = self.chips[k]
            text, st = cs[k]
            b.ct.setText(text)
            if k == cur:
                fg, bg, bd = t["accent"], t["accent_soft"], f"2px solid {t['accent']}"
            elif st == "done":
                fg, bg, bd = t["ok"], t["ok_soft"], "2px solid transparent"
            elif st == "warn":
                fg, bg, bd = t["warn"], t["warn_soft"], "2px solid transparent"
            else:
                fg, bg, bd = t["muted"], t["surface2"], "2px solid transparent"
            b.setStyleSheet(f"QFrame#stepChip{{background:{bg};border:{bd};border-radius:6px;}}"
                            f"QLabel#stepName{{color:{fg};font-weight:600;background:transparent;}}"
                            f"QLabel#stepCount{{color:{t['muted']};font-size:11px;background:transparent;}}"
                            f"QLabel#stepNo{{background:{fg};color:{t['bg']};border-radius:4px;}}")
            ln = self.chips.get(k + ":line")
            if ln is not None:
                ln.setStyleSheet(f"background:{t['ok'] if st == 'done' else t['border_strong']};")
        view = self.view_now(step)
        for k, b in self.views.items():
            b.setChecked(k == view)
            b.setStyleSheet(f"QPushButton#viewBtn{{border:1px solid {t['border_strong']};border-left:none;padding:4px 10px;"
                            f"background:{t['surface']};color:{t['text']};font-size:11px;border-radius:0;min-height:22px}}"
                            f"QPushButton#viewBtn:checked{{background:{t['accent_soft']};color:{t['accent']};font-weight:600}}")
        first = self.views[VIEWS[0][0]]
        first.setStyleSheet(first.styleSheet().replace("border-left:none;", ""))
        return cur


class NextBar(QFrame):
    """Was the bar at the bottom of a page in a step (3.96.0). 4.29.1: it shows on no step."""
    def __init__(self, w):
        super().__init__()
        self.w = w
        self.setObjectName("nextBar"); self.setFixedHeight(54)
        t = D.tokens()
        D.themed(self, lambda t: f"QFrame#nextBar{{background:{t['surface']};border-top:1px solid {t['border']};}}")
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["xl"], 0, D.SPACE["xl"], 0); h.setSpacing(D.SPACE["m"])
        self.left = D.label("", "muted"); self.left.setMinimumWidth(80); h.addWidget(self.left, 1)
        self.when = D.label("When this is done", "muted", wrap=False); h.addWidget(self.when)
        self.btn = D.button("", "primary", lambda: self.go())
        h.addWidget(self.btn)
        self.target = ""
        self.setVisible(False)

    def show_for(self, step, rail_of):
        """4.29.1 (Nicholas 2026-11-13 answer 10): no bar under any step. The menu says what is left on each step and
        holds every step; the bar repeated both."""
        self.setVisible(False)
        return None

    def go(self):
        return self.w.rail_go(self.target) if self.target else None
