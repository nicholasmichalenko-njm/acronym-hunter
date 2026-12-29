"""Roles and Preview tools (3.13.0): which tools each role opens, and which tools the team has turned on.

A role profile picks the tools a person opens: Proposal Manager (every tool), Production, Author, Reviewer, Capture,
and since 4.283.0 (PR-A, claude/stationkeeper-roles-direction.md) Graphic designer and Admin (every tool, always).
Each role's tools are the defaults this version ships (TOOLS below) changed by the team's own changes, kept in the
Global Standards folder beside Global Standards.xlsx (ROLES_FILE) so a save reaches every PC that reads it; the team can
add roles of its own. Only the changes are kept, so a later version's new defaults still arrive.
Tools for another role stay in the menu, greyed; opening one says who it is for and who can change the role, instead
of opening it. A person can hide them (Settings). This is guidance for a shared way of working, not security: the app
runs on each person's PC.

The role comes from the open effort first: People and roles there (the proposal manager assigns it), or the effort's
proposal manager (Edit details). With no effort open, or a person the effort does not name, it is the person's own
choice (Customize... on the Effort Dashboard).

Preview tools are still being proven on real documents. They stay off for the whole team until the proposal manager
turns them on (Settings > Global defaults); a team pack carries the choice so every PC agrees.
Rules only; nothing leaves the PC."""
import json, os

PM, AUTHOR = "Proposal Manager", "Author"
DESIGNER, ADMIN = "Graphic designer", "Admin"            # 4.283.0 (PR-A, his card "Keep five, add two")
PROFILES = ("Proposal Manager", "Production", "Author", "Reviewer", "Capture", DESIGNER, ADMIN)
EVERY_TOOL = (ADMIN,)                                     # call a: Admin (decision 105's Stationkeeper Admin) opens every tool
# 4.283.0: Redlining, Submit's Deliverables and Reviewer markups are no longer open to every role whatever its list: they
# are in each built-in role's defaults, so a role's list can leave them out
ALWAYS = {"notes", "shredlist", "graphics", "overview", "tasks", "calendar", "schedule", "activity", "efforts", "mywork", "home", "evalcrit", "sort", "settings", "tools", "refs"}   # 3.63.0: Evaluation Criteria   # 3.53.0: Quick tools, Words and Terms
TOOLS = {
    "Production": {"studio", "applyword", "shredacc", "techedit", "library", "ours", "requirements", "matrix", "setup", "setups", "acronyms", "acrlist", "finalcheck", "qa", "lists", "checks", "audit",
                   "formatstd", "styles", "layoutstd", "designs", "templates", "prodstd", "rules", "effortfmt", "setfmt", "pagenums", "tplsets", "postsub", "keywords", "exportall", "drafts"},
    "Author": {"techedit", "library", "ours", "compare", "requirements", "custqa", "assign", "setup", "setups", "storyboards", "truth", "acronyms",
               "acrlist", "keywords", "drafts"},
    "Reviewer": {"finalcheck", "techedit", "reviews", "library", "ours", "compare", "assign", "matrix", "truth", "checks", "audit"},
    "Capture": {"library", "ours", "read", "compare", "requirements", "custqa", "structure", "setups", "assign", "matrix", "storyboards", "truth"},
    DESIGNER: {"library", "compare", "graphicsreview", "drafts", "reviews", "truth", "finalcheck"},   # 4.283.0 (PR-A)
}
for _r, _ks in TOOLS.items():                       # 4.283.0: once always open; Graphic designer has no Redlining
    _ks.update(("deliverables", "markups") if _r == DESIGNER else ("redline", "rcheck", "deliverables", "markups"))
for _r in ("Production", "Author", "Reviewer"):     # 4.285.0 (GI-A): Graphics Review (Author and Reviewer mark up)
    TOOLS[_r].add("graphicsreview")
for _ks in TOOLS.values():                          # 4.363.0 (LU-2): Check a Draft is on for everyone
    _ks.add("audit")
for _r, _ks in TOOLS.items():                       # 4.4.0: Drafts > Acronyms follows Drafts
    if "drafts" in _ks:
        _ks.add("draftacr")
for _r, _ks in TOOLS.items():                       # 4.229.0 (TE1): the Technical Editing pages follow Copy review; 4.355.0 (LU-1):
    if "techedit" in _ks:                           # Facts and Numbers too, so every role has it
        _ks.update(("stylesheet", "readability", "truth"))
for _r, _ks in TOOLS.items():                       # 4.3.0: Matrix and Outline follow Shred and Setup
    if "assign" in _ks:                             # 4.363.0 (LU-4): who placed on Place does it on Matrix
        _ks.add("matrix")
    if _ks & {"setups", "structure"}:
        _ks.add("outline")
for _r, _ks in TOOLS.items():                       # 4.369.0 (RP-1): Resumes, beside Check a Draft; a designer has none to check
    if _r != DESIGNER:
        _ks.add("resumes")
TOOLS[DESIGNER].discard("draftacr")                 # 4.283.0: First use is Acronyms', not Drafts', now
for _r in ("Author", "Reviewer", "Capture", DESIGNER):   # 4.43.1 (ST48): everyone opens the gallery to look inside a template
    TOOLS[_r].add("templates")                          # and export it; building and changing is for BUILDERS
BUILDERS = (PM, "Production", ADMIN)                         # 4.43.1 (ST47, ST48): who builds, changes and archives templates


def builds_templates(profile):
    """Whether this profile builds, changes and archives templates and their page layouts and numbering."""
    return profile in BUILDERS


# a role written in People and roles (the team's own words) -> the profile it means; first match wins
WORDS = (("proposal manager", PM), ("capture manager", "Capture"), ("graphic", DESIGNER), ("designer", DESIGNER),
         ("illustrat", DESIGNER), ("production", "Production"), ("desktop", "Production"),   # 4.283.0: graphic was Production
         ("publish", "Production"), ("editor", "Production"), ("review", "Reviewer"),
         ("pink team", "Reviewer"), ("red team", "Reviewer"), ("gold team", "Reviewer"), ("capture", "Capture"),
         ("business development", "Capture"), ("author", "Author"), ("writer", "Author"), ("lead", "Author"),
         ("sme", "Author"), ("subject matter", "Author"), ("contributor", "Author"))
PREVIEW = {"fixcopy": ("Make a Fixed Copy", "a button on Drafts > Check a Draft: fixes a draft into a dated copy"),
           "template": ("Make a .dotx template", "writes templates from a profile")}
ACCESS_FILE = "team_access.json"


def profile_of(role_text):
    """The profile a role written in the team's words means, or ''."""
    low = " " + (role_text or "").casefold() + " "
    if low.strip() in ("pm",):
        return PM
    if low.strip() in ("admin", "administrator", "stationkeeper admin"):   # review: whole names only, never "Contracts
        return ADMIN                                                        # Administrator"
    for p in profiles():                                # 4.283.0: a role's own name, the team's added roles too
        if low.strip() == p.casefold():
            return p
    for w, p in WORDS:
        if w in low:
            return p
    return ""


MENU = ("tools", "mywork", "efforts", "home", "deliverables", "evalcrit", "effortfmt", "record", "reviews", "postsub", "library", "ours", "read", "compare", "requirements",
        "custqa", "structure", "outline", "shredacc", "assign", "sort", "matrix", "setup", "setups", "storyboards", "drafts", "draftacr", "truth", "acronyms", "acrlist", "techedit", "stylesheet", "readability",
        "keywords", "finalcheck", "qa", "lists", "checks", "audit", "studio", "applyword", "formatstd", "styles", "layoutstd", "designs", "templates", "tplsets", "setfmt", "pagenums", "rules", "refs", "exportall", "settings", "prodstd", "training", "graphicsreview",
        "redline", "rcheck", "markups", "resumes")   # 4.283.0: no longer always open
TOOLS[PM] = set(MENU) - {"training"}                                   # 4.283.0: every tool by default; the team can change it.
# 4.363.0 (pick B3, LU-6): the Training Library is in no role's list until it is ticked for the one who trains the reader


def allowed(profile, step):
    """Whether a profile opens a page. Pages that are not in the menu (inside other pages) are always open, and so is
    every page for Admin and for a profile no one knows. A page that folded into another is open where that one is."""
    step = FOLDED.get(step, step)
    if profile in EVERY_TOOL or step in ALWAYS or step not in MENU:
        return True
    tools = tools_of(profile)
    return True if tools is None else step in tools


def roles_for(step):
    """The profiles that open a page, the proposal manager first (Admin, who opens every page, is
    named only where no other does)."""
    return [p for p in profiles() if p not in EVERY_TOOL and allowed(p, step)] or [ADMIN]


# ------------------------------------------------------------------ the team's roles (4.283.0, PR-A)
ROLES_FILE = "Stationkeeper roles.json"                # beside Global Standards.xlsx (teamlib.folder)
ROLES_FORMAT = 1                                         # formats.py "team roles"
_team = {"roles": {}, "added": []}                       # the team's changes, as last read (apply) or saved


def roles_path(config_dir):
    import teamlib
    return os.path.join(teamlib.folder(config_dir), ROLES_FILE)


FOLDED = {"place": "matrix", "prove": "matrix", "crosswalk": "matrix",       # 4.363.0 (LU-4): pages that are Matrix's now,
          "qpstd": "designs", "tplprofiles": "templates", "profiles": "templates",
          "fixcopy": "audit"}   # B1, B2: one Quick Parts page, one of templates


MATRIX_FROM = {"Author": {"place"}, "Capture": {"place", "crosswalk"}}   # 4.363.0: had these, not Matrix, before it took them over


def _keys(ch, k, name=""):
    """A role's added or dropped tools, as the menu has them now. One added that folded into another page gives that page.
    One dropped is forgotten, since its new page does much more; but a role that has Matrix only for the pages it took
    over, and had all of those taken away, doesn't get Matrix by it."""
    had = {x for x in (ch.get(k) or []) if isinstance(x, str)}
    if k == "add":
        had = {FOLDED.get(x, x) for x in had}
    elif MATRIX_FROM.get(name, {""}) <= had and "matrix" not in _keys(ch, "add"):
        had.add("matrix")
    return sorted(had & set(MENU))


def _clean(d):
    roles, added = {}, []
    for name in (d.get("added") or []) if isinstance(d, dict) else []:
        if isinstance(name, str) and name.strip() and name not in PROFILES and name not in added:
            added.append(name.strip())
    for name, ch in ((d.get("roles") or {}) if isinstance(d, dict) else {}).items():
        if (name in PROFILES or name in added) and name not in EVERY_TOOL and isinstance(ch, dict):
            roles[name] = {k: _keys(ch, k, name) for k in ("add", "drop")}
    return {"roles": roles, "added": added}


def apply(config_dir):
    """Read the team's roles (the Global Standards folder) so allowed() follows them. Returns them."""
    try:
        with open(roles_path(config_dir), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    _team.clear(); _team.update(_clean(d))
    return _team


def _save(config_dir):
    p = roles_path(config_dir)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"format": ROLES_FORMAT, "added": _team["added"], "roles": _team["roles"]}, f, indent=1)
    os.replace(tmp, p)
    return p


def profiles():
    """Every role: the ones this version ships, then the team's own."""
    return PROFILES + tuple(_team["added"])


def is_added(profile):
    return profile in _team["added"]


def default_tools(profile):
    """The tools this version gives a role (a role the team added starts with none)."""
    return set(TOOLS.get(profile, ()))


def tools_of(profile):
    """The pages a role opens: its defaults with the team's changes; every page for Admin; None for no known role."""
    if profile in EVERY_TOOL:
        return set(MENU)
    if profile not in profiles():
        return None
    ch = _team["roles"].get(profile) or {}
    return (default_tools(profile) | set(ch.get("add") or ())) - set(ch.get("drop") or ())


def set_tools(config_dir, profile, keys):
    """Save a role's pages: kept as what differs from this version's defaults, so later defaults still arrive."""
    apply(config_dir)                                    # review: another PC's save since we read is kept
    if profile in EVERY_TOOL:
        raise ValueError(f"{profile} opens every tool.")
    if profile not in profiles():
        raise ValueError(f"{profile} is not a role.")
    want, base = set(keys) & set(MENU), default_tools(profile)
    ch = {"add": sorted(want - base), "drop": sorted(base - want)}
    if ch["add"] or ch["drop"]:
        _team["roles"][profile] = ch
    else:
        _team["roles"].pop(profile, None)
    _save(config_dir)
    return tools_of(profile)


def changed(profile):
    """True when the team has changed this role's tools from the version's defaults (an added role: always)."""
    return is_added(profile) or bool(_team["roles"].get(profile))


def reset(config_dir, profile):
    """A built-in role back to this version's defaults."""
    apply(config_dir)                                    # review: another PC's save since we read is kept
    _team["roles"].pop(profile, None)
    _save(config_dir)
    return tools_of(profile)


def add_role(config_dir, name, like=""):
    """A role of the team's own, starting with the tools of `like` (or none)."""
    apply(config_dir)                                    # review: another PC's save since we read is kept
    name = " ".join((name or "").split())
    if not name:
        raise ValueError("A role needs a name.")
    if name.casefold() in (p.casefold() for p in profiles()):
        raise ValueError(f"There is already a role named {name}.")
    _team["added"].append(name)
    keys = tools_of(like) if like in profiles() else set()
    if keys:
        _team["roles"][name] = {"add": sorted(keys), "drop": []}
    _save(config_dir)
    return name


def remove_role(config_dir, name):
    """Remove a role the team added (the version's roles stay)."""
    apply(config_dir)                                    # review: another PC's save since we read is kept
    if name not in _team["added"]:
        raise ValueError(f"{name} is one of the version's roles and stays.")
    _team["added"].remove(name)
    _team["roles"].pop(name, None)
    _save(config_dir)


def current(effort_rec=None, my_name="", own_role=""):
    """(profile, where it came from: 'effort', 'pm', 'own')."""
    me = (my_name or "").strip()
    if effort_rec is not None and me:
        try:
            p = profile_of(effort_rec.role_of(me))
            if p:
                return p, "effort"
            import branding as BR
            pm = (BR.proposal_manager(effort_rec, BR.identity(effort_rec)) or "").strip()
            if pm and pm.casefold() == me.casefold():
                return PM, "pm"
        except Exception:
            pass
    return (own_role if own_role in profiles() else PM), "own"


# ------------------------------------------------------------------ Preview tools
def _path(config_dir):
    return os.path.join(config_dir, ACCESS_FILE)


def load(config_dir):
    try:
        with open(_path(config_dir), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


ALWAYS_ON = ("template",)      # 4.29.1 (Nicholas 2026-11-13 answer 23): making a template is on for everyone


def preview_on(config_dir, key):
    return key in ALWAYS_ON or key in (load(config_dir).get("preview_on") or [])


def set_preview(config_dir, key, on):
    d = load(config_dir)
    cur = [k for k in (d.get("preview_on") or []) if k in PREVIEW and k != key]
    if on:
        cur.append(key)
    d["preview_on"] = sorted(cur)
    os.makedirs(config_dir, exist_ok=True)
    tmp = _path(config_dir) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, _path(config_dir))
    return d["preview_on"]
