"""Units of measurement (3.31.0; one home since 4.153.0, LT2): the team's units live in the acronym database as Type Unit,
each with what it means, its system and Always listed (was Settings > Units of measurement and its "In every table").
Make templates fills the Units of Measurement element from the database's Always listed units, then the effort's own
(captured in Shred: they also join the effort's acronym list as Type Unit), each unit once, in order.

The old <config>/units.json is read once and its units go into the database (the file keeps them under "moved"), so an
Our data file from before still brings its units in. Rules only; nothing leaves the PC."""
import datetime, json, os

FILE = "units.json"
SYSTEMS = ("", "SI", "US customary", "Imperial", "Other")
ALWAYS_COL, SYSTEM_COL = "Always listed", "System"
_YES = ("yes", "y", "true", "1", "x")


def _path(config_dir):
    return os.path.join(config_dir, FILE)


def _clean(u):
    return {"unit": " ".join(str(u.get("unit") or "").split())[:40], "meaning": " ".join(str(u.get("meaning") or "").split())[:160],
            "system": str(u.get("system") or "") if str(u.get("system") or "") in SYSTEMS else "", "always": bool(u.get("always"))}


def is_unit(category):
    return str(category or "").strip().casefold().startswith("unit")


def _db_units(rows):
    out = []
    for r in rows:
        if not is_unit(r[1]) or str(r[3] or "Include").capitalize() != "Include" or not str(r[0]).strip():
            continue
        extra = r[4] if len(r) > 4 and isinstance(r[4], dict) else {}
        out.append(_clean({"unit": r[0], "meaning": r[2], "system": extra.get(SYSTEM_COL, ""),
                           "always": str(extra.get(ALWAYS_COL, "")).strip().casefold() in _YES}))
    return out


def _row(u):
    return [u["unit"], "Unit", u["meaning"], "Include", {ALWAYS_COL: "Yes" if u["always"] else "", SYSTEM_COL: u["system"]}]


def move_old(config_dir):
    """units.json's units into the database, once (each unit and meaning once). Returns how many went in."""
    p = _path(config_dir) if config_dir else ""
    if not p or not os.path.isfile(p):
        return 0
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return 0
    rows = d.get("units") if isinstance(d, dict) else d
    old = [_clean(u) for u in (rows or []) if isinstance(u, dict) and str(u.get("unit") or "").strip()]
    if not old:
        return 0
    import app_gui as A
    db = A.read_db_rows()
    have = {(u["unit"].casefold(), u["meaning"].casefold()) for u in _db_units(db)}
    new = [u for u in old if (u["unit"].casefold(), u["meaning"].casefold()) not in have]
    if new:
        A.write_db_rows(db + [_row(u) for u in new])
    keep = {"format": 1, "units": [], "moved": {"to": "acronym database", "on": datetime.date.today().isoformat(), "units": old}}
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(keep, f, indent=1, ensure_ascii=False)
    os.replace(p + ".tmp", p)
    return len(new)


def load(config_dir=None):
    """The team's units: the database's Unit rows (after moving any old units.json in)."""
    import app_gui as A
    try:
        move_old(config_dir)
        return _db_units(A.read_db_rows())
    except Exception:                                   # noqa: BLE001 (open in Excel, unreadable: no units)
        import diag
        diag.swallowed()
        return []


def save(config_dir, rows):
    """The database's Unit rows become these (every other row kept as it is)."""
    import app_gui as A
    rows = [_clean(u) for u in rows if str(u.get("unit") or "").strip()]
    db = [r for r in A.read_db_rows() if not (is_unit(r[1]) and str(r[3] or "Include").capitalize() == "Include")]
    A.write_db_rows(db + [_row(u) for u in rows])
    return rows


def to_effort_list(host, rec, xid):
    """4.153.0 (LT2): a unit captured in Shred joins the effort's acronym list as Type Unit, with the value as its meaning
    (or the team's meaning). Returns the unit, or ""."""
    ap = getattr(host, "acronym_page", None)
    if ap is not None and ap.session is None and getattr(host, "ws", None) is not None:
        try:
            ap.load()
        except Exception:                               # noqa: BLE001 (the capture is kept all the same)
            import diag
            diag.swallowed()
    session = getattr(ap, "session", None)
    if session is None or session.effort is None or rec is None or not xid:
        return ""
    import excerpts as EX
    import acrmore as AM
    x = EX.get(rec, xid) or {}
    unit = " ".join(EX.text_of(x).split())[:40]
    if not unit:
        return ""
    team = {u["unit"].casefold(): u for u in load()}
    meaning = (x.get("value") or (team.get(unit.casefold()) or {}).get("meaning", "")).strip()
    AM.add_manual(session, unit, "Unit", meaning, "", ("results", "list"))
    return unit


def for_effort(config_dir, rec=None):
    """[(unit, meaning, system)] for a Units of Measurement table: the team's units set Always listed, then the units
    captured in this effort (the words as the unit, the value as what it means, the note as its system), each unit once;
    a team unit's meaning fills in a captured unit with none."""
    team = load(config_dir) if config_dir else []
    by = {u["unit"].casefold(): u for u in team}
    out, seen = [], set()
    for u in team:
        if u["always"]:
            out.append((u["unit"], u["meaning"], u["system"])); seen.add(u["unit"].casefold())
    if rec is not None:
        import excerpts as EX
        for x in EX.excerpts(rec, "unit"):
            unit = " ".join(EX.text_of(x).split())[:40]
            if not unit or unit.casefold() in seen:
                continue
            t = by.get(unit.casefold()) or {}
            out.append((unit, x.get("value") or t.get("meaning", ""), x.get("note") or t.get("system", "")))
            seen.add(unit.casefold())
    return out
