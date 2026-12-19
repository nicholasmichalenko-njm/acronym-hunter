"""The menu as data (moved out of mainwin.py in 4.175.0 to keep that file within its size): the groups and their
entries (RAIL), each entry's tabs (TABS), the entry and the group every page lights up (RAIL_OF, GROUP_OF), and the
keys that open inside another page. mainwin imports every name here, so `skqt.mainwin.RAIL` still reads the same."""
from .navrail import FORMATTING, TECH_EDIT

# 4.60.0 (Nicholas 2026-11-23, Layout 1; DECISIONS.md): the same menu with or without an effort open; no numbers
# 4.158.0 (QT2, claude/stationkeeper-acronyms-direction.md; his card of 2026-12-07, "Retire it, after programs get
# Acronyms"): Quick tools left the menu; the zones are four. Its loose-file tools are in the top bar's Tools menu
RAIL = [("Effort", [("home", "Overview"), ("library", "Documents"), ("assign", "Shred"), ("matrix", "Matrix"), ("outline", "Outline"),
                    ("setups", "Setup"), ("drafts", "Drafts"), ("acronyms", "Acronyms"), ("deliverables", "Deliverables"),
                    ("redline", "Redlining"), ("finalcheck", "Submission Check")]),   # 4.126.0 (S1): two halves, navrail.HALVES
        # 4.229.0 (TE1; his card of 2026-12-18 19:15 MT, "Section with three pages",
        # claude/stationkeeper-technical-editing-direction.md): Technical Edit leaves Drafts for a section of its own
        (TECH_EDIT, [("techedit", "Copy Review"), ("stylesheet", "Style Sheet"), ("readability", "Readability")]),
        # 4.175.0 (RA1): no Global Standards entry (every standards page has the switch, skqt/stdbar.py); Formatting is an entry
        (FORMATTING, [("styles", "Styles"), ("prodstd", "Formatting"), ("formatstd", "Page Layout"), ("designs", "Quick Parts"),
                      ("templates", "Templates"), ("rules", "Rules"), ("refs", "Team References")]),
        ("Settings", [("activity", "Effort Activity"), ("backup", "Effort Backup"), ("settings", "Settings")])]
STEP_KEYS = tuple(k for k, _t in RAIL[0][1] if k not in ("graphics", "deliverables", "redline", "outline", "authors", "acronyms"))   # the six steps navsteps counts, after Overview
SWITCHER = [("efforts", "All Efforts"), ("mywork", "My Work")]
# 3.16.0: one place per job. Pages that belong to a menu item are tabs under its title, never menu items of their own.
TABS = {"home": [("overview", "Overview"), ("custinfo", "Customer information"), ("calendar", "Calendar"), ("tasks", "Tasks"), ("meetings", "Meetings"), ("authors", "Authors"), ("custqa", "Customer Q&A"), ("datacalls", "Data calls")],   # 4.170.0 (DH1): Documents has no tabs; 4.117.0 (M3)   # 4.61.0: the Overview is the at-a-glance page; Effort settings opens from it; Effort Activity is at the foot of the menu
        # 4.0.0: Changes (was Review's Compare) and Text check (was Review's Verify) are the documents' own
        # 4.0.0: Shred, a stepper (navrail.Stepper); List, Sort, Our structure, L to M and Coverage are ways to see it (no tab
        # repeats its step's name: claude/stationkeeper-steps-decisions-2026-11-10.md, 16)
        # 4.1.0: Rules & Dates (was the Dashboard's Submission Rules) and Evaluation (was Matrix & Outline's) are the shred's
        # 4.112.0 (SM1, his words of 2026-12-04): Shred is one page with one menu on the right; no tabs
        "outline": [("outline", "Outline"), ("structpass", "From the customer's document")],   # 4.115.0 (M1): Matrix has no tabs; 4.73.0: our structure is decided on Outline; 4.66.0 Assign; 4.67.0 Check (Coverage under its More); 4.69.0 the crosswalk under Matrix > More
        "redline": [("redline", "Prepare"), ("rcheck", "Check"), ("exceptions", "Exceptions")],   # 4.61.0: Redlining is an entry of its own again, with the effort's other work
        "setups": [("setups", "Setup"), ("effortfmt", "Effort Formatting"), ("studio", "Template Studio")],   # 4.29.1: it works on the open effort's volume
        "drafts": [("drafts", "Status"), ("reviews", "Color Reviews"),   # 4.229.0 (TE1): Edit left for Technical Editing
                     # 4.114.0: the acronyms left for their own menu item
                   ("truth", "Wall of Truth"), ("markups", "Reviewer markups"), ("graphics", "Graphics")],   # 4.118.0 (M4): Graphics, off the menu
        # 4.114.0 (his words of 2026-12-05: "I think I need the menu item on the left specifically for acronyms abbreviations and
        # units back"): the customer's documents and our drafts, two tabs of one menu item, in the words of
        # claude/stationkeeper-acronyms-direction.md (its step AC1 adds Changes and The list, and takes Shred's group off)
        # 4.121.0 (AC1): The list is a tab of its own, with Found in (Customer, Our text, Our figure); 4.123.0 (AC3): Changes
        "acronyms": [("acronyms", "Decide"), ("acrlist", "Lists"), ("draftacr", "First use")],   # 4.169.0 (NT1; T1, T5a, T6): the steps of the job; 4.230.0 (DL1, his card DL-Q1 "On Lists, Changes tab goes")   # 4.25.3: a reviewer's commented PDF of a draft                # 4.4.0: Acronyms, each volume's draft against the list
        "finalcheck": [("finalcheck", "Report"), ("postsub", "After Submission"), ("keywords", "Keywords")],   # 4.91.0: the two older pages are where a report line opens (DETAIL)
        "templates": [("templates", "Templates"), ("tplprofiles", "From profiles"), ("profiles", "Effort Profiles")],   # 4.28.0, 4.28.2; 4.29.1: Template Studio is Setup's
        "audit": [("audit", "Audit"), ("applyword", "Apply in Word"), ("fixcopy", "Fix a Copy")]}   # 3.58.0  # 3.39.0: what the team needs from its own experts
HEAD_OF = {k: h for h, tabs in TABS.items() for k, _t in tabs}
HEAD_OF.update({k: "assign" for k in ("subpass", "comppass", "delivpass")})   # 4.112.0: the passes' keys open the one Shred
GONE = {"evalcrit": "assignto"}               # 4.112.0 (SM5): Evaluation Criteria is set on Matrix > Assign's M rows
ON_MATRIX = {"assignto": "all", "linkcheck": "unplaced"}   # 4.115.0 (M1): Assign and Check, once Matrix's tabs: Matrix, By requirement
DETAIL = {"finalcheck": ("qa", "checks", "requirements")}; HEAD_OF.update({"requirements": "finalcheck", "qa": "finalcheck", "checks": "finalcheck", "docs": "library", "impact": "library", "compare": "library", "dashboard": "home", "place": "matrix", "prove": "matrix", "crosswalk": "matrix"})   # pages opened from inside another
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
RAIL_OF.update({"globalstd": "styles", "qpstd": "designs", "layoutstd": "formatstd", "team": "settings"})   # 4.60.0: Team defaults opens from Settings
MATRIX_UNDO = {"home", "reviews", "docs", "compare", "impact", "structure", "prove", "crosswalk", "matrix", "setup", "setups", "outline"}   # 3.18.2:
# pages that change the matrix (decisions, the structure, placements, setup) share its Undo steps; Review has its own
VIEWS = {}                     # 3.90.0 views of Review's maps; 4.3.0: place, crosswalk and prove are the Shred page (placemode)
BETA = {"fixcopy", "applyword"}                                  # 3.16.0: tools still being proven, marked Beta in the menu and on the page
STANDARDS = tuple(k for g, items in RAIL if g == FORMATTING for k, _t in items)   # 4.229.0: by name (Technical Editing comes first)
TECH_PAGES = tuple(k for g, items in RAIL if g == TECH_EDIT for k, _t in items)
GROUP_OF = {k: (FORMATTING if e in STANDARDS else TECH_EDIT if e in TECH_PAGES else "") for k, e in RAIL_OF.items()}   # 4.60.0: no step numbers; the group only for the standards
GROUP_OF.update({"settings": "", "efforts": "", "mywork": "", "tools": "", "team": ""})


def members(key):
    """The page keys a menu item holds: itself, or its tabs (Team: every team tool; Review: its views too)."""
    return [k for k, _t in TABS.get(key, [(key, "")])] + (list(REVIEW_VIEWS) if key == "assign" else [])
