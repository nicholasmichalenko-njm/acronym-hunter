"""The Rules tab of the Global Standards workbook and of an effort's (RU1, 4.243.0; apart from ruleset for size in 4.367.0):
one row for each rule, written from the rules in force and read back as typed. Value, On and Slides are typed there, and on an
effort where the customer asks. Slides (4.367.0, LD-2) is Yes, No, or blank for a rule with no meaning on a slide.
Rules only; nothing leaves the PC."""
import slideset as SL
from rulemarks import SET_FOR_EFFORT

FIXED, CHOICE, SWITCH = "fixed", "choice", "switch"          # as ruleset names them
WRITING, YES, NO = "Writing", "Yes", "No"

COLS = ("ID", "Tab", "Group", "Rule", "Value", "Choices", "Kind", "On", SL.COLUMN, "Source", "Chicago", "Kept by", "Where it is kept")
EFFORT_COLS = COLS[:10] + (SET_FOR_EFFORT, "Customer asks (where)") + COLS[10:]   # RF1: Set for effort (read only)
EDITABLE = ("Value", "On", SL.COLUMN)
EFFORT_EDITABLE = EDITABLE + ("Customer asks (where)",)
SEEN = ("Value", "On", "Customer asks (where)", SL.COLUMN)     # what a row held when written, in this order (the last since 4.367.0)
READ_ONLY = tuple(c for c in COLS if c not in EDITABLE)


def sheet_rows(config_dir, ws=None):
    """The Rules tab's rows: one per rule. Value and On are typed in the workbook (a choice rule's value, a switch);
    a look rule's value is shown from where it is kept and is changed there (Settings or Styles), never here."""
    import ruleset as RS
    out = []
    for r in RS.rules(config_dir, ws):
        row = {"ID": r["id"], "Tab": RS.section(r), "Group": r["group"], "Rule": r["text"],
               "Value": RS._show(r["value"]) if r["kind"] == CHOICE else "",
               "Choices": "; ".join(RS._show(c) for c in r["choices"]), "Kind": RS.KIND_WORD[r["kind"]],
               "On": (YES if r["on"] else NO) if _has_on(r, ws) else "",
               SL.COLUMN: _slides_word(r.get("slides")), "Source": r.get("shown") or r["source"],
               "Chicago": ("CMOS " + r["chicago"]) if r["chicago"] else "", "Kept by": r["kept"], "Where it is kept": r["where"]}
        if ws is not None:
            row[SET_FOR_EFFORT] = YES if r.get("set") else ""
            row["Customer asks (where)"] = r.get("customer", "")
        out.append(row)
    if ws is not None:                                   # as written, so a value inherited then is not read as the effort's
        d = dict(ws.get(RS.EFFORT_KEY) or {})
        written = {row["ID"]: [row.get(c, "") for c in SEEN] for row in out}
        if d.get("written") != written:
            d["written"] = written
            ws.set(RS.EFFORT_KEY, d)
    return out


def _has_on(r, ws=None):
    """A switch, and (4.271.0) every writing rule but a fixed one on an effort (its customer exception instead)."""
    return r["kind"] == SWITCH or (r["tab"] == WRITING and not (ws is not None and r["kind"] == FIXED))


def _slides_word(v):
    return "" if v is None else YES if v else NO


def _yes(v):
    return str(v or "").strip().casefold() in ("yes", "y", "on", "true", "1", "x")


def _said(v):
    """Whether the cell says yes or no. Any other word changes nothing (4.368.0, D87): it was read as No."""
    return _yes(v) or ("" if v is None else str(v)).strip().casefold() in ("no", "n", "off", "false", "0")


def read_rows(config_dir, rows, ws=None):
    """A Rules tab, as typed, back into the values (for every effort with ws None, else this effort). Look values and
    the read-only columns are left alone. Returns the rule ids changed."""
    import ruleset as RS
    have = {r["id"]: r for r in RS.rules(config_dir, ws)}
    written = dict(((ws.get(RS.EFFORT_KEY) or {}).get("written") or {})) if ws is not None else {}
    changed = []
    for row in rows or []:
        rid = str(row.get("ID") or "").strip()
        r = have.get(rid)
        if r is None:
            continue
        was = written.get(rid)
        if was and all(str(row.get(c) if row.get(c) is not None else "").strip() == str(x or "").strip()
                       for c, x in zip(SEEN, was) if c != SL.COLUMN or c in row):
            continue                                     # untouched since written: the values in force stand
        if r["kind"] != SWITCH and _has_on(r, ws) and _said(row.get("On")) and _yes(row.get("On")) != r["on"]:
            if RS.set_on(config_dir, rid, _yes(row.get("On")), ws) is not None:     # 4.271.0: a writing rule typed on or off
                changed.append(rid)
        slides = str(row.get(SL.COLUMN) or "").strip()
        as_written = bool(was) and len(was) == len(SEEN) and slides == was[-1]          # another cell of the row was typed, not this one
        if _said(slides) and not as_written and r.get("slides") is not None and _yes(slides) != r["slides"]:
            SL.set_slides(config_dir, rid, _yes(slides), ws)
            changed.append(rid)
        if r.get("preset"):
            typed = str(row.get("Value") if row.get("Value") is not None else "").strip()
            if typed and RS._show(r["value"]) != typed and RS.set_preset(config_dir, r["preset"], typed) is not None:
                changed.append(rid)
        elif r["kind"] == CHOICE and rid in RS.VALUES:
            typed = str(row.get("Value") if row.get("Value") is not None else "").strip()
            if typed and str(RS._show(r["value"])) != typed and RS.set_value(config_dir, rid, typed, ws) is not None:
                changed.append(rid)
        elif r["kind"] == SWITCH and _said(row.get("On")):
            want = _yes(row.get("On"))
            if want != r["on"]:
                RS.set_on(config_dir, rid, want, ws)
                changed.append(rid)
        elif r["kind"] == FIXED and ws is not None and "Customer asks (where)" in row:
            where = " ".join(str(row.get("Customer asks (where)") or "").split())
            if where != (r.get("customer") or ""):
                RS.set_exception(ws, rid, where)
                changed.append(rid)
    return list(dict.fromkeys(changed))
