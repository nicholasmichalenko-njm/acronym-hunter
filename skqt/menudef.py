"""The menu as data (moved out of mainwin.py in 4.175.0 to keep that file within its size): the groups and their
entries (RAIL), each entry's tabs (TABS), the entry and the group every page lights up (RAIL_OF, GROUP_OF), and the
keys that open inside another page. mainwin imports every name here, so `skqt.mainwin.RAIL` still reads the same."""
from .navrail import EVERY, FORMATTING

# 4.60.0 (Nicholas 2026-11-23, Layout 1; DECISIONS.md): the same menu with or without an effort open; no numbers
# 4.158.0 (QT2, claude/stationkeeper-acronyms-direction.md; his card of 2026-12-07, "Retire it, after programs get
# Acronyms"): Quick tools left the menu; the zones are four. Its loose-file tools are Documents' and the start page's (4.330.0)
# MP1 (claude/stationkeeper-effort-menu-direction.md section 6; his cards of 2026-12-18 20:07 to 20:11 MT): his pillars
# first, each one entry whose pages are tabs, then a line, then Drafts, Redlining and Submit. Technical Editing (TE1,
# 4.229.0, a section of three pages) is one entry whose three pages are tabs (MP-Q1, "One entry, its pages as tabs")
RAIL = [("Effort", [("home", "Overview"), ("library", "Documents"), ("assign", "Shred"), ("acronyms", "Acronyms"),
                    ("techedit", "Technical Editing"), ("rules", "Rules"),   # 4.333.0 (TS-2; his card 2026-12-22 20:27 MT, "Its own entry, under Technical Editing")
                    ("graphicsreview", "Graphics Review"),   # 4.285.0 (GI-A, call c)
                    ("drafts", "Drafts"), ("redline", "Redlining"), ("deliverables", "Submit")]),   # MP1: the line is above Drafts (navrail.LINE_BEFORE)
        # 4.333.0 (TS-2, claude/stationkeeper-template-sets-direction.md): the open effort's own set under its name (setplace.heading);
        # Page Layout is part of Formatting, Templates of the set; the Global sets are Template Sets, beside Words and Terms
        (FORMATTING, [("styles", "Styles"), ("prodstd", "Formatting"), ("designs", "Quick Parts")]),
        (EVERY, [("tplsets", "Template Sets"), ("refs", "Words and Terms")]),
        ("Settings", [("activity", "Effort Activity"), ("backup", "Effort Backup"), ("settings", "Settings")])]
STEP_KEYS = ("home", "library", "assign", "matrix", "setups", "drafts", "finalcheck")   # the six steps of 4.0.0, after Overview (MP1: not all entries now)
SWITCHER = [("efforts", "Efforts and Programs"), ("mywork", "My Work")]
# 3.16.0: one place per job. Pages that belong to a menu item are tabs under its title, never menu items of their own.
# 4.326.0 (OS-1; his card 2026-12-23 12:13 MT, "A. Fewer tabs, customer up front"): no tab named for the page; Calendar, Tasks
# and Meetings are the views of one tab, Schedule (skqt/schedule.py); Notes comes last, after Authors, with its own page
TABS = {"home": [("overview", "Where Things Stand"), ("custinfo", "Customer"), ("custqa", "Customer Q&A"), ("schedule", "Schedule"), ("authors", "Authors"), ("datacalls", "Data calls"), ("notes", "Notes")],   # 4.170.0 (DH1): Documents has no tabs; 4.117.0 (M3)   # 4.61.0: the Overview is the at-a-glance page; Effort settings opens from it; Effort Activity is at the foot of the menu
        # 4.0.0: Changes (was Review's Compare) and Text check (was Review's Verify) are the documents' own
        # 4.0.0: Shred, a stepper (navrail.Stepper); List, Sort, Our structure, L to M and Coverage are ways to see it (no tab
        # repeats its step's name: claude/stationkeeper-steps-decisions-2026-11-10.md, 16)
        # 4.1.0: Rules & Dates (was the Dashboard's Submission Rules) and Evaluation (was Matrix & Outline's) are the shred's
        # 4.112.0 (SM1, his words of 2026-12-04): Shred is one page with one menu on the right; no tabs
        # MP1 (MP-Q2 "Shred, Matrix, Outline, Setup"): one pillar; Outline's second tab, Setup's Effort Formatting and Template
        # Studio and Submission Check's Keywords are buttons on the tab they serve (SHOWN_AS)
        "assign": [("assign", "Shred"), ("matrix", "Matrix"), ("outline", "Outline"), ("setups", "Setup")],   # 4.115.0 (M1): Matrix has no tabs; 4.73.0: our structure is decided on Outline; 4.66.0 Assign; 4.67.0 Check (Coverage under its More); 4.69.0 the crosswalk under Matrix > More
        "redline": [("redline", "Redlining")],   # 4.61.0: an entry of its own; 4.354.0 (RL-A): one page, Check and Exceptions no longer tabs (DETAIL)
        "techedit": [("techedit", "Copy Review"), ("stylesheet", "Style Sheet"), ("readability", "Readability"), ("truth", "Facts and Numbers")],   # MP1; 4.229.0 (TE1); 4.355.0 (LU-1)
        "drafts": [("drafts", "Status"), ("reviews", "Color Reviews"),   # 4.229.0 (TE1): Edit left for Technical Editing
                     # 4.114.0: the acronyms left for their own menu item
                   ("markups", "Reviewer markups"), ("graphics", "Graphics")],   # 4.118.0 (M4): Graphics, off the menu
        # 4.114.0 (his words of 2026-12-05: "I think I need the menu item on the left specifically for acronyms abbreviations and
        # units back"): the customer's documents and our drafts, two tabs of one menu item, in the words of
        # claude/stationkeeper-acronyms-direction.md (its step AC1 adds Changes and The list, and takes Shred's group off)
        # 4.121.0 (AC1): The list is a tab of its own, with Found in (Customer, Our text, Our figure); 4.123.0 (AC3): Changes
        "acronyms": [("acronyms", "Decide"), ("acrlist", "Lists"), ("draftacr", "First use")],   # 4.169.0 (NT1; T1, T5a, T6): the steps of the job; 4.230.0 (DL1, his card DL-Q1 "On Lists, Changes tab goes")   # 4.25.3: a reviewer's commented PDF of a draft                # 4.4.0: Acronyms, each volume's draft against the list
        "deliverables": [("deliverables", "Deliverables"), ("finalcheck", "Submission Check"), ("postsub", "After Submission")],   # MP1 (MP-Q3): Submit
        "templates": [("templates", "Templates"), ("tplprofiles", "From profiles"), ("profiles", "Effort Profiles")],   # 4.28.0, 4.28.2; 4.29.1: Template Studio is Setup's
        "audit": [("audit", "Audit"), ("applyword", "Apply in Word"), ("fixcopy", "Fix a Copy")]}   # 3.58.0  # 3.39.0: what the team needs from its own experts
HEAD_OF = {k: h for h, tabs in TABS.items() for k, _t in tabs}
HEAD_OF.update({k: "assign" for k in ("subpass", "comppass", "delivpass")})   # 4.112.0: the passes' keys open the one Shred
GONE = {"evalcrit": "assignto"}               # 4.112.0 (SM5): Evaluation Criteria is set on Matrix > Assign's M rows
ON_MATRIX = {"assignto": "all", "linkcheck": "unplaced"}   # 4.115.0 (M1): Assign and Check, once Matrix's tabs: Matrix, By requirement
DETAIL = {"redline": ("rcheck", "exceptions"), "deliverables": ("qa", "checks", "requirements")}; HEAD_OF.update({"rcheck": "redline", "exceptions": "redline", "requirements": "deliverables", "qa": "deliverables", "checks": "deliverables", "docs": "library", "impact": "library", "compare": "library", "dashboard": "home", "place": "assign", "prove": "assign", "crosswalk": "assign"})   # pages opened from inside another
# MP1: a page that is no tab of its own lights the tab it opens from (its button or its mode), under that tab's pillar;
# it keeps its own title, except Shred's passes and views, which are the Shred page itself
SHOWN_AS = {"subpass": "assign", "comppass": "assign", "delivpass": "assign", "shredlist": "assign", "shredacc": "assign", "sort": "assign",
            "verify": "assign", "place": "matrix", "prove": "matrix", "crosswalk": "matrix", "structpass": "outline",
            "setup": "setups", "structure": "setups", "storyboards": "setups", "studio": "setups",
            "calendar": "schedule", "tasks": "schedule", "meetings": "schedule",   # 4.326.0 (OS-1)
            "keywords": "finalcheck", "qa": "finalcheck", "checks": "finalcheck", "requirements": "finalcheck"}
HEAD_OF.update({k: HEAD_OF[t] for k, t in SHOWN_AS.items()})
REVIEW_VIEWS = ("shredlist",)          # 4.54.0: On the page and As a table; Accuracy and Theme tags are Quick tools
TOOL_PAGES = ("shredacc", "sort")
TEAM, TEMPLATES = ("rules", "audit", "refs"), ("styles", "prodstd", "designs")   # 4.28.0: the standards have their own group
# the menu entry each page lights up
ENTRIES = tuple(k for _g, items in RAIL for k, _t in items)
RAIL_OF = {k: h for k, h in HEAD_OF.items() if h in ENTRIES}
RAIL_OF.update({k: k for k in ENTRIES})
RAIL_OF.update({k: "assign" for k in REVIEW_VIEWS})
RAIL_OF.update({k: "assign" for k in TOOL_PAGES})                       # 4.158.0 (QT2): Themes and Accuracy are Shred's
RAIL_OF.update({k: "drafts" for k in ("audit", "applyword", "fixcopy")})   # 4.126.0 (S1): Check a Draft; 4.158.0: a button on Drafts
RAIL_OF.update({"storyboards": "assign", "setup": "assign", "structure": "assign", "exportall": "home", "lists": "acronyms",
                "acrlist": "acronyms", "verify": "assign", "record": "home", "home": "home", "place": "assign", "prove": "assign"})   # 4.1.0: the Acro List is part of Acros & Abs; 4.2.0: page by page check
RAIL_OF.update({"effortfmt": "prodstd", "setfmt": "tplsets", "globalstd": "tplsets", "qpstd": "designs", "layoutstd": "prodstd", "formatstd": "prodstd", "pagenums": "prodstd", "team": "settings"})   # 4.60.0: Team defaults opens from Settings
RAIL_OF.update({k: "prodstd" for k in ("templates", "tplprofiles", "profiles")})   # 4.333.0: reached from a set
MATRIX_UNDO = {"home", "reviews", "docs", "compare", "impact", "structure", "prove", "crosswalk", "matrix", "setup", "setups", "outline"}   # 3.18.2:
# pages that change the matrix (decisions, the structure, placements, setup) share its Undo steps; Review has its own
VIEWS = {}                     # 3.90.0 views of Review's maps; 4.3.0: place, crosswalk and prove are the Shred page (placemode)
BETA = {"fixcopy", "applyword"}                                  # 3.16.0: tools still being proven, marked Beta in the menu and on the page
STANDARDS = tuple(k for g, items in RAIL if g == FORMATTING for k, _t in items)   # 4.229.0: by name
GROUP_OF = {k: (FORMATTING if e in STANDARDS else "") for k, e in RAIL_OF.items()}   # 4.60.0: no step numbers; 4.333.0: setplace.crumb says it
GROUP_OF.update({"settings": "", "efforts": "", "mywork": "", "tools": "", "team": ""})


def tabs_of(step, title):
    """The tabs shown with page `step` (title(key) gives a page's name): its pillar's tabs, with a detail page a report
    line opens added after the tab it belongs to while it is open (4.91.0 DETAIL), or None for a page with no tabs.
    The tab lit is step itself, or the tab it is SHOWN_AS (MP1)."""
    head = HEAD_OF.get(step, step)
    tabs = list(TABS.get(head) or [])
    if not tabs:
        return None, step
    keys = [k for k, _t in tabs]
    if step in DETAIL.get(head, ()):
        at = keys.index(SHOWN_AS[step]) + 1 if SHOWN_AS.get(step) in keys else 1
        tabs.insert(at, (step, title(step)))
        return tabs, step
    if step in keys:
        return tabs, step
    if SHOWN_AS.get(step) in keys:
        return tabs, SHOWN_AS[step]
    return None, step


PILLARS = ("assign", "acronyms", "techedit")   # MP1 (call c): his pillars open on the tab last used in this effort


def remember(w, step, lit):
    """MP1 (call c): the tab of a pillar in view now, kept for the open effort while the window is open."""
    head = HEAD_OF.get(step, step)
    if head in PILLARS and lit in dict(TABS.get(head, [])):
        w.__dict__.setdefault("_last_tab", {})[(getattr(w, "effort_name", ""), head)] = lit


def last_tab(w, key):
    """The page a menu entry opens: a pillar's tab last used in this effort, else the entry itself (its first tab)."""
    return (getattr(w, "_last_tab", None) or {}).get((getattr(w, "effort_name", ""), key), key) if key in PILLARS else key


def members(key):
    """The page keys a menu item holds: itself, or its tabs (Team: every team tool; Review: its views too)."""
    return [k for k, _t in TABS.get(key, [(key, "")])] + (list(REVIEW_VIEWS) if key == "assign" else [])
