"""Branding and the effort's identity (2.88.0).

- The effort's identity travels with the effort (record.json "identity", the effort picture in its data folder): the
  proposal manager, the sensitivity marking (Not CUI, CUI, Proprietary, or the team's own words), and the effort's own
  spots (label and value: capture manager, contract vehicle, value, anything). Client and solicitation stay in the
  effort list as before. Everyone who opens the effort sees the same facts, and packages and backups carry them.
- Company logos are the team's branding: up to three pictures (a prime and its teammates) in the app's config folder on
  this PC, shown at the top of the menu. The 2.89 team pack carries them.
- The Effort home layout is personal: each Windows user picks a role (Proposal Manager, Production, Author, Reviewer,
  Capture) for a starting layout, then shows, hides and orders the sections. Kept in that person's settings, never in
  the effort.
Pictures are only copied and made smaller (Pillow); nothing is read from them. Rules only (No AI); nothing leaves the PC.
"""
import datetime, json, os, re, shutil
from counted import s as _pl

PICTURE = "effort picture.png"        # the same file the classic window used (2.48.0), so older efforts keep theirs
KEEP = 800                            # a stored picture is at most this many pixels on its long side
LOGO_DIR = "brand"
LOGO_MAX = 3
PIC_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".gif")

# ------------------------------------------------------------------ sensitivity marking
NOT_SET, NOT_CUI, CUI, PROPRIETARY = "", "Not CUI", "CUI", "Proprietary"
MARKINGS = (NOT_CUI, CUI, PROPRIETARY)
MARK_TONE = {NOT_CUI: "ok", CUI: "cui", PROPRIETARY: "warn"}


def marking(sens):
    """(text for the strip across every page, tone) or None when the effort needs no strip.
    Not CUI and not set show no strip; CUI and every other marking do."""
    s = " ".join(str(sens or "").split())
    if not s or s == NOT_CUI:
        return None
    return s.upper() if s.upper().startswith("CUI") else s, MARK_TONE.get(s, "cui" if s.upper().startswith("CUI") else "warn")


def tone(sens):
    s = " ".join(str(sens or "").split())
    if not s:
        return "head"
    return MARK_TONE.get(s, "cui" if s.upper().startswith("CUI") else "warn")


# ------------------------------------------------------------------ the effort's identity
def identity(rec):
    d = dict(rec.data.get("identity") or {})
    return {"pm": d.get("pm", ""), "sensitivity": d.get("sensitivity", ""),
            "fields": [{"label": f.get("label", ""), "value": f.get("value", "")} for f in d.get("fields", []) if f.get("label")]}


def _clean(s, n=120):
    return " ".join(str(s or "").split())[:n]


def set_identity(rec, pm=None, sensitivity=None, fields=None, who=None):
    """Saves what changed and logs it on the timeline. fields: [{label, value}] in the order shown."""
    cur = identity(rec)
    new = dict(cur)
    if pm is not None:
        new["pm"] = _clean(pm, 80)
    if sensitivity is not None:
        new["sensitivity"] = _clean(sensitivity, 60)
    if fields is not None:
        seen, out = set(), []
        for f in fields:
            lab = _clean(f.get("label"), 40)
            if lab and lab.casefold() not in seen:
                seen.add(lab.casefold())
                out.append({"label": lab, "value": _clean(f.get("value"), 200)})
        new["fields"] = out
    if new == cur:
        return False
    said = []
    if new["pm"] != cur["pm"]:
        said.append(f"proposal manager {new['pm'] or '(none)'}")
    if new["sensitivity"] != cur["sensitivity"]:
        said.append(f"sensitivity {new['sensitivity'] or '(not set)'}")
    if new["fields"] != cur["fields"]:
        said.append("effort spots")
    rec.data["identity"] = new
    rec.log("effort", "Effort details: " + "; ".join(said), who=who, save=True)
    return True


def proposal_manager(rec, ident=None):
    """The named proposal manager, else the team member whose role says so."""
    ident = ident or identity(rec)
    if ident["pm"]:
        return ident["pm"]
    try:
        for m in rec.team():
            if "proposal manager" in (m.get("role") or "").casefold():
                return m["name"]
    except Exception:
        pass
    return ""


# ------------------------------------------------------------------ pictures
def _store(src, dst, keep=KEEP):
    """Copies a picture as PNG, at most keep pixels on its long side. Returns dst."""
    from PIL import Image
    with Image.open(src) as im:
        im.load()
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA")
        if max(im.size) > keep:
            im.thumbnail((keep, keep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = dst + ".tmp"
        im.save(tmp, "PNG")
    os.replace(tmp, dst)
    return dst


def picture_path(data_dir):
    return os.path.join(data_dir, PICTURE)


def has_picture(data_dir):
    return bool(data_dir) and os.path.isfile(picture_path(data_dir))


def set_picture(data_dir, src):
    if not os.path.splitext(src)[1].lower() in PIC_EXTS:
        raise ValueError("not a picture")
    return _store(src, picture_path(data_dir))


def clear_picture(data_dir):
    p = picture_path(data_dir)
    if os.path.isfile(p):
        os.remove(p)
        return True
    return False


def logo_dir(config_dir):
    return os.path.join(config_dir, LOGO_DIR)


def baked_dir():
    """3.0.3: the company logos built into the program (assets/brand/logo_*.png, bundled by the build)."""
    import sys
    for base in (getattr(sys, "_MEIPASS", ""), os.path.dirname(os.path.abspath(__file__))):
        d = os.path.join(base, "assets", "brand")
        if base and os.path.isdir(d):
            return d
    return ""


def logo_folder():
    """4.202.0: the folder in the program files where a company logo goes (his ask 2026-12-16): assets\\brand inside the
    program (the _internal folder of an installed copy). Shown on Settings; it may not exist yet."""
    import sys
    base = getattr(sys, "_MEIPASS", "") or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "assets", "brand")


_LOGO_NAME = re.compile(r"(logo_.+?)(?:_(dark|light))?\.png", re.I)


def _logo_files(d, dark=None):
    """One logo per slot (logo_01 to logo_03), in order. 4.202.0: a slot may have a file for each look: logo_01_dark.png
    for the dark look, logo_01_light.png for the light look, logo_01.png for both. dark True or False picks that look's
    file first, then the plain one, then the other look's; None (no look, as a team pack) picks the plain one first."""
    if not d or not os.path.isdir(d):
        return []
    slots = {}
    for f in sorted(os.listdir(d)):
        m = _LOGO_NAME.fullmatch(f)
        if m:
            slots.setdefault(m.group(1).lower(), {})[(m.group(2) or "").lower()] = os.path.join(d, f)
    order = ("dark", "", "light") if dark else ("", "light", "dark") if dark is None else ("light", "", "dark")
    return [next(slots[k][o] for o in order if o in slots[k]) for k in sorted(slots)][:LOGO_MAX]


def baked_logos(dark=None):
    return _logo_files(baked_dir(), dark)


def on_dark(path):
    """4.202.0: a logo made for the dark look (logo_01_dark.png) sits on the dark menu itself; every other logo sits on a
    white plate, so a logo with white in it shows in both looks once it has its own dark file."""
    return os.path.basename(path).lower().endswith("_dark.png")


def logos(config_dir, dark=None):
    """The company logos in their order: [path]. 3.0.3: the ones built into the program win; a team pack's (or older
    ones kept on this PC) show only when the program has none. Nobody adds a logo by hand any more."""
    return baked_logos(dark) or _logo_files(logo_dir(config_dir), dark)


def add_logo(config_dir, src):
    have = logos(config_dir)
    if len(have) >= LOGO_MAX:
        raise ValueError(f"at most {LOGO_MAX} logos")
    if not os.path.splitext(src)[1].lower() in PIC_EXTS:
        raise ValueError("not a picture")
    n = 1 + max([int(os.path.basename(p)[5:-4]) for p in have if os.path.basename(p)[5:-4].isdigit()] or [0])
    return _store(src, os.path.join(logo_dir(config_dir), f"logo_{n:02d}.png"), keep=600)


def remove_logo(config_dir, path):
    if os.path.dirname(os.path.abspath(path)) == os.path.abspath(logo_dir(config_dir)) and os.path.isfile(path):
        os.remove(path)
        return True
    return False


def move_logo(config_dir, path, step):
    """Moves a logo earlier (-1) or later (+1) by renumbering the files."""
    have = logos(config_dir)
    if path not in have:
        return False
    i = have.index(path); j = i + step
    if not 0 <= j < len(have):
        return False
    have[i], have[j] = have[j], have[i]
    d = logo_dir(config_dir)
    tmp = []
    for k, p in enumerate(have):
        t = os.path.join(d, f"tmp_{k:02d}.png"); shutil.move(p, t); tmp.append(t)
    for k, t in enumerate(tmp):
        shutil.move(t, os.path.join(d, f"logo_{k + 1:02d}.png"))
    return True


# ------------------------------------------------------------------ the countdown
def countdown(due_iso, now=None, zone="", now_utc=None):
    """(days, hours, minutes, seconds) to the due time, or ('passed', days since) once it has passed; None without one.
    2.92.0: with zone (the submission's time zone key) the due time is read in that zone and compared with the time now
    in UTC (now_utc, else the PC's clock), so a customer three time zones away counts down right. Without a zone it is
    read as this PC's local time."""
    if not due_iso:
        return None
    try:
        due = datetime.datetime.fromisoformat(due_iso)
    except ValueError:
        return None
    if len(due_iso) <= 10:
        due = due.replace(hour=23, minute=59)
    import tzones as TZ
    if zone and TZ.valid(zone) and now is None:
        secs = int((TZ.to_utc(due, zone) - (now_utc or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None))).total_seconds())
    else:
        secs = int((due - (now or datetime.datetime.now())).total_seconds())
    if secs < 0:
        return ("passed", (-secs) // 86400)
    return (secs // 86400, (secs % 86400) // 3600, (secs % 3600) // 60, secs % 60)


def countdown_words(c):
    if c is None:
        return ""
    if c[0] == "passed":
        return "Due date passed" + (f" {c[1]} day{_pl(c[1])} ago" if c[1] else " today")
    d, h, m, s = c
    return f"{d} day{'s' if d != 1 else ''}  {h:02d}:{m:02d}:{s:02d}"


def time_left(c):
    """4.356.0 (D62): the time to the deadline in words, for a line that is read and not watched: "1 hour 59 minutes left"."""
    if c is None:
        return ""
    if c[0] == "passed":
        return "The due time has passed"
    d, h, m = c[:3]
    n = lambda k, w: f"{k} {w}{_pl(k)}"                      # noqa: E731
    parts = [n(d, "day")] + ([n(h, "hour")] if d == 1 and h else []) if d else [n(k, w) for k, w in ((h, "hour"), (m, "minute")) if k]
    return " ".join(parts) + " left" if parts else "Less than a minute left"


def countdown_tone(c):
    if c is None:
        return "head"
    if c[0] == "passed" or c[0] < 3:
        return "crit"
    return "warn" if c[0] < 10 else "accent"


# ------------------------------------------------------------------ the personal Effort home layout
SECTIONS = (("health", "Effort health (the numbers on top)", "wide"),                              # 3.12.0: from the Dashboard
            ("stage", "Stage", "wide"), ("deliverables", "Deliverables", "wide"), ("mywork", "My work", "half"),
            ("goals", "Gate goals", "half"), ("notes", "Notes and open questions", "half"), ("tasks", "Tasks", "half"),
            ("calendar", "Calendar", "half"),
            ("submission", "Submission requirements", "wide"),          # 3.12.0: instructions, formatting and page limits
            ("custqa", "Customer Q&A", "half"),                                                       # 2.98.0
            ("custfocus", "Evaluation and hot buttons", "half"),                                      # 2.99.0
            ("graphics", "Graphic needs", "half"),                                                    # 3.0.4
            ("themes", "Win themes (to edit; they show under the header)", "half"),                   # 3.2.0
            ("coverage", "Volumes, people and page allocation", "half"),  # 3.12.0; 3.16.0: set them here (4.26.0: Compliance review is Shred's bar)
            ("pastdue", "Past due", "half"), ("acronyms", "Acronyms and QA/QC", "half"),
            ("people", "Who has what", "wide"),
            ("meetings", "Meeting notes", "wide"), ("evalcrit", "Evaluation criteria", "half"),   # 3.63.0
            ("info", "Customer information", "wide"), ("timeline", "Timeline", "wide"))
RETIRED = {"formatting": "submission"}     # (4.26.0: "compliance" is no card now; a saved layout that holds it drops it)                           # 3.12.0: a key a saved layout may still hold -> its card now
KEYS = tuple(k for k, _t, _w in SECTIONS)
TITLE = {k: t for k, t, _w in SECTIONS}
WIDTH = {k: w for k, _t, w in SECTIONS}
ROLES = {
    # 3.63.0: meeting notes up front; the deliverables list carries volumes, people and who has what
    "Proposal Manager": ("health", "meetings", "deliverables", "stage", "submission", "goals", "notes", "tasks", "calendar",
                         "pastdue", "evalcrit", "custqa", "custfocus", "graphics", "acronyms", "info", "timeline"),
    "Production": ("health", "deliverables", "meetings", "submission", "graphics", "calendar", "tasks", "stage", "notes", "acronyms",
                   "timeline"),
    "Author": ("mywork", "meetings", "tasks", "notes", "graphics", "calendar", "submission", "stage"),
    "Reviewer": ("stage", "health", "meetings", "calendar", "notes", "tasks", "submission", "evalcrit", "deliverables"),
    "Capture": ("stage", "info", "evalcrit", "meetings", "custfocus", "submission", "custqa", "notes", "calendar", "goals", "timeline"),
    "Graphic designer": ("graphics", "deliverables", "tasks", "calendar", "meetings", "submission", "notes", "stage"),   # 4.283.0 (PR-A)
}
ROLES["Admin"] = ROLES["Proposal Manager"]                    # 4.283.0 (PR-A): Admin sees what the proposal manager sees
ROLE_NAMES = tuple(ROLES)
DEFAULT_ROLE = "Proposal Manager"
ROLE_SAYS = {"Proposal Manager": "The numbers on top, the stage, submission requirements, gate goals, questions and tasks first.",
             "Production": "Deliverables, page limits and dates first.",
             "Author": "What is assigned to you, your tasks and the questions first.",
             "Reviewer": "Where the effort is, the review dates and open questions first.",
             "Capture": "Stage, customer information and questions first.",
             "Graphic designer": "Graphic needs, deliverables and dates first.",
             "Admin": "The proposal manager's layout; every tool opens."}


def _known(role):
    """4.283.0 (PR-A): a role this version ships or one the team added (roleaccess)."""
    if role in ROLES:
        return True
    import roleaccess as RA
    return role in RA.profiles()


def preset(role, team=None):
    """A role's starting layout: the team's (a team pack, 2.89.0) where it has one, else the built-in one."""
    team = team or {}
    shown = _keys(team.get(role) or ROLES.get(role, ROLES[DEFAULT_ROLE])) or list(ROLES[DEFAULT_ROLE])
    return {"role": role if _known(role) else DEFAULT_ROLE, "order": shown + [k for k in KEYS if k not in shown], "hidden":
            [k for k in KEYS if k not in shown], "custom": False}


def _keys(ks):
    out = []
    for k in ks:
        k = RETIRED.get(k, k)
        if k in KEYS and k not in out:
            out.append(k)
    return out


def layout(settings, team=None):
    """The person's layout: {role, order (every key), hidden, custom, widths}. team: the team's role layouts. 3.12.0:
    widths {key: "half" | "wide"} where the person set a card's width; a card new since the layout was saved shows."""
    lay = (settings or {}).get("home_layout") or {}
    base = preset(lay.get("role", DEFAULT_ROLE), team)
    widths = {k: w for k, w in (lay.get("widths") or {}).items() if k in KEYS and w in ("half", "wide")}
    if not lay.get("custom"):
        return dict(base, widths=widths)
    order = _keys(lay.get("order", []))
    order += [k for k in base["order"] if k not in order]
    hidden = [k for k in _keys(lay.get("hidden", [])) if k not in _keys([x for x in lay.get("order", []) if x not in lay.get("hidden", [])])]
    return {"role": base["role"], "order": order, "hidden": hidden, "custom": True, "widths": widths}


def shown(lay):
    return [k for k in lay["order"] if k not in lay["hidden"]]


def width(k, widths=None):
    return (widths or {}).get(k) or WIDTH[k]


def rows(keys, widths=None):
    """Pairs half-width sections side by side: [[key] or [key, key]] in order. 3.12.0: widths as the person set them."""
    out, held = [], None
    for k in keys:
        if width(k, widths) == "wide":
            if held:
                out.append([held]); held = None
            out.append([k])
        elif held:
            out.append([held, k]); held = None
        else:
            held = k
    if held:
        out.append([held])
    return out


def custom_layout(role, order, hidden, team=None, widths=None):
    order = _keys(order) + [k for k in KEYS if k not in _keys(order)]
    lay = {"role": role if _known(role) else DEFAULT_ROLE, "order": order, "hidden": _keys(hidden), "custom": True,
           "widths": {k: w for k, w in (widths or {}).items() if k in KEYS and w in ("half", "wide") and w != WIDTH[k]}}
    base = preset(lay["role"], team)
    if lay["order"] == base["order"] and sorted(lay["hidden"]) == sorted(base["hidden"]):
        lay["custom"] = False
    return lay


def to_json(lay):
    return json.loads(json.dumps(lay))
