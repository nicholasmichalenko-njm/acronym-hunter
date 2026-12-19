"""One rule list (RU1 of claude/stationkeeper-rules-direction.md, his cards of 2026-12-18 20:30 to 20:32 MT): every rule
that shapes a document, writing (Chicago-based, Copy Review and the Technical Edit macros) and look (the production rules
R1 to R13 and the formatting values), in one shape:

    {"id", "tab" (Writing | Look), "group", "text" (one sentence), "kind" (fixed | choice | switch), "value", "choices",
     "on", "source" (where the value in force came from), "chicago" (the CMOS paragraph, or ""), "kept" (how it is
     kept), "where" (where the value is kept), "example"}

- fixed: tried and true; no switch for anyone (RQ2). An effort sets one aside only as a customer exception, naming
  where the customer asks; it then shows Customer as its source.
- choice: one value from the choices Chicago allows, or our own (long sentences, % or percent, Section L.4).
- switch: on or off, for every effort (Global Standards) or for this effort.

Sources in order (the direction's four sources): Chicago > our standards (Global Standards) > effort type and
page-limited presets > customer requires (a limit) > this effort. A look rule's value is never held twice: it is read
from the Settings or Styles value it points at (effortformat.FIELDS). A writing rule's value lives here: in rules.json
("values", beside the Global Standards; rulebook) and in the effort's workspace ("rules_effort").

Written to the Rules tab of the Global Standards workbook (listsbook) and the effort's workbook (teamlib), and to the
effort data the macros read (effortdata). Rules only; nothing leaves the PC."""
import diag

WRITING, LOOK = "Writing", "Look"
FIXED, CHOICE, SWITCH = "fixed", "choice", "switch"
KIND_WORD = {FIXED: "Fixed", CHOICE: "Our choice", SWITCH: "On or off"}
SOURCES = ("Chicago", "Global Standards", "Effort type", "Page-limited", "Customer", "This effort")
EFFORT_KEY = "rules_effort"
YES, NO = "Yes", "No"

# Writing rules beyond the starter rules' finds: (kind, Chicago paragraph, kept by). Starter rules not named are switches.
WRITING_META = {
    "doubled": (FIXED, "", "Copy Review fixes it; Word: Technical Edit"),
    "spaces": (FIXED, "6.11", "Copy Review fixes it; Word: Technical Edit"),
    "space_punct": (FIXED, "", "Copy Review fixes it; Word: Technical Edit"),
    "unmatched": (FIXED, "", "Copy Review checks it"),
    "range_dash": (FIXED, "6.83", "Copy Review fixes it; Word: Technical Edit"),
    "serial_comma": (FIXED, "6.19", "Copy Review checks it; Word: Technical Edit"),
    "unit_space": (FIXED, "", "Copy Review fixes it; Word: Keep Together"),
    "placeholders": (FIXED, "", "Copy Review and Submission Check"),
    "file_left": (FIXED, "", "Copy Review and Submission Check"),
    "numbers_small": (FIXED, "9.3", "Copy Review checks it; Word: Technical Edit"),
    "numbers_large": (FIXED, "9.3", "Copy Review checks it; Word: Technical Edit"),
    "percent": (CHOICE, "9.20", "Copy Review checks it; Word: Technical Edit"),
    "capitals": (SWITCH, "8.1", "Copy Review checks it; Word: Technical Edit capitals"),
    "keep_together": (SWITCH, "6.121", "Copy Review lists the places; Word: Keep Together joins them"),
    "long_sentence": (CHOICE, "", "Copy Review checks it"),
}
# A writing rule's value: (default, choices, what the sentence says with it)
VALUES = {
    "long_sentence": (30, (20, 25, 30, 35, 40), "Sentences are at most {v} words."),
    "percent": ("%", ("%", "percent"), "A number with a percentage is written with {w}, the same way through the draft."),
    "numbered_parts": ("Capitalized", ("Capitalized", "Lower case"),
                       "A numbered part is {w} with its number (Section L.4, Figure 3)."),
}
PCT_WORDS = {"%": "% (15%)", "percent": "percent spelled out (15 percent)"}
PART_WORDS = {"Capitalized": "capitalized", "Lower case": "lower case"}
# Rules of the writing tab that the starter rules do not hold (they are settings the checks and macros read)
EXTRA_WRITING = (("numbered_parts", "Chicago style", "Section L.4 and Figure 3 capitalized with their number", CHOICE, "8.180",
                  "Copy Review capitals check; Word: Technical Edit capitals", "section L.4 -> Section L.4"),)

# The rule each starter check keeps, as one sentence (the check says what it finds; the rule says what we write)
WRITING_TEXT = {
    "doubled": "No word is written twice in a row.", "spaces": "One space between words and after a sentence.",
    "space_punct": "No space before a comma, period, colon or semicolon.",
    "unmatched": "Every parenthesis and quotation mark is closed.", "range_dash": "A range of numbers or years takes an en dash.",
    "spelling": "Every word is in a word list or a team dictionary.", "blank_paras": "Spacing comes from the style, never blank paragraphs.",
    "variants": "One term is written one way through the draft.", "hyphen_forms": "A word is hyphenated, closed or open one way only.",
    "government": "Government is capitalized when the draft uses it for the customer.",
    "unit_space": "A number and its unit have a space between them (5 kg).",
    "numbers_small": "One to nine are spelled out in running text.", "numbers_large": "10 and up are numerals.",
    "serial_comma": "A list of three or more takes a comma before and or or.",
    "capitals": "Only proper nouns are capitalized in running text.",
    "keep_together": "Numbers and units, initials and numbered parts stay on one line.",
    "passive": "Active voice, unless who acted does not matter.", "wordy": "No wordy phrases (to, not in order to).",
    "nominal": "Verbs, not nouns made from verbs (decide, not make a decision).",
    "customer_terms": "The customer's own words for its things.", "shall": "shall is the customer's word; we write will.",
    "claims": "A claim carries a number in its sentence.", "captions": "A caption states a benefit.",
    "placeholders": "No placeholders or notes are left in.", "stale": "No other effort's name is left in from reused text.",
    "file_left": "No tracked changes, comments or hidden text are left in the file.",
    "acr_case": "An acronym is written as the acronym list writes it.", "acr_twice": "An acronym is spelled out once.",
    "banned": "No banned phrases; use what the team's list says instead.",
}

# Look values: one sentence per formatting value (effortformat.FIELDS), {v} the value in force
LOOK_TEXT = {
    "body_font": "Body text is set in {v}.", "body_size": "Body text is {v} pt.", "line_spacing": "Body text line spacing is {v}.",
    "space_after_body": "Body text has {v} pt after each paragraph.", "table_font": "Table text is set in {v}.",
    "table_size": "Table text is {v} pt.", "caption_font": "Captions are set in {v}.", "caption_size": "Captions are {v} pt.",
    "caption_table": "Table captions sit {v} the table.", "caption_figure": "Figure captions sit {v} the figure.",
    "heading_font": "Headings 1 to 3 are set in {v}.", "heading1_size": "Heading 1 is {v} pt.",
    "heading_numbers": "Headings are numbered: {v}.", "paper": "Paper is {v}.", "margin_top": "The top margin is {v} in.",
    "margin_bottom": "The bottom margin is {v} in.", "margin_left": "The left margin is {v} in.",
    "margin_right": "The right margin is {v} in.", "hf_left": "The header's left part holds {v}.",
    "hf_center": "The header's center part holds {v}.", "hf_right": "The header's right part holds {v}.",
    "team_line": "The footer's team line reads {v}.", "marking": "The restriction marking reads {v}.",
}
LOOK_REACH = "The styles that use it, the Quick Parts built on them, and the template"


def _where_of(path):
    if path[0] == "variables":
        return "Settings: " + path[1]
    if path[0] == "style_defs":
        return f"Styles: {path[1]}, {path[2]}"
    if path[0] == "captions":
        return "Captions: " + path[1]
    if path[0] == "heading_numbering":
        return "Settings: Heading numbering on"
    return "Formatting: Header and footer"


def _show(v):
    if v is True:
        return YES
    if v is False:
        return NO
    return "" if v is None else str(v)


# ------------------------------------------------------------------ the stored values
def global_values(config_dir):
    import rulebook as RB
    return dict(RB.load_extra(config_dir).get("values") or {})


def set_global_value(config_dir, rid, v):
    import rulebook as RB
    d = RB.load_extra(config_dir)
    vals = dict(d.get("values") or {})
    v = None if v in (None, "") else value_of(rid, {rid: v})
    if v is None or v == VALUES[rid][0]:
        vals.pop(rid, None)
    else:
        vals[rid] = v
    RB.save_extra(config_dir, values=vals)
    return value_of(rid, vals)


def effort(ws):
    """The effort's own rule settings: {"values": {id: v}, "on": [ids on here though off for every effort],
    "except": {id: where the customer asks}}."""
    d = (ws.get(EFFORT_KEY) if ws is not None else None) or {}
    return {"values": dict(d.get("values") or {}), "on": [str(x) for x in d.get("on") or []],
            "except": {str(k): str(v) for k, v in (d.get("except") or {}).items() if str(v).strip()}}


def save_effort(ws, e):
    if ws is None:
        return
    body = {k: v for k, v in (("values", e.get("values")), ("on", e.get("on")), ("except", e.get("except"))) if v}
    ws.set(EFFORT_KEY, body)
    try:
        __import__("teamlib").mark_effort_dirty(ws)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def value_of(rid, vals):
    default, choices, _t = VALUES[rid]
    v = vals.get(rid, default)
    if rid == "long_sentence":
        try:
            v = int(v)
        except (TypeError, ValueError):
            return default
        return v if 10 <= v <= 80 else default
    return v if v in choices else default


def _text(rid, v):
    t = VALUES[rid][2]
    return t.format(v=v, w=PCT_WORDS.get(v) or PART_WORDS.get(v) or v)


# ------------------------------------------------------------------ the list
def writing(config_dir, ws=None):
    import rulebook as RB
    import techedit as T
    import techsheet as TS
    gvals, goff = global_values(config_dir), set(RB.load(config_dir)["off"])
    e = effort(ws)
    soff = set(TS.sheet(ws)["off"]) if ws is not None else set()
    out = []
    starter = [(r["id"], r["group"], r["finds"], r["example"]) for r in T.rules()]
    rows = [(rid, g, f, WRITING_META.get(rid, (SWITCH, "", "Copy Review checks it"))[0],
             WRITING_META.get(rid, (SWITCH, "", ""))[1], WRITING_META.get(rid, (SWITCH, "", "Copy Review checks it"))[2], ex)
            for rid, g, f, ex in starter]
    rows += list(EXTRA_WRITING)
    for rid, group, finds, kind, cmos, kept, ex in rows:
        r = {"id": rid, "tab": WRITING, "group": group, "kind": kind, "chicago": cmos, "kept": kept, "example": ex,
             "where": "Rules", "choices": (), "value": None, "on": True, "customer": "",
             "source": "Chicago" if cmos else "Global Standards"}
        if kind == CHOICE:
            v = value_of(rid, gvals)
            r["choices"] = VALUES[rid][1]
            if rid in gvals:
                r["source"] = "Global Standards"
            if ws is not None and rid in e["values"]:
                v, r["source"] = value_of(rid, dict(gvals, **{rid: e["values"][rid]})), "This effort"
            r["value"], r["text"] = v, _text(rid, v)
        else:
            r["text"] = WRITING_TEXT.get(rid, finds)
        if kind == SWITCH:
            on = rid not in goff
            if ws is not None:
                if rid in soff:
                    on, r["source"] = False, "This effort"
                elif rid in e["on"] and not on:
                    on, r["source"] = True, "This effort"
            r["on"] = on
        if ws is not None and kind == FIXED and rid in e["except"]:
            r["on"], r["source"], r["customer"] = False, "Customer", e["except"][rid]
        out.append(r)
    return out


def look(config_dir, ws=None):
    import effortformat as EFM
    import rulebook as RB
    out = []
    off = set(RB.effort_off(ws))
    for r in RB.rules(config_dir):
        on = r["on"] and r["id"] not in off
        out.append({"id": "R" + r["id"], "tab": LOOK, "group": r["group"], "kind": SWITCH, "text": r["text"],
                    "value": None, "choices": (), "on": on, "chicago": "", "kept": RB.KEPT_NAME.get(r["kept"], r["kept"]),
                    "where": RB.WHERE_NAME.get(r["where"][0], "") if r["where"][0] else "", "example": "", "customer": "",
                    "source": "This effort" if (r["on"] and not on) else "Global Standards", "label": r["label"],
                    "own": r["own"]})
    for key, group, label, path, kind in EFM.FIELDS:
        try:
            if ws is not None:
                got = EFM.get(config_dir, ws, key)
                v, src = got["shown"], ("This effort" if got["effort"] is not None else "Global Standards")
            else:
                v, src = EFM.value(__import__("prodrules").load(config_dir)["company"], key), "Global Standards"
        except Exception:  # noqa: BLE001
            diag.swallowed()
            v, src = None, "Global Standards"
        out.append({"id": "L-" + key, "tab": LOOK, "group": group, "kind": CHOICE, "label": label,
                    "text": (LOOK_TEXT.get(key, label + ": {v}.").format(v=_show(v)) if _show(v) else f"{group}, {label}: not set."),
                    "value": v,
                    "choices": (), "on": True, "chicago": "", "kept": "Built into the styles and the template; Submission Check",
                    "where": _where_of(path), "example": "", "customer": "", "source": src, "field": key, "reach": LOOK_REACH})
    return out


def rules(config_dir, ws=None):
    """Every rule, Writing first, then Look, with what is in force for this effort (or the Global Standards)."""
    return writing(config_dir, ws) + look(config_dir, ws)


def get(config_dir, rid, ws=None):
    return next((r for r in rules(config_dir, ws) if r["id"] == rid), None)


def writing_off(config_dir, ws=None):
    """The writing rule ids not in force (Copy Review and the macros leave them out)."""
    return sorted(r["id"] for r in writing(config_dir, ws) if not r["on"])


def writing_values(config_dir, ws=None):
    """{id: value} for the writing rules with a value, as Copy Review and the macros read them."""
    return {r["id"]: r["value"] for r in writing(config_dir, ws) if r["kind"] == CHOICE and r["id"] in VALUES}


# ------------------------------------------------------------------ changes
def set_on(config_dir, rid, on, ws=None):
    """A switch on or off: for every effort (ws None) or for this effort. A fixed rule has no switch."""
    import rulebook as RB
    r = get(config_dir, rid, None)
    if r is None or r["kind"] != SWITCH:
        return None
    if r["tab"] == LOOK:
        if ws is None:
            return RB.set_on(config_dir, rid[1:], on)
        RB.set_effort_on(ws, rid[1:], on)
        save_effort(ws, effort(ws))                            # the effort's workbook follows
        return on
    if ws is None:
        d = RB.load(config_dir)
        off = [x for x in d["off"] if x != rid] + ([] if on else [rid])
        d["off"] = off
        RB.save(config_dir, d)
        return on
    import techsheet as TS
    s = TS.sheet(ws)
    s["off"] = [x for x in s["off"] if x != rid] + ([] if on else [rid])
    TS.save(ws, s)
    e = effort(ws)
    e["on"] = [x for x in e["on"] if x != rid] + ([rid] if on and rid in RB.load(config_dir)["off"] else [])
    save_effort(ws, e)
    return on


def set_value(config_dir, rid, v, ws=None):
    """A writing rule's value for every effort (ws None) or for this effort ('' or the inherited value takes it off)."""
    if rid not in VALUES:
        return None
    if ws is None:
        return set_global_value(config_dir, rid, v)
    e = effort(ws)
    inherited = value_of(rid, global_values(config_dir))
    if v in (None, "") or value_of(rid, {rid: v}) == inherited:
        e["values"].pop(rid, None)
    else:
        e["values"][rid] = value_of(rid, {rid: v})
    save_effort(ws, e)
    return value_of(rid, dict(global_values(config_dir), **e["values"]))


def set_exception(ws, rid, where):
    """A fixed rule set aside for this effort only because the customer asks (where: document, section, page).
    An empty where takes the exception off."""
    if rid not in WRITING_META or WRITING_META[rid][0] != FIXED:
        return False
    e = effort(ws)
    where = " ".join((where or "").split())
    if where:
        e["except"][rid] = where[:200]
    else:
        e["except"].pop(rid, None)
    save_effort(ws, e)
    return True


# ------------------------------------------------------------------ the Rules tab of the workbooks
COLS = ("ID", "Tab", "Group", "Rule", "Value", "Choices", "Kind", "On", "Source", "Chicago", "Kept by", "Where it is kept")
EFFORT_COLS = COLS[:9] + ("Customer asks (where)",) + COLS[9:]
EDITABLE = ("Value", "On")
EFFORT_EDITABLE = ("Value", "On", "Customer asks (where)")
READ_ONLY = tuple(c for c in COLS if c not in EDITABLE)


def sheet_rows(config_dir, ws=None):
    """The Rules tab's rows: one per rule. Value and On are typed in the workbook (a choice rule's value, a switch);
    a look rule's value is shown from where it is kept and is changed there (Settings or Styles), never here."""
    out = []
    for r in rules(config_dir, ws):
        row = {"ID": r["id"], "Tab": r["tab"], "Group": r["group"], "Rule": r["text"],
               "Value": _show(r["value"]) if r["kind"] == CHOICE else "",
               "Choices": "; ".join(_show(c) for c in r["choices"]), "Kind": KIND_WORD[r["kind"]],
               "On": "" if r["kind"] != SWITCH else (YES if r["on"] else NO), "Source": r["source"],
               "Chicago": ("CMOS " + r["chicago"]) if r["chicago"] else "", "Kept by": r["kept"], "Where it is kept": r["where"]}
        if ws is not None:
            row["Customer asks (where)"] = r.get("customer", "")
        out.append(row)
    return out


def _yes(v):
    return str(v or "").strip().casefold() in ("yes", "y", "on", "true", "1", "x")


def read_rows(config_dir, rows, ws=None):
    """A Rules tab, as typed, back into the values (for every effort with ws None, else this effort). Look values and
    the read-only columns are left alone. Returns the rule ids changed."""
    have = {r["id"]: r for r in rules(config_dir, ws)}
    changed = []
    for row in rows or []:
        rid = str(row.get("ID") or "").strip()
        r = have.get(rid)
        if r is None:
            continue
        if r["kind"] == CHOICE and rid in VALUES:
            typed = str(row.get("Value") if row.get("Value") is not None else "").strip()
            if typed and str(_show(r["value"])) != typed:
                set_value(config_dir, rid, typed, ws)
                changed.append(rid)
        elif r["kind"] == SWITCH and row.get("On") not in (None, ""):
            want = _yes(row.get("On"))
            if want != r["on"]:
                set_on(config_dir, rid, want, ws)
                changed.append(rid)
        elif r["kind"] == FIXED and ws is not None and "Customer asks (where)" in row:
            where = " ".join(str(row.get("Customer asks (where)") or "").split())
            if where != (r.get("customer") or ""):
                set_exception(ws, rid, where)
                changed.append(rid)
    return changed
