"""LR4 (4.167.0, claude/stationkeeper-acronyms-direction.md, Learning from his decisions): Not a term, learned across
efforts. Each Not a term is noted against the effort it was made in, on this PC (acronym_not_terms.json beside the
acronym database, formats: acronym not terms 1). A term called Not a term in three efforts is offered once on its card:
"Not a term in 3 efforts. Leave it out of every effort?" Yes puts it on the Exclusion List (acrdb); No is remembered
and the card never asks again. Rules only (No AI); nothing leaves the PC."""
import json, os

FILE = "acronym_not_terms.json"
FORMAT = 1
AT = 3                                     # efforts before the card asks


def path(folder=None):
    if folder is None:
        import app_gui as A
        folder = A.DATA_DIR
    return os.path.join(folder, FILE)


def load(folder=None):
    """{term: {"efforts": [names], "asked": "" | "yes" | "no"}}."""
    try:
        with open(path(folder), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    t = d.get("terms") if isinstance(d, dict) else None
    return {k: {"efforts": list(v.get("efforts") or []), "asked": v.get("asked") or ""} for k, v in (t or {}).items()
            if isinstance(v, dict)}


def _save(rows, folder=None):
    p = path(folder)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"format": FORMAT, "terms": rows}, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def note(terms, effort, on=True, folder=None):
    """Not a term in this effort (on), or not any more (off). Returns how many changed."""
    if not effort:
        return 0
    rows, n = load(folder), 0
    for t in terms:
        r = rows.setdefault(t, {"efforts": [], "asked": ""})
        if on and effort not in r["efforts"]:
            r["efforts"].append(effort); n += 1
        elif not on and effort in r["efforts"]:
            r["efforts"].remove(effort); n += 1
        if not r["efforts"] and not r["asked"]:
            rows.pop(t)
    if n:
        try:
            _save(rows, folder)
        except OSError:
            import diag
            diag.swallowed()
            return 0
    return n


def offer(term, folder=None):
    """How many efforts called it Not a term, when the card should ask (at least AT and never asked), else 0."""
    r = load(folder).get(term)
    if not r or r["asked"] or len(r["efforts"]) < AT:
        return 0
    try:
        import acrdb
        if acrdb.on_exclusion_list(term):
            return 0
    except Exception:  # noqa: BLE001  the database cannot be read: ask anyway
        import diag
        diag.swallowed()
    return len(r["efforts"])


def answer(term, yes, category="Acronym", folder=None):
    """Yes: onto the Exclusion List (raises PermissionError while the database is open in Excel). No: never asked again."""
    rows = load(folder)
    r = rows.setdefault(term, {"efforts": [], "asked": ""})
    if yes:
        import acrdb
        acrdb.exclusion_add([(term, category, f"Not a term in {len(r['efforts'])} efforts")])
    r["asked"] = "yes" if yes else "no"
    _save(rows, folder)
    return r["asked"]
