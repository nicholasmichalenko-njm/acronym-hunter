"""The Qt edition's main window (2.59.0): the effort (picked from the efforts on this PC, held with the same lock as
the tkinter edition), the steps of Compliance that are in Qt so far (Read RFP, Review), the status line, and autosave
of the compliance matrix two seconds after each change."""
import os
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QCompleter, QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
                               QMessageBox, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)
import diag
import compliance as C
import effort as E
import setupdoc as SD
import workspace as W
import assign_ops as AO
from . import design as D; from .navrail import FORMATTING   # 4.46.0: the menu group's name, kept in one place
from .readpage import ReadPage
from .assign import AssignPage
from .builder import BuilderPage          # 3.30.0: the Structure Builder (with the structure text inside)
from .prove import ProvePage
from .verifypage import VerifyPage
from .crosswalkpage import CrosswalkPage
from .matrixpage import MatrixPage
from .setuppage import SetupPage
from .homepage import HomePage
from .dashpage import DashPage
from .recordpage import RecordPage
from .reviewpage import ReviewPage
from .acronympage import AcronymPage
from .effortlistpage import EffortListPage
from .custdocs import DeliverablesPage, DocsPage, ImpactPage, RequirementsPage
from .comparepage import ComparePage
from .qapage import QAPage
from .keywordspage import KeywordsPage
from .exportallpage import ExportAllPage
from .settingspage import SettingsPage


# 4.0.0 (claude/stationkeeper-six-steps-plan-4.0.md, canvas "Six Steps"): six steps. Documents makes the package complete,
# current and readable; Shred says what every piece of the customer's text is; Matrix & Outline decides what we answer and
# where; Setup, Drafts (the team writes in Word; the app reads the drafts back) and Submit. Pages not yet rebuilt sit in
# the step they belong to (3.96.0: the menu is the effort's path; All Efforts, My Work and Quick tools are in the switcher).
def _WAU():
    return __import__("skqt.watchauto", fromlist=["x"])     # 4.25.1: the effort's own folder, watched


# 4.60.0 (Nicholas 2026-11-23, Layout 1; DECISIONS.md): the same menu with or without an effort open; no numbers
# 4.158.0 (QT2, claude/stationkeeper-acronyms-direction.md; his card of 2026-12-07, "Retire it, after programs get
# Acronyms"): Quick tools left the menu; the zones are four. Its loose-file tools are in the top bar's Tools menu
RAIL = [("Effort", [("home", "Overview"), ("library", "Documents"), ("assign", "Shred"), ("matrix", "Matrix"), ("outline", "Outline"),
                    ("setups", "Setup"), ("drafts", "Drafts"), ("acronyms", "Acronyms"), ("deliverables", "Deliverables"),
                    ("redline", "Redlining"), ("finalcheck", "Submission Check")]),   # 4.126.0 (S1): two halves, navrail.HALVES
        (FORMATTING, [("globalstd", "Global Standards"), ("rules", "Rules"), ("refs", "Team References"), ("templates", "Templates"),
                      ("formatstd", "Page Layout"), ("styles", "Styles"), ("designs", "Quick Parts")]),   # 4.126.0: Check a Draft, a Quick tool and a button on Drafts
        ("Settings", [("activity", "Effort Activity"), ("backup", "Effort Backup"), ("settings", "Settings")])]
STEP_KEYS = tuple(k for k, _t in RAIL[0][1] if k not in ("graphics", "deliverables", "redline", "outline", "authors", "acronyms"))   # the six steps navsteps counts, after Overview
SWITCHER = [("efforts", "All Efforts"), ("mywork", "My Work")]
# 3.16.0: one place per job. Pages that belong to a menu item are tabs under its title, never menu items of their own.
TABS = {"home": [("overview", "Overview"), ("custinfo", "Customer information"), ("calendar", "Calendar"), ("tasks", "Tasks"), ("meetings", "Meetings"), ("authors", "Authors")],   # 4.117.0 (M3)   # 4.61.0: the Overview is the at-a-glance page; Effort settings opens from it; Effort Activity is at the foot of the menu
        # 4.0.0: Changes (was Review's Compare) and Text check (was Review's Verify) are the documents' own
        "library": [("library", "List"), ("compare", "What changed"),   # 4.25.0: one list (All, Customer, Internal are chips on it)
                    ("custqa", "Customer Q&A"), ("datacalls", "Data calls")],   # 4.112.0: the Q&A log is a tab again (its button is gone)         # 4.1.0: Customer Q&A is a drawer; 4.2.0: Text check is Shred's Fix text
        # 4.0.0: Shred, a stepper (navrail.Stepper); List, Sort, Our structure, L to M and Coverage are ways to see it (no tab
        # repeats its step's name: claude/stationkeeper-steps-decisions-2026-11-10.md, 16)
        # 4.1.0: Rules & Dates (was the Dashboard's Submission Rules) and Evaluation (was Matrix & Outline's) are the shred's
        # 4.112.0 (SM1, his words of 2026-12-04): Shred is one page with one menu on the right; no tabs
        "outline": [("outline", "Outline"), ("structpass", "From the customer's document")],   # 4.115.0 (M1): Matrix has no tabs; 4.73.0: our structure is decided on Outline; 4.66.0 Assign; 4.67.0 Check (Coverage under its More); 4.69.0 the crosswalk under Matrix > More
        "redline": [("redline", "Prepare"), ("rcheck", "Check"), ("exceptions", "Exceptions")],   # 4.61.0: Redlining is an entry of its own again, with the effort's other work
        "setups": [("setups", "Setup"), ("effortfmt", "Effort Formatting"), ("studio", "Template Studio")],   # 4.29.1: it works on the open effort's volume
        "drafts": [("drafts", "Status"), ("techedit", "Edit"), ("reviews", "Color Reviews"),   # 4.114.0: the acronyms left for their own menu item
                   ("truth", "Wall of Truth"), ("markups", "Reviewer markups"), ("graphics", "Graphics")],   # 4.118.0 (M4): Graphics, off the menu
        # 4.114.0 (his words of 2026-12-05: "I think I need the menu item on the left specifically for acronyms abbreviations and
        # units back"): the customer's documents and our drafts, two tabs of one menu item, in the words of
        # claude/stationkeeper-acronyms-direction.md (its step AC1 adds Changes and The list, and takes Shred's group off)
        # 4.121.0 (AC1): The list is a tab of its own, with Found in (Customer, Our text, Our figure); 4.123.0 (AC3): Changes
        "acronyms": [("acronyms", "Decide"), ("acrlist", "List"), ("acrchanges", "Changes"), ("draftacr", "First use")],   # 4.169.0 (NT1; T1, T5a, T6): the steps of the job   # 4.25.3: a reviewer's commented PDF of a draft                # 4.4.0: Acronyms, each volume's draft against the list
        "finalcheck": [("finalcheck", "Report"), ("postsub", "After Submission"), ("keywords", "Keywords")],   # 4.91.0: the two older pages are where a report line opens (DETAIL)
        "templates": [("templates", "Templates"), ("tplprofiles", "From profiles"), ("profiles", "Effort Profiles")],   # 4.28.0, 4.28.2; 4.29.1: Template Studio is Setup's
        "audit": [("audit", "Audit"), ("applyword", "Apply in Word"), ("fixcopy", "Fix a Copy")]}   # 3.58.0  # 3.39.0: what the team needs from its own experts
HEAD_OF = {k: h for h, tabs in TABS.items() for k, _t in tabs}
HEAD_OF.update({k: "assign" for k in ("subpass", "comppass", "delivpass")})   # 4.112.0: the passes' keys open the one Shred
GONE = {"evalcrit": "assignto"}               # 4.112.0 (SM5): Evaluation Criteria is set on Matrix > Assign's M rows
ON_MATRIX = {"assignto": "all", "linkcheck": "unplaced"}   # 4.115.0 (M1): Assign and Check, once Matrix's tabs: Matrix, By requirement
DETAIL = {"finalcheck": ("qa", "checks", "requirements")}; HEAD_OF.update({"requirements": "finalcheck", "qa": "finalcheck", "checks": "finalcheck", "docs": "library", "impact": "library", "dashboard": "home", "place": "matrix", "prove": "matrix", "crosswalk": "matrix"})   # pages opened from inside another
REVIEW_VIEWS = ("shredlist",)          # 4.54.0: On the page and As a table; Accuracy and Theme tags are Quick tools
TOOL_PAGES = ("shredacc", "sort")
TEAM, TEMPLATES = ("rules", "audit", "refs"), ("styles", "designs", "formatstd", "templates")   # 4.28.0: the standards have their own group
# the menu entry each page lights up
ENTRIES = tuple(k for _g, items in RAIL for k, _t in items)
RAIL_OF = {k: h for k, h in HEAD_OF.items() if h in ENTRIES}
RAIL_OF.update({k: k for k in ENTRIES})
RAIL_OF.update({k: "assign" for k in REVIEW_VIEWS})
RAIL_OF.update({k: "assign" for k in TOOL_PAGES})                       # 4.158.0 (QT2): Themes and Accuracy are Shred's
RAIL_OF.update({k: "drafts" for k in ("audit", "applyword", "fixcopy")})   # 4.126.0 (S1): Check a Draft; 4.158.0: a button on Drafts
RAIL_OF.update({"storyboards": "setups", "setup": "setups", "structure": "setups", "exportall": "home", "lists": "acronyms",
                "acrlist": "acronyms", "verify": "assign", "record": "home", "home": "home", "place": "matrix", "prove": "matrix"})   # 4.1.0: the Acro List is part of Acros & Abs; 4.2.0: page by page check
RAIL_OF.update({"prodstd": "globalstd", "qpstd": "designs", "layoutstd": "formatstd", "team": "settings"})   # 4.60.0: Team defaults opens from Settings
MATRIX_UNDO = {"home", "reviews", "docs", "compare", "impact", "structure", "prove", "crosswalk", "matrix", "setup", "setups", "outline"}   # 3.18.2:
# pages that change the matrix (decisions, the structure, placements, setup) share its Undo steps; Review has its own
VIEWS = {}                     # 3.90.0 views of Review's maps; 4.3.0: place, crosswalk and prove are the Shred page (placemode)
BETA = {"fixcopy", "applyword"}                                  # 3.16.0: tools still being proven, marked Beta in the menu and on the page
STANDARDS = tuple(k for k, _t in RAIL[1][1])
GROUP_OF = {k: (FORMATTING if e in STANDARDS else "") for k, e in RAIL_OF.items()}   # 4.60.0: no step numbers; the group only for the standards
GROUP_OF.update({"settings": "", "efforts": "", "mywork": "", "tools": "", "team": ""})


def members(key):
    """The page keys a menu item holds: itself, or its tabs (Team: every team tool; Review: its views too)."""
    return [k for k, _t in TABS.get(key, [(key, "")])] + (list(REVIEW_VIEWS) if key == "assign" else [])


from .pagetitles import TITLES                    # 3.53.0: every page's title and line



def _relabel_record(root, mapping):
    """3.29.1: the effort record's captures and topics follow a section renamed, renumbered, moved or taken out."""
    import effortrec as RR
    import excerpts as EX
    import sectionnotes as SN                      # 3.83.0: notes pointed at a section follow it too
    rec = RR.Record(root)
    return EX.relabel(rec, mapping) + SN.relabel(rec, mapping)

class MainWindow(QMainWindow):
    def __init__(self, app, config_dir, version=""):
        super().__init__()
        with D.sheet_aside(app):                    # 4.59.4: built first, given its look once at the end (a much faster start)
            self._build(app, config_dir, version)

    def _build(self, app, config_dir, version=""):
        self.app = app
        self.config_dir = config_dir
        self.version = version
        self.efforts = E.Registry(os.path.join(config_dir, "efforts.json"))
        try:                                       # 2.86.0: default gate goals saved on this PC
            import effortrec as _ER
            _ER.load_default_goals(config_dir)
            import process as _PR                  # 2.93.0: the team's stages, gates and roles
            _PR.apply(config_dir)
            import doctypes as _DT                 # 2.94.0: the team's document types and initials
            _DT.apply(config_dir)
            import folderplan as _FP               # 2.95.0: the team's folders and file names
            _FP.apply(config_dir)
        except Exception:
            diag.swallowed()
        self.authors = self._load_authors(config_dir)          # 2.77.0: the one place names come from
        self.ws = None
        self.effort_name = ""
        self.effort_path = ""
        self.review = None
        self.presence_answer = None                # tests: "open" or "cancel"
        self.resize(1600, 1000)
        root = QWidget(); rh = QHBoxLayout(root); rh.setContentsMargins(0, 0, 0, 0); rh.setSpacing(0)
        # the navigation rail: areas of the app, the ones still in the classic window shown but not clickable
        rail = QWidget(); rail.setObjectName("railbox"); rail.setFixedWidth(232)
        rv = QVBoxLayout(rail); rv.setContentsMargins(D.SPACE["s"], 0, D.SPACE["s"], D.SPACE["m"]); rv.setSpacing(2)
        from .brandview import MarkingStrip, RailBrand, RailFooter
        self.rail_brand = RailBrand(self)                                   # 2.88.0: the company logos, always in view
        self.steps = QButtonGroup(self)
        self.step_btns = {}
        # 3.96.0: the effort switcher at the top, then the effort's path, then Team and Settings (navrail)
        from .brandview import RailEffort
        self.rail_effort = RailEffort(self)                                 # 4.60.0: navrail.build places it under Quick tools
        self.stage_tools_now = []
        from . import navrail
        navrail.build(self, rv, RAIL, BETA)
        self.rail_footer = RailFooter(version)                              # 2.88.0: the Stationkeeper mark, always in view
        rail_scroll = QScrollArea(); rail_scroll.setObjectName("railbox"); rail_scroll.setWidgetResizable(True)    # 2.65.0: a long rail scrolls
        rail_scroll.setFrameShape(QFrame.NoFrame); rail_scroll.setFixedWidth(232); rail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        rail.setFixedWidth(232 - 2); rail_scroll.setWidget(rail)
        rail_col = QWidget(); rail_col.setObjectName("railbox"); rail_col.setFixedWidth(232)
        rcv = QVBoxLayout(rail_col); rcv.setContentsMargins(0, 0, 0, D.SPACE["m"]); rcv.setSpacing(0)
        rcv.addWidget(self.rail_brand); rcv.addWidget(rail_scroll, 1); rcv.addWidget(self.rail_footer)   # 3.53.0: the tools are on Home
        rh.addWidget(rail_col)
        col = QWidget(); cv = QVBoxLayout(col); cv.setContentsMargins(0, 0, 0, 0); cv.setSpacing(0)
        # the top bar: where you are, the effort, search, and whether everything is saved
        bar = QFrame(); bar.setProperty("bar", True)
        bh = QHBoxLayout(bar); bh.setContentsMargins(D.SPACE["xl"], D.SPACE["m"], D.SPACE["xl"], D.SPACE["m"]); bh.setSpacing(D.SPACE["m"])
        tcol = QVBoxLayout(); tcol.setSpacing(0)
        self.page_crumb = D.label("", "crumb", wrap=False)              # 3.15.0: the menu group the page is in
        cf = self.page_crumb.font(); cf.setCapitalization(QFont.AllUppercase); self.page_crumb.setFont(cf)
        self.page_crumb.setMinimumWidth(1)                              # it never widens the window
        from PySide6.QtWidgets import QSizePolicy
        self.page_crumb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        tcol.addWidget(self.page_crumb)
        trow = QHBoxLayout(); trow.setSpacing(D.SPACE["s"]); tcol.addLayout(trow)
        self.page_title = D.label("", "display", wrap=False); trow.addWidget(self.page_title)
        self.beta_pill = D.Pill("Beta", "warn"); self.beta_pill.setVisible(False)          # 3.16.0
        self.beta_pill.setToolTip("Still being proven on real documents: check what it makes before you rely on it")
        trow.addWidget(self.beta_pill, 0, Qt.AlignVCenter); trow.addStretch(1)
        self.page_sub = D.label("", "muted"); self.page_sub.setMinimumWidth(120); tcol.addWidget(self.page_sub)   # 3.0.4: wraps; 3.9.0: 120 so the bar fits 1280
        bh.addLayout(tcol, 1)
        self.undo_btn = D.button("Undo", "ghost", lambda: self.undo_here(), "Undo the last change on this page (Ctrl+Z)")   # 3.18.2
        self.undo_btn.setEnabled(False)
        bh.addWidget(self.undo_btn)
        from . import quicknote as QNV                # 3.63.0: a quick note from any page (Ctrl+Shift+N)
        self.note_btn = D.button("Note", "ghost", lambda: QNV.open_note(self), "A quick note from this page (Ctrl+Shift+N)"); bh.addWidget(self.note_btn); QNV.install(self)
        from . import toolsmenu as TMN                # 4.158.0 (QT2): the loose-file tools, once Quick tools'
        self.tools_btn = D.button("Tools", "ghost", None, "Make a Word file from a PDF, Full Text, Reviewer markups, What changed")
        self.tools_btn.setMenu(TMN.build(self)); bh.addWidget(self.tools_btn)
        self.search = QLineEdit(); self.search.setPlaceholderText("Find a piece (words or ID)...")
        self.search.setMinimumWidth(104); self.search.setClearButtonEnabled(True)   # 3.12.0: room for "Effort Dashboard" at 1280; 3.18.2: and Undo; 3.63.0: and Note
        self.search.returnPressed.connect(self.find_go)
        bh.addWidget(self.search)
        self.effort_box = QComboBox(); self.effort_box.setMinimumWidth(156)   # 3.15.0: the menu names the open effort; 3.18.2: 156 for Undo
        self.effort_box.setToolTip("What every space works on: an effort or a program")
        self.effort_box.activated.connect(lambda i: self.work_on(self.effort_box.itemText(i)))
        bh.addWidget(self.effort_box)
        self.saved = D.Pill("Saved", "ok", dot=True); bh.addWidget(self.saved, 0, Qt.AlignVCenter)
        self.mode_chip = D.Pill("", "ok", dot=True); bh.addWidget(self.mode_chip, 0, Qt.AlignVCenter)   # 2.97.0: Offline, Connected or SCIF-ready
        self.mode_chip.mousePressEvent = lambda _e: self.go_mode()
        self.marking = MarkingStrip(); cv.addWidget(self.marking)            # 2.88.0: CUI or proprietary, on every page
        from .unfiledview import UnfiledStrip
        self.unfiled_strip = UnfiledStrip(self); cv.addWidget(self.unfiled_strip)   # 2.91.0: work not filed yet
        from .watchview import WatchStrip
        self.watch_strip = WatchStrip(self); cv.addWidget(self.watch_strip)         # 2.94.0: new, changed, missing files
        self.watch_found, self._wa_thread, self._wa_result, self._wa_last = None, None, None, 0.0
        cv.addWidget(bar)
        from PySide6.QtWidgets import QTabBar
        self.page_tabs = QTabBar(); self.page_tabs.setObjectName("pagetabs")        # 3.16.0: a menu item's own pages
        self.page_tabs.setDocumentMode(True); self.page_tabs.setExpanding(False); self.page_tabs.setDrawBase(False)
        self.page_tabs.currentChanged.connect(self._tab_picked)
        self._tab_keys, self._tab_sync = [], False
        tw = QFrame(); tw.setObjectName("pagetabsbox"); tl = QHBoxLayout(tw)
        tl.setContentsMargins(D.SPACE["xl"], 0, D.SPACE["xl"], 0); tl.addWidget(self.page_tabs); tl.addStretch(1)
        from .navrail import NextBar, Stepper
        self.stepper = Stepper(self); self.stepper.setVisible(False); tl.addWidget(self.stepper, 100)   # 3.96.0: Review's steps
        self.page_tabs_box = tw; tw.setVisible(False)
        cv.addWidget(tw)
        from .adaptive import PageStack
        self.stack = PageStack()                   # 2.86.0: a page scrolls only when the window is smaller than it needs
        from .effortshome import EffortsHome
        self.efforts_page = EffortsHome(self)        # 2.91.0: Home: every effort, + Add an Effort, Unfiled work
        self.dash_page = DashPage(self)              # 3.12.0: its numbers and cards show on the Effort Dashboard
        self.home_page = HomePage(self)
        self.overview_page = __import__("skqt.overviewpage", fromlist=["x"]).OverviewPage(self)     # 4.27.0
        self.record_page = RecordPage(self)
        from .meetingspage import MeetingsPage
        self.meetings_page = MeetingsPage(self)                 # 3.20.0
        self.review_page = ReviewPage(self)
        self.acronym_page = AcronymPage(self); __import__("skqt.acrdecidetab", fromlist=["x"]).install(self.acronym_page)   # 4.169.0 (NT1): Decide's bar, Showing, Read again
        self.acrlist_page = EffortListPage(self)
        self.docs_page = DocsPage(self)
        from .librarypage import LibraryPage
        self.library_page = LibraryPage(self)        # 2.83.0
        self.ours_page = self.library_page           # 4.25.0: one list; "ours" opens it on its Internal chip
        self.lists_page = self.acrlist_page.submit    # 2.86.0; 3.37.0: shown in the Acronym List (Show > Lists to submit)
        self.requirements_page = RequirementsPage(self)
        self.compare_page = ComparePage(self)
        from .comparespace import CompareSpace
        self.compare_space = CompareSpace(self, self.compare_page)      # 3.55.0: one Compare: customer versions and any two files
        from .shredlist import ListPage
        self.shredlist_page = ListPage(self)                            # 4.54.0: Shred as a table (4.19.0: a tree); no Quick shred page
        from .custqapage import CustQAPage
        self.custqa_page = CustQAPage(self)           # 2.98.0
        self.impact_page = ImpactPage(self)
        self.deliverables_page = DeliverablesPage(self)
        from .evalpage import EvalPage; self.evalcrit_page = EvalPage(self)   # 3.63.0
        from .sortpage import SortPage; self.sort_page = SortPage(self)       # 3.64.0
        from .studiopage import StudioPage; self.studio_page = StudioPage(self)   # 3.66.0
        from .applywordpage import ApplyWordPage; self.applyword_page = ApplyWordPage(self)   # 3.67.0
        self.qa_page = QAPage(self)
        self.keywords_page = KeywordsPage(self)
        self.exportall_page = ExportAllPage(self)
        self.settings_page = SettingsPage(self)
        self.read_page = ReadPage(self)
        self.structure_page = BuilderPage(self)
        self.assign_page = AssignPage(self)
        self.assign_page.task_slot.addWidget(self.read_page.panel)      # 4.1.0: the extract's progress shows on Shred
        self.prove_page = ProvePage(self)
        self.verify_page = VerifyPage(self)
        self.crosswalk_page = CrosswalkPage(self)
        from .outlinepage import OutlinePage; self.outline_page = OutlinePage(self)       # 4.3.0
        self.matrix_page = MatrixPage(self)
        self.setup_page = SetupPage(self)
        from .postsubpage import PostSubPage
        self.postsub_page = PostSubPage(self)          # 2.91.0
        from .myworkpage import MyWorkPage
        self.mywork_page = MyWorkPage(self)            # 3.1.0
        from .storyboardpage import StoryboardPage
        self.storyboards_page = StoryboardPage(self)   # 3.2.0
        from .wallpage import WallPage
        self.truth_page = WallPage(self)               # 3.3.0
        from .checkspage import ChecksPage
        self.checks_page = ChecksPage(self)            # 3.4.0
        from .prodstdpage import StandardsPage
        from .prodfixpage import FixPage
        self.fixcopy_page = FixPage(self)              # 3.6.0
        from .auditpage import AuditPage
        self.audit_page = AuditPage(self)              # 3.17.0
        self.prodstd_page = StandardsPage(self)        # 3.6.0: every rule, three layers
        from .effortformatpage import EffortFormatPage
        self.effortfmt_page = EffortFormatPage(self); self.globalstd_page = __import__("skqt.globalpage", fromlist=["x"]).GlobalPage(self)   # 3.36.0; 4.34.0
        from .datacallspage import DataCallsPage
        self.datacalls_page = DataCallsPage(self)      # 3.39.0: internal data calls
        from .redlinepage import CheckPage, ExceptionsPage, PreparePage      # 4.8.0: Redline
        self.redline_page, self.rcheck_page, self.exceptions_page = PreparePage(self), CheckPage(self), ExceptionsPage(self)
        from .markupspage import MarkupsPage              # 4.25.3: a reviewer's commented PDF of one of our drafts
        self.markups_page = MarkupsPage(self)
        self.graphics_page = __import__("skqt.graphicspage", fromlist=["x"]).GraphicsPage(self)     # 4.25.5
        from .rulespage import RulesPage
        self.rules_page = RulesPage(self)              # 3.38.0: every production rule in one list
        from .libscreen import PageLayoutPage, QuickPartsPage
        self.formatstd_page = PageLayoutPage(self)            # 4.28.0: Formatting and Layout on one screen
        self.qpstd_page = QuickPartsPage(self)                # 3.50.0
        from .stylespage import StylesPage
        self.styles_page = StylesPage(self)                   # 3.94.0
        self.layoutstd_page = self.formatstd_page             # 4.28.0: one screen; the old name still reaches it
        from .partspage import PartsPage                  # 3.95.0: Parts, the library of pages and Quick Parts (3.87.0 Section designs)
        self.designs_page = PartsPage(self)
        from .techeditpage import TechEditPage
        self.techedit_page = TechEditPage(self)                  # 3.54.0
        from .toolshome import ToolsHome
        from .refspage import TeamReferencesPage
        self.tools_page = ToolsHome(self)                       # 3.53.0: the first screen
        self.refs_page = TeamReferencesPage(self)
        from .profilespage import EffortProfilesPage
        from .templatespage import TemplatesPage
        self.profiles_page = EffortProfilesPage(self)          # 3.52.0
        self.templates_page = TemplatesPage(self)
        from .draftstatuspage import DraftStatusPage
        self.drafts_page = DraftStatusPage(self)       # 3.43.0: read the setup back
        from .draftacrpage import DraftAcrPage
        self.draftacr_page = DraftAcrPage(self)        # 4.4.0: Drafts > Acronyms
        self.acrchanges_page = __import__("skqt.acrchangespage", fromlist=["x"]).AcrChangesPage(self)   # 4.123.0 (AC3): Acronyms > Changes
        from .accuracypage import AccuracyPage
        self.accuracy_page = AccuracyPage(self)        # 3.59.0: the shred measured
        from .finalcheckpage import FinalCheckPage
        self.finalcheck_page = FinalCheckPage(self)    # 3.58.0: one ready-to-send report
        from .setupspage import SetupsPage
        self.setups_page = SetupsPage(self)            # 3.56.0: the starting draft, from a structure
        from .teampage import TeamPage
        self.team_page = TeamPage(self)                # 3.96.0: the team's tools, one page of tiles
        self.pages = {"team": self.team_page, "efforts": self.efforts_page, "mywork": self.mywork_page, "home": self.home_page, "dashboard": self.dash_page, "record": self.record_page, "meetings": self.meetings_page, "reviews": self.review_page, "library": self.library_page, "ours": self.ours_page, "docs": self.docs_page, "requirements": self.requirements_page, "compare": self.compare_space, "custqa": self.custqa_page,
                      "impact": self.impact_page, "deliverables": self.deliverables_page, "evalcrit": self.evalcrit_page, "sort": self.sort_page, "studio": self.studio_page, "applyword": self.applyword_page, "qa": self.qa_page, "keywords": self.keywords_page, "exportall": self.exportall_page,
                      "settings": self.settings_page, "acronyms": self.acronym_page, "acrlist": self.acrlist_page, "read": self.read_page, "assign": self.assign_page, "prove": self.assign_page, "verify": self.verify_page,
                      "crosswalk": self.assign_page, "place": self.assign_page, "structpass": self.assign_page, "comppass": self.assign_page, "delivpass": self.assign_page, "subpass": self.assign_page, "outline": self.outline_page, "matrix": self.matrix_page, "setup": self.setup_page, "storyboards": self.storyboards_page, "truth": self.truth_page, "checks": self.checks_page, "postsub": self.postsub_page,
                      "fixcopy": self.fixcopy_page, "prodstd": self.prodstd_page, "audit": self.audit_page,
                      "effortfmt": self.effortfmt_page, "globalstd": self.globalstd_page, "rules": self.rules_page, "datacalls": self.datacalls_page, "redline": self.redline_page, "rcheck": self.rcheck_page,
                      "exceptions": self.exceptions_page, "markups": self.markups_page, "graphics": self.graphics_page, "overview": self.overview_page,
                      "drafts": self.drafts_page, "draftacr": self.draftacr_page, "acrchanges": self.acrchanges_page, "formatstd": self.formatstd_page,
                      "qpstd": self.qpstd_page, "styles": self.styles_page, "designs": self.designs_page,
                      "profiles": self.profiles_page, "templates": self.templates_page,
                      "tools": self.tools_page, "refs": self.refs_page, "techedit": self.techedit_page, "shredlist": self.shredlist_page, "setups": self.setups_page, "finalcheck": self.finalcheck_page, "shredacc": self.accuracy_page}; __import__("skqt.effortpages", fromlist=["x"]).install(self)     # 4.27.1: Tasks, Calendar, Activity
        for pg in dict.fromkeys(self.pages.values()):     # 4.3.0: Place, L to M and Coverage share the Shred page
            self.stack.addWidget(pg)
        from .roleview import NoticePage                 # 3.13.0: a tool for another role, or a Preview tool not turned on
        self.notice_page = NoticePage(self); self.stack.addWidget(self.notice_page)
        self.noeffort_page = __import__("skqt.noeffort", fromlist=["x"]).NoEffortPage(self); self.stack.addWidget(self.noeffort_page)   # 4.60.0
        cv.addWidget(self.stack, 1)
        self.next_bar = NextBar(self); cv.addWidget(self.next_bar)       # 3.96.0: every page in a step ends with its next step
        __import__("skqt.qadrawer", fromlist=["x"]).install(self)        # 4.1.0: the Q&A log as a drawer
        rh.addWidget(col, 1)
        self.setCentralWidget(root)
        self.toaster = D.Toast(self)
        from .progress import StatusTask
        self.task = StatusTask(self)                # 2.82.0: a running job's bar in the status bar, on every page
        K = __import__("keys"); K.load(self.config_dir); K.make("search", self, lambda: (self.search.setFocus(), self.search.selectAll()))   # 4.133.0
        from . import helpcenter as HC               # 2.81.0: find anything, and the shortcuts
        K.make("finder", self, lambda: HC.open_finder(self))
        from . import guide as GD                    # 3.0.2: F1 opens the Guide at the page you are on
        K.make("guide", self, lambda: GD.open_guide(self))
        QShortcut(QKeySequence("Ctrl+Z"), self, activated=lambda: self.undo_here())    # 3.18.2: one Undo for the window
        __import__("skqt.notethis", fromlist=["x"]).install(self)    # 4.103.0: Note this (Ctrl+Shift+F); Ctrl+Shift+I lists the notes
        self.save_timer = QTimer(self, singleShot=True, interval=2000, timeout=lambda: __import__("skqt.matrixsave", fromlist=["x"]).soon(self))
        __import__("skqt.frame", fromlist=["x"]).simplify(self)         # 3.75.0: a smaller bar on every screen
        self.lock_timer = QTimer(self, interval=60000, timeout=lambda: self.ws.refresh_lock() if self.ws else None)
        self.lock_timer.start()
        __import__("skqt.teamlibview", fromlist=["x"]).install(self)    # 4.7.0: the team library's files, both ways
        self._rd_seen = self._rd_done = None                   # 2.92.0: the readable copy, kept current
        self._rd_thread = None
        self.rd_written = ""
        self.rd_timer = QTimer(self, interval=3000, timeout=lambda: (self.watch_tick(),
                                                                  __import__("skqt.shredpick", fromlist=["x"]).auto_tick(self),
                                                                  __import__("skqt.shredpick", fromlist=["x"]).auto_scan(self),
                                                                  __import__("effortdata").tick(self)))     # 4.9.0: the macros' data
        self.rd_timer.start()
        from .safety import Safety                 # 2.78.0: backups, recovery, where you were, the crash screen
        self.safety = Safety(self)
        self.fill_efforts()
        self.refresh_access()                      # 3.13.0
        self.go("assign")
        self.title()

    # ------------------------------------------------------------ finding a sentence
    def fill_search(self):
        R = self.review
        items = [f"{it['id']}   {it['text'][:110]}" for it in R.M.items] if R else []
        comp = QCompleter(items, self)
        comp.setCaseSensitivity(Qt.CaseInsensitive)
        comp.setFilterMode(Qt.MatchContains)
        comp.setMaxVisibleItems(14)
        comp.activated.connect(lambda text: self.find_go(text))
        self.search.setCompleter(comp)

    def find_go(self, text=None):
        """Go to the sentence picked (or the first one whose ID or words match) in Review."""
        R = self.review
        q = (text if isinstance(text, str) and text else self.search.text()).strip()
        if R is None or not q:
            return None
        iid = q.split("   ", 1)[0]
        it = R.item(iid)
        if it is None:
            ql = q.casefold()
            it = next((x for x in R.M.items if ql == x["id"].casefold()), None) or \
                next((x for x in R.M.items if ql in x["text"].casefold()), None)
        if it is None:
            self.status(f"No piece has \"{q}\".")
            return None
        self.go("assign")
        self.assign_page.select(it["id"])
        diag.activity("qt_find_sentence")
        return it["id"]

    # ------------------------------------------------------------ efforts
    def fill_efforts(self):
        names = [n for n in self.efforts.names() if not (self.efforts.get(n) or {}).get("archived")]   # 4.51.0: Unfiled (always there
        names = [n for n in names if __import__("quickhomes").listed(self.efforts, n, self.effort_name)]   # 4.51.0: Unfiled only while open or holding work; 4.93.0: a quick home only while open
        __import__("skqt.programsview", fromlist=["x"]).fill_box(self.effort_box, self.efforts, names)   # 4.50.0: efforts, a line, programs
        cur = self.efforts.current
        if cur in names:
            self.effort_box.setCurrentText(cur)
        if getattr(self, "efforts_page", None) is not None and self.stack.currentWidget() is self.efforts_page:
            self.efforts_page.refresh()            # 3.34.1: a new effort shows in the list at once
        self.refresh_access() if getattr(self, "group_items", None) else None   # 4.52.0: an effort made or gone shows in the menu

    NO_EFFORT = {"team", "tools", "mywork", "efforts", "settings", "globalstd", "refs", "formatstd", "styles", "qpstd", "layoutstd", "designs", "profiles", "templates", "tplprofiles",
                 "rules", "prodstd", "audit", "fixcopy", "applyword", "exportall"}

    def rail_go(self, key):
        """4.51.0: with nothing open, a space that works on an effort goes to its page, which says no effort is open (from
        3.53.0 to 4.50.0 it opened Unfiled; Unfiled takes no new work). NO_EFFORT: the pages that need none."""
        return self.go({"home": "overview"}.get(key, key))      # 4.27.0: the Overview; 4.114.0: Drafts opens on Status (Acronyms is its own item); 4.115.0: Matrix has no tabs

    def work_on(self, name):
        """3.53.0: the Working on box: an effort, or Unfiled (made when first used). The page you are on stays."""
        import unfiled as UF
        cur = self.stack.currentWidget()
        here = next((k for k, pg in self.pages.items() if pg is cur), None)
        if name == UF.NAME:
            ok = self.efforts_page.open_unfiled(go=False)
        else:
            ok = self.open_effort(name)
        if ok and here in ("tools", "refs"):
            self.go(here)
        return ok

    def open_with_progress(self, name, title=""):
        """2.82.0: open an effort under a cover that says what is happening (after an update, at start), so the pause
        while the matrix loads never looks like lost work."""
        from .progress import Overlay
        if getattr(self, "overlay", None) is None:
            self.overlay = Overlay(self)
        self.overlay.begin(title or f"Opening {name}", "Getting ready")
        try:
            ok = self.open_effort(name, progress=self.overlay.step)
        finally:
            self.overlay.finish()
        if ok:
            self.toast(__import__("homes").shown_name(self.efforts, name) + " is open, as you left it.")
        return ok

    def open_effort(self, name, force=False, progress=None):
        """Hold the effort (the same lock as the tkinter edition) and open its compliance matrix. Returns True.
        progress(fraction, text): 2.82.0, each step as it opens (open_with_progress)."""
        say = progress or (lambda _f, _t: None)
        info = self.efforts.get(name) or {}
        if not info.get("path"):
            return False
        from .effortfind import ready, mark          # 3.68.0: a moved effort is found again; nothing is made at its old place
        if not (info := ready(self, name, info)):
            return False
        if hasattr(self, "read_page") and not self.read_page.confirm_stop():   # 2.82.0: a read is running
            self.fill_efforts()
            return False
        from .modes import warn_open                # 2.79.0 Connected mode: someone else has it open
        if not warn_open(self, name, self.presence_answer):
            return False
        self.close_effort()
        ws = W.Workspace(W.data_dir_for(info["path"]), name)
        if not ws.acquire_lock(force=force):
            who = ws.locked_by or {}
            QMessageBox.information(self, "Effort open elsewhere", f"{name} is open in another window"
                                    + (f" ({who.get('user', '')} on {who.get('computer', '')})" if who else "")
                                    + ". Close it there first: both editions work on the same files.")
            self.fill_efforts()
            return False
        self.ws, self.effort_name, self.effort_path = ws, name, info["path"]
        import outline_ops as _O                   # 3.29.1: captures and topics follow their sections
        _O.HOOKS[:] = [lambda m, root=ws.root: _relabel_record(root, m)]
        import pagesent as _PS, verifystate as _VS   # 3.84.0: the reader follows what Verify decided
        _PS.OVERRIDES[:] = [lambda path, nm, root=ws.root: _VS.overrides(path, _VS.Store(root), nm)]
        _PS.SPLITS[:] = [lambda path, nm, root=ws.root: _VS.splits(path, _VS.Store(root), nm)]    # 3.92.1
        try:                                       # 2.90.0: a note in the effort's app data folder: the app's files
            import effortfolders as EF
            EF.note_app_data(ws.root); __import__("effortset").enter(self.config_dir, ws.root)   # 4.32.0: the effort's own standards
        except Exception:
            diag.swallowed()
        if self.efforts.current != name:          # 2.84.0: the next start (after an update too) reopens this effort
            try:
                self.efforts.current = name
            except OSError:
                diag.swallowed()
        diag.activity("qt_effort_opened")
        say(0.1, f"{name}: checking the effort's files")
        _issues, repaired = self.safety.health()   # 2.80.0: check the effort; put back a damaged list or matrix
        p = ws.get("compliance_path") or ""
        recovered = False
        if p and os.path.isfile(p):
            say(0.3, f"{name}: loading the compliance matrix")
            try:
                M = __import__("skqt.offthread", fromlist=["x"]).load_matrix(self, p, name)   # 4.102.4: a large one off the window's thread
                recovered = self.safety.offer_recovery(M)
                self.set_matrix(M)
                if recovered:
                    self.save_now()
            except Exception:
                diag.swallowed()
                self.status("The compliance matrix could not be opened.")
        else:
            self.review = None
            self.assign_page.load()
        self.since = None                          # 3.1.0: what the others did since this person last opened it
        try:
            import effortrec as _R, sincelast as SL
            self.since = SL.on_open(ws.root, _R.Record(ws.root), self.review.M if self.review is not None else None)
        except Exception:
            diag.swallowed()
        say(0.7, f"{name}: setting up the pages")
        self.read_page.refresh()
        self.go(__import__("skqt.programsview", fromlist=["x"]).on_open(self, name))   # 4.1.0: Shred; 4.50.0: a program's Overview
        self.safety.opened()
        self.warm_up()                             # 2.82.0: pages that read every document are ready before you open them
        say(0.9, f"{name}: back where you were")
        self.safety.restore_view()                 # 2.78.0: back where you were in this effort
        if recovered:
            self.toast(self.safety.recovered_text)
        elif self.since and self.since["count"]:
            import sincelast as SL
            self.toast(SL.summary(self.since) + "; Effort Home lists them")
            diag.activity("since_last_shown", n=self.since["count"])
        if repaired:
            self.toast(repaired[0])
        elif any(i["severity"] == "error" for i in _issues):
            self.status("Effort health: a problem needs you. See Effort record > Effort health.")
        self.apply_marking()
        self.unfiled_strip.refresh()
        self.remember_fields()                     # 2.95.0: folder and file names use the effort's fields
        self.watch_found = None; self.watch_strip.setVisible(False)
        self.watch_start()                         # 2.94.0: what changed in the watched folders since last time
        self.title(); mark(self)                   # 3.68.0: the marker file in the effort's folder
        self.refresh_access()                      # 3.13.0: the role in this effort, and this stage's tools
        return True

    def make_unfiled_effort(self, name=None):
        """2.91.0: Unfiled work becomes a named effort (see unfiledview); 4.51.0: Name it... asks effort or program."""
        from .unfiledview import make_effort, name_it
        return name_it(self) if name is None else make_effort(self, name)

    def open_effort_folder(self, kind=None, open_it=True):
        """2.90.0: the effort's folder (or one of its folders) in File Explorer. Returns the folder."""
        import effortfolders as EF
        if self.ws is None:
            self.status("Open an effort first.")
            return ""
        d = EF.folder(self.effort_path, kind) if kind else EF.root(self.effort_path)
        if open_it and not os.environ.get("AH_TEST"):
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))
        diag.activity("qt_effort_folder_opened")
        return d

    def apply_marking(self):
        """2.88.0: the strip across every page for an effort marked CUI, Proprietary or the team's own marking."""
        sens = ""
        if self.ws is not None:
            try:
                import branding as BR
                import effortrec as _R
                sens = BR.identity(_R.Record(self.ws.root))["sensitivity"]
            except Exception:
                diag.swallowed()
        self.marking.show_marking(sens)
        self.refresh_level()
        return sens

    def refresh_level(self):
        """2.97.0: the open effort's sensitivity (declared, and its documents' markings), which decides whether
        training data and bug reports may be kept. -1 when nothing is known or no effort is open."""
        import secure
        import sensitivity as S
        try:
            secure.EFFORT_LEVEL = S.effort_level(self.effort_path) if self.ws is not None else -1
        except Exception:
            diag.swallowed()
            secure.EFFORT_LEVEL = -1
        if hasattr(self, "mode_chip"):
            self.show_mode_chip()
        return secure.EFFORT_LEVEL

    def go_branding(self):
        """2.88.0: Settings, at the Branding card."""
        self.go("settings")
        try:
            self.settings_page.jump(self.settings_page.branding_card)
        except Exception:
            diag.swallowed()
        return True

    # ------------------------------------------------------------ 2.92.0 the readable copy
    def _readable_on(self):
        return not os.environ.get("AH_TEST") or bool(os.environ.get("SK_READABLE_TEST"))

    # ------------------------------------------------------------ 2.95.0 folders and file names
    def effort_fields(self):
        info = self.efforts.get(self.effort_name) or {}
        return {"Effort": self.effort_name, "Client": info.get("client", ""), "Solicitation": info.get("solicitation", ""),
                "Internal": info.get("internal_no", "")}

    def remember_fields(self):
        import effortfolders as EF
        if self.effort_path:
            EF.remember(self.effort_path, self.effort_fields())

    def out_path(self, key, ext=None, **fields):
        """Where a save dialog starts for an output: its folder and name by Settings > Folders and file names."""
        import effortfolders as EF
        self.remember_fields()
        return EF.place(self.effort_path, key, fields, ext)

    # ------------------------------------------------------------ 2.94.0 watched folders
    WATCH_EVERY_S = 180

    def _watch_on(self):
        return not os.environ.get("AH_TEST") or bool(os.environ.get("SK_WATCH_TEST"))

    def watch_customer_dir(self):
        import effortfolders as EF
        info = self.efforts.get(self.effort_name) or {}
        return info.get("customer_dir") or (EF.folder(self.effort_path, "customer", make=False) if self.effort_path else "")

    def watch_lib_rec(self):
        import docversions as DV
        import effortrec as RR
        return DV.Library(self.ws.p("documents")).load(), RR.Record(self.ws.root)

    def watch_now(self):
        """Check the watched folders now (in this thread) and show what was found. Returns it."""
        import watch as WA
        if self.ws is None:
            return None
        lib, _rec = self.watch_lib_rec()
        found = WA.check(lib, self.ws.root, self.watch_customer_dir(), **_WAU().where(self))
        return self.watch_show(found)

    def watch_show(self, found):
        try:                                        # 4.25.1: what came into the effort's folder is added by itself
            __import__("skqt.watchauto", fromlist=["x"]).came_in(self, found)
        except Exception:
            diag.swallowed()
        self.watch_found = found
        self.watch_strip.show_found(found)
        try:                                        # 3.16.0: the Library shows the new files too, with Add and Ignore
            self.library_page.show_new(found)
        except Exception:
            diag.swallowed()
        if found and found.get("missing"):
            diag.activity("qt_watch_missing", n=len(found["missing"]))
        return found

    def watch_start(self, force=False):
        """Check the watched folders in the background (shown when it finishes)."""
        import bgwork
        import time
        import watch as WA
        if self.ws is None or (not force and not self._watch_on()) or (self._wa_thread is not None and self._wa_thread.is_alive()):
            return None
        root, cust, docs, name = self.ws.root, self.watch_customer_dir(), self.ws.p("documents"), self.effort_name
        more = _WAU().where(self)
        self._wa_last = time.monotonic()

        def run():
            import docversions as DV
            try:
                self._wa_result = (name, WA.check(DV.Library(docs).load(), root, cust, **more))
            except Exception:
                diag.swallowed()
        self._wa_thread = bgwork.start(run, "stationkeeper-watch")
        return self._wa_thread

    def watch_tick(self):
        import time
        if self._wa_result is not None and (self._wa_thread is None or not self._wa_thread.is_alive()):
            name, found = self._wa_result
            self._wa_result = None
            if self.ws is not None and name == self.effort_name:
                self.watch_show(found)
            return True
        if self.ws is not None and self._watch_on() and time.monotonic() - self._wa_last > self.WATCH_EVERY_S:
            self.watch_start()
        return False

    def watch_add(self, choices=None):
        """Review (3.12.0; was Add them...): the new and changed files go to the Library's reading table (a changed file comes up as a new
        version of its document), one category at a time."""
        import watch as WA
        f = self.watch_found or {}
        items = list(f.get("new", [])) + [(p, d.get("category", "customer")) for p, d, _v in f.get("changed", [])]
        if not items or self.ws is None:
            return None
        cats = {}
        for p, c in items:
            cats.setdefault(c, []).append(p)
        cat, paths = next(iter(cats.items()))
        rel = WA.relative_folders(paths, self.ws.root, self.watch_customer_dir(), _WAU().where(self).get("effort_root", ""))
        self.go("library")
        if len(cats) > 1:
            self.status(f"Adding the {self.library_page.lib.category_name(cat) if self.library_page.lib else cat} files first; "
                        "Review again for the rest.")
        diag.activity("qt_watch_add", n=len(paths))
        return self.library_page.add(paths, folders=rel, category=cat, choices=choices, edited="version")   # 4.17.0: the customer's

    def watch_set_aside(self):
        import watch as WA
        f = self.watch_found or {}
        paths = [p for p, _c in f.get("new", [])] + [p for p, _d, _v in f.get("changed", [])]
        if self.ws is None or not paths:
            return 0
        n = WA.set_aside(self.ws.root, paths)
        diag.activity("qt_watch_set_aside", n=n)
        self.toast(f"{n} file(s) set aside: they come back only if they change")
        self.watch_show(dict(f, new=[], changed=[]))
        return n

    def watch_missing(self, run=True):
        from .watchview import MissingDialog
        if not (self.watch_found or {}).get("missing"):
            return None
        d = MissingDialog(self, self.watch_found)
        if not run:
            return d
        d.exec()
        self.watch_now()
        self.library_page.refresh() if hasattr(self, "library_page") else None
        return d

    def watch_folders(self, run=True):
        from .watchview import FoldersDialog
        if self.ws is None:
            return None
        d = FoldersDialog(self)
        if not run:
            return d
        d.exec()
        return d

    def readable_job(self, overview=False):
        import readablejob as RJ
        import tzones as TZ
        from .modes import settings
        if self.ws is None:
            return None
        info = dict(self.efforts.get(self.effort_name) or {})
        mp = self.ws.get("compliance_path", "") or ""
        return RJ.job(self.effort_name, self.effort_path, self.ws.root, mp, info, self.version, overview, TZ.my_zone(settings()))

    def readable_tick(self):
        """Every few seconds: when the effort's saved files changed and have been quiet since the last look, rewrite the
        readable copy in the background."""
        import readablejob as RJ
        if self.ws is None or not self._readable_on() or (self._rd_thread is not None and self._rd_thread.is_alive()):
            return False
        sig = RJ.signature(self.effort_path, self.ws.root, self.ws.get("compliance_path", "") or "")
        quiet = sig == self._rd_seen
        self._rd_seen = sig
        if not quiet or sig == self._rd_done:
            return False
        self._rd_done = sig
        self.readable_start(self.readable_job())
        return True

    def readable_start(self, job):
        import bgwork
        import readablejob as RJ
        if job is None:
            return None

        def run():
            try:
                RJ.write(job)
                import datetime as _dt
                self.rd_written = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
            except Exception:
                diag.swallowed()
        self._rd_thread = bgwork.start(run, "stationkeeper-readable")
        diag.activity("qt_readable_written")
        return self._rd_thread

    def readable_now(self, overview=True, wait=True):
        """Write the readable copy now (with the Effort overview). Returns its folder, or ''."""
        import readablejob as RJ
        job = self.readable_job(overview)
        if job is None:
            return ""
        if self._rd_thread is not None and self._rd_thread.is_alive():
            self._rd_thread.join(timeout=120)
        if wait:
            try:
                RJ.write(job)
                import datetime as _dt
                self.rd_written = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
            except Exception:
                diag.swallowed()
                self.status("The readable copy could not be written just now; it is written again after the next change.")
                return ""
        else:
            self.readable_start(job)
        return job["folder"]

    def export_full_effort(self, folder=None, open_it=True):
        from .fullexport import export_full_effort           # 3.84.0: split out of this file
        return export_full_effort(self, folder, open_it)

    def open_readable(self, open_it=True):
        """The readable copy's folder in File Explorer (written first)."""
        if self.ws is None:
            self.status("Open an effort first.")
            return ""
        d = self.readable_now(overview=True)
        if d and open_it and not os.environ.get("AH_TEST"):
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))
        diag.activity("qt_readable_opened")
        return d

    def close_effort(self):
        self._warm_stop = True
        if self.ws is not None and self._readable_on():         # 2.92.0: the readable copy, with the overview, as it closes
            try:
                self.save_now()
                self.readable_now(overview=True, wait=False)
            except Exception:
                diag.swallowed()
        if hasattr(self, "read_page"):
            self.read_page.abandon()                 # 2.82.0: a read of this effort ends with it, writing nothing
        self.save_now()
        if self.ws is not None and hasattr(self, "safety"):
            self.safety.closing()
        if self.ws is not None:
            try:
                self.ws.release_lock()
            except Exception:
                diag.swallowed()
        self.ws, self.review = None, None; __import__("effortset").leave()
        import outline_ops as _O
        _O.HOOKS[:] = []
        import pagesent as _PS
        _PS.OVERRIDES[:] = []
        import secure
        secure.EFFORT_LEVEL = -1                     # 2.97.0
        if hasattr(self, "marking"):
            self.marking.show_marking("")
        if hasattr(self, "unfiled_strip"):
            self.unfiled_strip.setVisible(False)
        if hasattr(self, "group_items"):
            try:
                self.refresh_access()                # 3.13.0: no effort: the person's own role, no stage tools
            except Exception:
                diag.swallowed()

    def set_matrix(self, M, new=False):
        self.review = AO.Review(M)
        if self.ws is not None:                     # 3.29.1: Undo puts the captures' sections back too
            import effortrec as _RR
            import excerpts as _EX
            root = self.ws.root
            self.review.extra_get = lambda: _EX.sections_state(_RR.Record(root))
            self.review.extra_set = lambda st: _EX.restore_sections(_RR.Record(root), st)
        self.safety.loaded(M.path)                 # 2.80.0: what is on disk now, to notice another copy's save
        SD.setup_of(M)
        if self.ws is not None:                     # 2.68.0: each file's document initial and type
            try:
                import docversions as DV
                SD.sync_docs(M, DV.Library(self.ws.p("documents")).load())
            except Exception:
                diag.swallowed()
        try:                                        # 2.70.0: list lead-ins an older read kept inside their items
            import capture as CAP
            got = CAP.add_lead_ins(M)
            if got:
                diag.activity("compliance_lead_ins_added", n=len(got))
                self.status(f"{len(got)} list lead-in(s) are now pieces of their own, ready to shred.")
        except Exception:
            diag.swallowed()
        if self.ws is not None:
            self.ws.set("compliance_path", M.path)
        if new:
            self.save_now()
        self.assign_page.load()
        self.fill_search()
        self.title()

    def people(self):
        """2.77.0: the names on the author list that show in the open effort (the only names pickers offer)."""
        return self.authors.for_effort(self.effort_name) if self.ws is not None else []

    def _load_authors(self, config_dir):
        import authorlist as AL
        lst = AL.load(config_dir)
        if not lst.exists:                       # first start of 2.77.0: start from each effort's team; nothing disappears
            teams = []
            for n in self.efforts.names():
                path = (self.efforts.get(n) or {}).get("path")
                if path:
                    try:
                        rec = W.read_json(os.path.join(W.data_dir_for(path), "record.json"), None) or {}
                        teams.append((n, [m.get("name", "") for m in rec.get("team", []) if isinstance(m, dict)]))
                    except Exception:
                        diag.swallowed()
            try:
                AL.seed(lst, teams)
            except OSError:
                diag.swallowed()
        return lst

    def authors_changed(self):
        """The author list changed: pages that show names refresh."""
        try:
            if self.ws is not None:
                self.record_page.refresh()
        except Exception:
            diag.swallowed()

    # ------------------------------------------------------------ saving
    # ------------------------------------------------------------ 3.18.2: undo, on the page you are on
    def undo_text(self):
        """What Undo would put back on the current page ('' for nothing)."""
        pg = self.stack.currentWidget()
        fn = getattr(pg, "undo_text", None)
        if callable(fn):
            try:
                return fn() or ""
            except Exception:
                diag.swallowed()
                return ""
        key = next((k for k, p in self.pages.items() if p is pg), "")
        if key in MATRIX_UNDO and self.review is not None:
            return self.review.undo_label()
        return ""

    def undo_here(self):
        """Ctrl+Z or the top bar's Undo: the last change on the page you are on. Pages that change the matrix share its
        steps (decisions, the structure, placements, setup); a page with its own steps undoes those."""
        pg = self.stack.currentWidget()
        fn = getattr(pg, "undo_here", None)
        if callable(fn):
            got = fn()
        else:
            key = next((k for k, p in self.pages.items() if p is pg), "")
            got = None
            if key in MATRIX_UNDO and self.review is not None:
                got = self.review.undo_label()
                if got and self.review.undo_last():
                    if hasattr(pg, "refresh"):
                        pg.refresh()
                    self.changed()
                    self.status(f"Undone: {got}")
                else:
                    got = None
            if not got:
                self.status("Nothing to undo on this page.")
        if got:
            diag.activity("undo_done")
        self.refresh_undo()
        return got

    def refresh_undo(self):
        t = self.undo_text()
        self.undo_btn.setEnabled(bool(t)); __import__("skqt.undoline", fromlist=["x"]).refresh(self, t)     # 4.27.2: the line at the foot
        self.undo_btn.setToolTip(f"Undo: {t} (Ctrl+Z)" if t else "Nothing to undo on this page")
        return t

    def changed(self):
        if self.review is not None:
            self.review.label_last(f"the last change on {self.page_title.text() or 'this page'}")
        if self.review is not None:
            self.review.M.pending = True
            self.save_timer.start()
            self.safety.changed()                  # 2.78.0: the recovery copy, written as you work
        self.title()
        try:
            self.refresh_undo()
        except Exception:
            diag.swallowed()

    def save_now(self):
        self.save_timer.stop()
        __import__("skqt.matrixsave", fromlist=["x"]).settle(self)      # 4.30.4: a write under way finishes first
        if self.review is not None and self.review.M.pending:
            if not self.safety.before_save(self.review.M):
                self.title()
                return
            try:
                __import__("skqt.offthread", fromlist=["x"]).save_matrix(self, self.review.M)   # 4.102.7: a large one off the window's thread
                self.review.M.pending = False
                self.safety.saved(self.review.M.path)      # 2.78.0: clear the recovery copy; a dated copy now and then
                try:                                         # 4.2.0: the day's copy in Matrix history (decision 4)
                    __import__("matrixhistory").keep(self.review.M.path)
                except Exception:
                    diag.swallowed()
                self.fill_search()
            except PermissionError:
                self.status("The matrix is open in Excel: close it there, and it is saved again in two seconds.")
                self.save_timer.start()
            except Exception:
                diag.swallowed()
                self.status("The matrix could not be saved.")
        self.title()

    # ------------------------------------------------------------ the rest
    # ------------------------------------------------------------ 3.13.0 roles, Preview tools, the stage's tools, groups
    def profile(self):
        """(profile, where it came from) for the person at this PC in the open effort."""
        import branding as BR
        import roleaccess as RA
        from .modes import settings
        st = settings() or {}
        rec = None
        if self.ws is not None:
            try:
                import effortrec as _R
                rec = _R.Record(self.ws.root)
            except Exception:
                diag.swallowed()
        return RA.current(rec, st.get("my_name", ""), BR.layout(st).get("role", RA.PM))

    def blocked(self, step):
        """Why a page does not open for this person now: None, or {"kind": "role" | "preview", ...}."""
        import roleaccess as RA
        prof, src = self.profile()
        if not RA.allowed(prof, step):
            return {"kind": "role", "step": step, "profile": prof, "source": src, "roles": RA.roles_for(step)}
        if step in RA.PREVIEW and not RA.preview_on(self.config_dir, step):
            return {"kind": "preview", "step": step, "profile": prof}
        return None

    def refresh_access(self):
        """Grey (or hide, when the person asked) the menu's entries that are not for this person's role; what is left
        on each step (3.96.0, navrail)."""
        from . import navrail
        return navrail.refresh_access(self, RAIL_OF, members)

    def refresh_stage_tools(self, prof=None, collapsed=None):
        from . import navrail
        return navrail.refresh_stage_tools(self, RAIL_OF, prof)

    def go(self, step):
        if step == "verify" and not getattr(self, "_page_check", False):    # 4.2.0: Text check is Fix text, in Shred
            ok = self.go("assign")
            if ok is not False:
                __import__("skqt.fixtext", fromlist=["x"]).toggle(self.assign_page, True)
            return ok
        if step == "ours":                           # 4.25.0: our own documents are the Internal chip of the one list
            ok = self.go("library")
            if ok is not False:
                __import__("skqt.docfocus", fromlist=["x"]).set_side(self.library_page, "ours")
            return ok
        if step in GONE:                             # 4.112.0: Evaluation Criteria is on Matrix > Assign's M rows
            return self.go(GONE[step])
        if step in ON_MATRIX:                        # 4.115.0 (M1): the Matrix page, By requirement
            return self.matrix_page.open_on(ON_MATRIX[step])
        if step == "lists":                          # 3.37.0: Lists to Submit lives in the Acronym List
            ok = self.go("acrlist")
            if ok is not False:
                self.acrlist_page.show_view("submit")
            return ok
        if step in VIEWS:                            # 3.90.0: Coverage and the L/M Crosswalk are views beside Review's page
            ok = self.go("assign")
            if ok is not False:
                self.assign_page.show_view(VIEWS[step])
            return ok
        step = {"format": "fixcopy", "dashboard": "home", "setup": "setups", "structure": "setups", "layoutstd": "formatstd",
                "read": "assign", "shredreq": "assign"}.get(step, step)   # 3.74.0: one Setup page; 3.9.0, 3.12.0, 3.30.0; 4.1.0: no Extract tab; 4.54.0: Quick shred is Shred
        if step in TABS and self.blocked(step) is not None:     # 3.16.0: a menu item opens on a tab the role has
            step = next((k for k in members(step)[1:] if self.blocked(k) is None), step)
        why = self.blocked(step)                     # 3.13.0: another role's tool, or a Preview tool not turned on
        if why is not None:
            self.notice_page.show_for(why)
            self.stack.setCurrentWidget(self.notice_page)
            b0 = self.step_btns.get(step) or self.step_btns.get(RAIL_OF.get(step, step))
            if b0 is not None:
                b0.setChecked(True)
            self.show_tabs(step)
            self.beta_pill.setVisible(False)
            t, _sub = TITLES[step]
            self.page_crumb.setText(GROUP_OF.get(step, ""))
            self.page_title.setText(t)
            self.page_sub.setText(("In Preview: not turned on for this team" if why["kind"] == "preview" else
                                   f"For {', '.join(why['roles'])}") + (f"  ·  {self.effort_name}" if self.effort_name else ""))
            diag.activity("qt_page_blocked")
            return False
        from . import noeffort as NE                 # 4.60.0: an effort's page with nothing open says so, with one way in
        if NE.wanted(self, step):                    # the entry itself; a page reached another way keeps its own say
            pg = self.noeffort_page.show_for(step)
        else:
            pg = self.pages[step]
            if hasattr(pg, "refresh"):
                pg.refresh()
        self.stack.setCurrentWidget(pg)
        head = HEAD_OF.get(step, step)               # 3.16.0: a tab's page marks its menu item
        btn = self.step_btns.get(step) or self.step_btns.get(RAIL_OF.get(step, head))
        if btn is not None:                          # 2.85.0: Customer versions and Impact review live inside other pages
            btn.setChecked(True)
        else:
            for b in self.step_btns.values():
                b.setChecked(False)
        _t, sub = TITLES[step]
        t = TITLES[head][0] if step in HEAD_OF and head in TITLES and step in dict(TABS.get(head, [])) else TITLES[step][0]
        from .navrail import STEP_TITLES                          # 3.96.0: a step's pages carry the step's name
        e = RAIL_OF.get(step, step)
        if e in STEP_TITLES and (step in dict(TABS.get(e, [])) or e == "assign" or step in DETAIL.get(HEAD_OF.get(step), ())) and not __import__("skqt.programsview", fromlist=["x"]).hidden_head(self, e):
            t = STEP_TITLES[e][0]
        self.page_crumb.setText(GROUP_OF.get(step, ""))
        self.page_title.setText(t)
        self.beta_pill.setVisible(step in BETA)
        self.page_sub.setText(__import__("skqt.effortsetview", fromlist=["x"]).sub(self, step, sub))   # 4.32.0: which set a change goes to
        try:
            self.refresh_access()                  # 3.13.0: a stage moved or a role changed shows in the menu
        except Exception:
            diag.swallowed()
        self.show_tabs(step)
        if pg is self.assign_page:                   # 4.3.0: Shred types; Place places (placemode)
            __import__("skqt.placemode", fromlist=["x"]).apply(self, step); __import__("skqt.structpass", fromlist=["x"]).apply(self, step)   # 4.70.0: the Response Structure pass
        self.next_bar.show_for(step, RAIL_OF)      # 3.96.0: the step's next step at the bottom
        __import__("skqt.qadrawer", fromlist=["x"]).on_page(self, step, RAIL_OF)
        __import__("skqt.frame", fromlist=["x"]).on_page(self, step)    # 3.75.0: Find a sentence where sentences are
        try:
            self.refresh_undo()                    # 3.18.2: Undo says what it would put back on this page
        except Exception:
            diag.swallowed()
        return True

    def show_tabs(self, step):
        """3.16.0: the tabs of the menu item the page belongs to (none for a page that is its own item). 3.96.0:
        Review's are a stepper with counts, beside the ways to see it."""
        head = HEAD_OF.get(step, step)
        on_review = False                          # 4.112.0 (SM1): Shred has no tab row; its menu is on the right
        self.stepper.setVisible(on_review)
        self.page_tabs.setVisible(not on_review)
        if on_review:
            self.stepper.show_for(step)
            self._tab_keys = []
            self.page_tabs_box.setVisible(True)
            return []
        tabs = __import__("skqt.programsview", fromlist=["x"]).tabs_for(self, head, step, TABS.get(head) if step in dict(TABS.get(head, [])) else (TABS[head][:1] + [(step, TITLES[step][0])] + TABS[head][1:]) if step in DETAIL.get(head, ()) else None)   # 4.91.0 DETAIL: a page a report line opens is a tab only while it is open
        if __import__("skqt.noeffort", fromlist=["x"]).wanted(self, step):   # 4.60.0: no parts until an effort is open
            tabs = []
        if tabs:                                                          # 3.57.0: set-aside tabs leave the bar
            import menufocus as MF
            from .modes import settings
            aside = MF.hidden(settings()) - {step}
            tabs = [t for t in tabs if t[0] not in aside]
        if head == "redline" and tabs and not __import__("skqt.redlinechoose", fromlist=["x"]).listed(self):     # 4.59.2 (226): Check and Exceptions wait for a document
            tabs = [x for x in tabs if x[0] == step and step != "redline"]   # 4.62.0: no bar for one tab
        self._tab_sync = True
        try:
            while self.page_tabs.count():
                self.page_tabs.removeTab(0)
            self._tab_keys = []
            for k, label in tabs or []:
                n = (getattr(self, "path_facts", None) or {}).get("compare") if k == "compare" else 0   # 4.6.0: Changes (3)
                self.page_tabs.addTab(f"{label} ({n})" if n else label); self._tab_keys.append(k)
            if tabs:
                self.page_tabs.setCurrentIndex(self._tab_keys.index(step))
        finally:
            self._tab_sync = False
        self.page_tabs_box.setVisible(bool(tabs))
        __import__("skqt.efforttag", fromlist=["x"]).inside(self, head); __import__("skqt.acrtopline", fromlist=["x"]).show(self, head)   # 4.168.2 (EF1): In: the effort's name; 4.169.0 (NT3): the line across the top
        return self._tab_keys

    def _tab_picked(self, i):
        if self._tab_sync or not (0 <= i < len(self._tab_keys)):
            return
        self.go(self._tab_keys[i])

    def open_notes(self, run=True):
        """4.103.0: Walk notes, the list of the notes kept with Note this (was Issues and ideas, 3.9.0)."""
        from .walkview import open_notes
        diag.activity("walk_notes_opened")
        return open_notes(self, run)

    def import_package(self, path=None, dest=None, mode=None):
        """2.74.0: an effort package (.skpkg) someone handed over."""
        from .pkgimport import import_package
        return import_package(self, path, dest, mode)

    def open_tool(self, which):
        """3.50.0: a tool in its own window (Acronym Finder). Returns the window."""
        if which == "acronyms":
            from .acrtool import open_tool
            return open_tool(self.config_dir)
        if which == "fulltext":
            from .fulltexttool import open_tool as open_ft
            return open_ft(self.config_dir)
        if which == "firstuse":
            from .firstusetool import open_tool as open_fu
            return open_fu(self.config_dir)
        return None

    def status(self, text):
        self.statusBar().showMessage(text, 9000)

    # 2.82.0: the running job in the status bar (TaskPanel calls these)
    def task_start(self, title):
        self.task.start(title)

    def task_step(self, frac, detail=""):
        self.task.step(frac, detail)

    def task_end(self):
        self.task.end()

    def toast(self, text):
        self.toaster.show_text(text)
        self.status(text)

    def title(self):
        dirty = self.review is not None and self.review.M.pending
        self.setWindowTitle(("* " if dirty else "") + (__import__("homes").shown_name(self.efforts, self.effort_name) + ": " if self.effort_name else "")
                            + f"Stationkeeper {self.version}".strip() + self._mode_badge() + __import__("skqt.globalview", fromlist=["x"]).badge(self))
        if hasattr(self, "mode_chip"):
            try:
                self.show_mode_chip()
            except Exception:
                diag.swallowed()
        if hasattr(self, "saved"):
            self.saved.setText("Saving..." if dirty else ("Saved" if self.review is not None else "No matrix"))
            self.saved.set_tone("warn" if dirty else ("ok" if self.review is not None else "head"))

    def warm_up(self, wait=False):
        """Work out version changes and submission requirements in the background, so Documents, Requirements, Effort
        home and the dashboard open at once. Returns the thread."""
        import threading
        import docversions as DV
        if self.ws is None:
            return None
        folder, root = self.ws.p("documents"), self.ws.root
        cd = (self.efforts.get(self.effort_name) or {}).get("customer_dir", "") or ""
        self._warm_stop = False
        stop = lambda: self._warm_stop or self.ws is None or self.ws.root != root

        def run():
            try:
                DV.Library(folder).load().warm(stop=stop)
                if cd and os.path.isdir(cd):                 # fingerprints of the customer folder's files, for Documents
                    for f in sorted(os.listdir(cd)):
                        if stop():
                            break
                        p = os.path.join(cd, f)
                        if os.path.isfile(p) and f.lower().endswith((".docx", ".pdf", ".pptx", ".xlsx", ".txt")):
                            DV.sha256_cached(p)
            except Exception:
                diag.swallowed()
        t = threading.Thread(target=run, name="stationkeeper-warm-up", daemon=True)
        t.start()
        if wait:
            t.join()
        self._warm_thread = t
        return t

    def show_mode_chip(self):
        """2.97.0: the mode in the top bar, with what the app keeps in it (the tooltip); click: Settings, at the mode."""
        import secure
        import sensitivity as S
        import workmode as WM
        from .modes import mode
        m = mode()
        tone = {WM.SECURED: "crit", WM.CONNECTED: "accent", WM.OFFLINE: "ok"}.get(m, "warn")
        self.mode_chip.setText(WM.NAMES.get(m, "Mode not set"))
        self.mode_chip.set_tone(tone)
        if secure.ACTIVE:
            tip = "SCIF-ready (locked): no logs, no training data, no bug reports or support files."
        else:
            lv = secure.EFFORT_LEVEL
            if self.ws is None:
                train = "Open an effort to see whether its training data may be kept."
            elif secure.training_ok():
                train = f"Training data may be kept for this effort ({S.name(lv)})."
            elif lv < 0:
                train = "No training data for this effort: its sensitivity is not set (Effort Home > Edit details)."
            else:
                train = f"No training data for this effort: it is {S.name(lv)}."
            tip = (WM.LONG.get(m, "Choose where Stationkeeper is used in Settings.") + "\nContent-free logs are kept on this PC. "
                   + train + "\nDocuments marked above CUI are refused.")
        self.mode_chip.setToolTip(tip + "\nClick to change it in Settings.")
        return m

    def go_mode(self):
        self.go("settings")
        try:
            self.settings_page.jump(self.settings_page.mode)
        except Exception:
            diag.swallowed()
        return True

    def _mode_badge(self):
        try:
            from .modes import badge
            b = badge()
            return f"  \u00b7  {b}" if b else ""
        except Exception:
            diag.swallowed()
            return ""

    def closeEvent(self, e):
        if not self.read_page.confirm_stop():         # 2.82.0: a read is running
            e.ignore()
            return
        self.assign_page.save_notes()
        self.close_effort()
        from .readpage import _ORPHANS
        if _ORPHANS:                                  # stopped reads end after their current file; wait so none is cut off
            self.hide()
            for wk in list(_ORPHANS):
                wk.wait(600000)
        self.finish_background()
        e.accept()

    def finish_background(self, wait_ms=600000):
        """3.14.3: before the window closes, every background job ends: Office PDF copies stop at once (the Office they
        started is ended and no half-made copy is kept); other jobs are asked to stop and waited for, so none is cut off
        mid-file and Stationkeeper never ends with a job still running. Returns how many were running."""
        import gc
        from PySide6.QtCore import QThread
        running = []
        for o in gc.get_objects():
            try:
                if isinstance(o, QThread) and o.isRunning():
                    running.append(o)
            except Exception:
                pass
        if not running:
            return 0
        self.hide()
        for t in running:
            if hasattr(t, "stop_asked"):
                t.stop_asked = True
            t.requestInterruption()
        for t in running:
            t.wait(wait_ms)
        diag.activity("background_jobs_finished_at_close", n=len(running))
        return len(running)
