"""Roles and Preview tools (3.13.0): which tools each role opens, and which tools the team has turned on.

A role profile picks the tools a person opens: Proposal Manager (every tool), Production, Author, Reviewer, Capture.
Tools for another role stay in the menu, greyed; opening one says who it is for and who can change the role, instead
of opening it. A person can hide them (Settings). This is guidance for a shared way of working, not security: the app
runs on each person's PC.

The role comes from the open effort first: People and roles there (the proposal manager assigns it), or the effort's
proposal manager (Edit details). With no effort open, or a person the effort does not name, it is the person's own
choice (Customize... on the Effort Dashboard).

Preview tools are still being proven on real documents. They stay off for the whole team until the proposal manager
turns them on (Settings > Team defaults); a team pack carries the choice so every PC agrees.
Rules only; nothing leaves the PC."""
import json, os

PM = "Proposal Manager"
PROFILES = ("Proposal Manager", "Production", "Author", "Reviewer", "Capture")
ALWAYS = {"shredlist", "redline", "rcheck", "exceptions", "markups", "graphics", "overview", "tasks", "calendar", "activity", "efforts", "mywork", "home", "deliverables", "evalcrit", "sort", "settings", "tools", "refs"}   # 3.63.0: Evaluation Criteria   # 3.53.0: Quick tools, Team References
TOOLS = {
    "Production": {"studio", "applyword", "shredacc", "techedit", "library", "ours", "requirements", "matrix", "setup", "setups", "acronyms", "acrlist", "finalcheck", "qa", "lists", "checks", "fixcopy", "audit",
                   "formatstd", "styles", "qpstd", "layoutstd", "designs", "profiles", "templates", "tplprofiles", "prodstd", "rules", "effortfmt", "postsub", "keywords", "exportall", "drafts"},
    "Author": {"techedit", "library", "ours", "compare", "requirements", "custqa", "assign", "setup", "setups", "storyboards", "truth", "acronyms",
               "acrlist", "keywords", "drafts"},
    "Reviewer": {"finalcheck", "techedit", "reviews", "library", "ours", "compare", "assign", "prove", "matrix", "truth", "checks", "audit"},
    "Capture": {"library", "ours", "read", "compare", "requirements", "custqa", "structure", "setups", "assign", "crosswalk", "storyboards", "truth"},
}
for _r, _ks in TOOLS.items():                       # 4.4.0: Drafts > Acronyms follows Drafts
    if "drafts" in _ks:
        _ks.add("draftacr")
        _ks.add("acrchanges")                       # 4.123.0 (AC3): Acronyms > Changes follows Our drafts
for _r, _ks in TOOLS.items():                       # 4.227.0 (TE1): the Technical Editing pages follow Copy review
    if "techedit" in _ks:
        _ks.update(("stylesheet", "readability"))
for _r, _ks in TOOLS.items():                       # 4.3.0: Matrix & Outline's Place and Outline follow Shred and Setup
    if _ks & {"assign", "matrix"}:
        _ks.add("place")
    if _ks & {"setups", "structure"}:
        _ks.add("outline")
for _r in ("Author", "Reviewer", "Capture"):           # 4.43.1 (ST48): everyone opens the gallery to look inside a template
    TOOLS[_r].add("templates")                          # and export it; building and changing is for BUILDERS
BUILDERS = (PM, "Production")                           # 4.43.1 (ST47, ST48): who builds, changes and archives templates


def builds_templates(profile):
    """Whether this profile builds, changes and archives templates and their page layouts and numbering."""
    return profile in BUILDERS


# a role written in People and roles (the team's own words) -> the profile it means; first match wins
WORDS = (("proposal manager", PM), ("capture manager", "Capture"), ("production", "Production"), ("desktop", "Production"),
         ("publish", "Production"), ("editor", "Production"), ("graphic", "Production"), ("review", "Reviewer"),
         ("pink team", "Reviewer"), ("red team", "Reviewer"), ("gold team", "Reviewer"), ("capture", "Capture"),
         ("business development", "Capture"), ("author", "Author"), ("writer", "Author"), ("lead", "Author"),
         ("sme", "Author"), ("subject matter", "Author"), ("contributor", "Author"))
PREVIEW = {"fixcopy": ("Fix a Copy", "fixes drafts into dated copies"),
           "template": ("Make a .dotx template", "writes templates from a profile")}
ACCESS_FILE = "team_access.json"


def profile_of(role_text):
    """The profile a role written in the team's words means, or ''."""
    low = " " + (role_text or "").casefold() + " "
    if low.strip() in ("pm",):
        return PM
    for w, p in WORDS:
        if w in low:
            return p
    return ""


MENU = ("tools", "mywork", "efforts", "home", "deliverables", "evalcrit", "effortfmt", "record", "reviews", "postsub", "library", "ours", "read", "compare", "requirements",
        "custqa", "structure", "outline", "shredacc", "assign", "place", "sort", "prove", "crosswalk", "matrix", "setup", "setups", "storyboards", "drafts", "draftacr", "acrchanges", "truth", "acronyms", "acrlist", "techedit", "stylesheet", "readability",
        "keywords", "finalcheck", "qa", "lists", "checks", "fixcopy", "audit", "studio", "applyword", "formatstd", "styles", "qpstd", "layoutstd", "designs", "profiles", "templates", "tplprofiles", "rules", "refs", "exportall", "settings", "prodstd")


def allowed(profile, step):
    """Whether a profile opens a page. Pages that are not in the menu (inside other pages) are always open."""
    if profile not in TOOLS or step in ALWAYS or step not in MENU:
        return True
    return step in TOOLS[profile]


def roles_for(step):
    """The profiles that open a page, the proposal manager first."""
    return [PM] + [p for p in PROFILES[1:] if step in TOOLS[p]]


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
    return (own_role if own_role in PROFILES else PM), "own"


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


# ------------------------------------------------------------------ "For this stage"
STAGE_TOOLS = ((("intake", "kickoff", "kick-off", "capture", "start", "rfp release", "solicitation"), ("library", "read", "requirements", "custqa")),
               (("plan", "outline", "strategy", "storyboard"), ("structure", "outline", "setups", "assign", "place", "crosswalk", "storyboards", "truth")),
               (("draft", "author", "writ"), ("setup", "assign", "truth", "acronyms", "compare")),
               (("pink",), ("reviews", "matrix", "compare")),
               (("red",), ("reviews", "prove", "qa", "truth")),
               (("gold", "white", "final", "production", "pubs", "publish"), ("checks", "qa", "lists", "audit", "fixcopy")),
               (("submit", "submitted", "post", "debrief", "lessons"), ("postsub", "keywords", "exportall")))


def stage_tools(stage):
    """The tools suggested for a stage: its own list (stage["tools"]) or, by its name, the defaults above."""
    if isinstance(stage, dict) and stage.get("tools"):
        return [k for k in stage["tools"] if isinstance(k, str)][:6]
    name = (stage.get("name", "") if isinstance(stage, dict) else str(stage or "")).casefold()
    for words, tools in STAGE_TOOLS:
        if any(w in name for w in words):
            return list(tools)
    return []
