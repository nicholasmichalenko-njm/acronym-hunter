"""Fit to the page limit, the app's part (4.301.0, PL-1; claude/stationkeeper-where-things-stand-direction.md): what the Page
Limit window in Word (Stationkeeper Macros) needs and cannot know by itself. The app cannot lay out pages; Word counts.

counts(subject, ticks, plans) -> which pages a volume's limit leaves out, and where that was set
fit_rows(config_dir, rows) -> each size and spacing: the customer's smallest, their words, the page-limited value on Rules,
    and the value the window may offer: the looser of the two, so never tighter than the customer allows
budgets(ws) -> each section's pages from the response structure
Rules only; nothing leaves the PC."""
import os, re

import diag

LINES = {"single": 1.0, "1.15": 1.15, "1.5": 1.5, "double": 2.0}
SPACING_SUBJECT = {"body lines": "Line spacing", "table lines": "Line spacing in tables and figures", "body after": "Space between paragraphs"}
# item (the macros' key), what the window calls it, unit, formatlines' rule, the general rule it falls back to, the preset's key
ITEMS = (
    ("body font", "Body text font", "font", ("body", "font"), None, None),
    ("body size", "Body text size", "pt", ("body", "size"), None, None),
    ("body lines", "Body text line spacing", "lines", ("body", "line spacing"), None, "line_spacing"),
    ("body after", "Space between paragraphs", "pt", ("body", "space between paragraphs"), None, "space_after_body"),
    ("table font", "Table text font", "font", ("table", "font"), ("body", "font"), None),
    ("table size", "Table text size", "pt", ("table", "size"), ("body", "size"), "table_size"),
    ("table lines", "Table line spacing", "lines", ("table", "line spacing"), ("body", "line spacing"), None),
    ("caption size", "Caption size", "pt", ("caption", "size"), ("body", "size"), "caption_size"),
    ("caption after", "Space around tables, figures and captions", "pt", None, None, "space_after_body"),
    ("heading before", "Space before headings", "pt", None, None, "heading_before"),
)
SIDES = ("top", "bottom", "left", "right")


def _g(v):
    return "" if v in (None, "") else v if isinstance(v, str) else f"{float(v):g}"


def _number(v):
    """A preset's value as a number: points, or lines for a named spacing. None for the customer's smallest."""
    if isinstance(v, str):
        if v in LINES:
            return LINES[v]
        m = re.fullmatch(r"\d+(?:\.\d+)?", v.strip())
        return float(v) if m else None
    return None if v is None else float(v)


def _wheres(rows):
    import formatreq as FR
    out = {}
    for r in rows or []:
        if r.get("kind") == "Format":
            out.setdefault(r.get("subject", ""), FR._where(r))
    return out


def fit_rows(config_dir, rows):
    import formatlines as FL
    import rulelimits as RL
    want, where, preset = FL.rules_of(rows), _wheres(rows), RL.preset(config_dir)
    typed = {r.get("subject"): str(r.get("value")) for r in rows or [] if r.get("kind") == "Format" and r.get("value")}
    out = []
    for item, label, unit, at, general, key in ITEMS:
        got = want.get(at) or (want.get(general) if general else None)
        least, says = got if got else ("", "")
        unread = not got and typed.get(SPACING_SUBJECT.get(item, ""))       # the customer has a rule, not a number: shown, never offered
        if unread:
            says = f"{SPACING_SUBJECT[item]}: {unread}"
        tight = _number(preset.get(key)) if key else None
        to = "" if unit == "font" or unread else max([x for x in (tight, least or None) if x is not None], default="")
        out.append({"item": item, "label": label, "unit": unit, "least": _g(least), "says": says,
                    "where": where.get(says.split(":", 1)[0], "") if says else "", "tight": _g(tight), "to": _g(to)})
    sides, says = want.get(("page", "margins"), ({}, ""))
    for side in SIDES:
        n = _g(sides.get(side))
        out.append({"item": "margin " + side, "label": f"{side.capitalize()} margin", "unit": "in", "least": n, "says": says if n else "",
                    "where": where.get("Margins", "") if n else "", "tight": "", "to": n})
    return out


def counts(subject, ticks, plans):
    """What Submission Check would leave out of this volume's count: its ticks, else the volume's sections and numbering."""
    import partplan as PP
    import subreq as SR
    out = {"leaves_out": "", "foldout": 1, "counted_from": ""}
    vol = next((k for k in plans or {} if k == subject or SR.match_volume(subject, k)), None)
    rules = None
    if vol is not None:
        class _R:
            data = {"part_plans": plans}
        rules = PP.final_check_rules(_R, vol)
    if rules:
        out.update(leaves_out=", ".join(rules["exclude"]), foldout=int(rules["foldout"]), counted_from="Sections and numbering")
    for path, kinds in (ticks or {}).items():
        stem = re.split(r"[\\/]", str(path))[-1].rsplit(".", 1)[0]
        if kinds and SR.match_volume(subject, stem):
            out.update(leaves_out=", ".join(kinds), counted_from="Submission Check")
            break
    return out


_KEPT = {}                                                 # the matrix file's stamp -> (its budgets, its sections): read again only when it changes


def budgets(ws):
    """[{"volume", "heading", "pages"}] the pages each section was given (Page budget), for the volume lead's list in Word."""
    return [dict(x) for x in _of_matrix(ws)[0]]


def sections(ws):
    """[{"id", "words", "number", "volume"}] our outline's headings, for Update Field Codes in Word (4.353.0, HT-4). What
    Stationkeeper builds (the contents, the lists, dividers) is not among them: Word's tools make those again."""
    return [dict(x) for x in _of_matrix(ws)[1]]


def _of_matrix(ws):
    path = (ws.get("compliance_path") if ws is not None else "") or ""
    try:
        st = os.stat(path)
    except OSError:
        return [], []
    key = (path, st.st_size, st.st_mtime_ns)
    if key in _KEPT:
        return _KEPT[key]
    out, heads = [], []
    try:
        import compliance as C
        import pagebudget as PB
        M = C.Matrix(path).load()
        for vol, labels in PB.volumes(M):
            for label in PB.parts(M, labels):
                n = PB.pages(M, label)
                if n:
                    out.append({"volume": vol, "heading": label, "pages": int(n) if n.is_integer() else n})
        import setupdoc as SD
        for vol, entries in SD.volume_groups(M):
            heads += [{"id": o["oid"], "words": " ".join((o.get("title") or "").split()), "number": o.get("num") or "", "volume": vol}
                      for o in entries if o.get("oid") and o.get("title") and o.get("kind") not in ("element", "divider")]
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return [], []
    _KEPT.clear()
    _KEPT[key] = (out, heads)
    return out, heads
