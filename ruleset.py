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
    "range_dash": (FIXED, "6.83", "Copy Review fixes it; Word: Fix Dashes and Numbers"),
    "serial_comma": (FIXED, "6.19", "Copy Review checks it; Word: Technical Edit"),
    "unit_space": (FIXED, "", "Copy Review fixes it; Word: Keep Together"),
    "placeholders": (FIXED, "", "Copy Review and Submission Check"),
    "file_left": (FIXED, "", "Copy Review and Submission Check"),
    "numbers_small": (FIXED, "9.3", "Copy Review checks it; Word: Technical Edit"),
    "numbers_large": (FIXED, "9.3", "Copy Review checks it; Word: Technical Edit"),
    "percent": (CHOICE, "9.20", "Copy Review checks it; Word: Fix Dashes and Numbers"),
    "capitals": (SWITCH, "8.1", "Copy Review checks it; Word: Technical Edit capitals"),
    "keep_together": (SWITCH, "6.121", "Copy Review lists the places; Word: Keep Together joins them"),
    "long_sentence": (CHOICE, "", "Copy Review checks it"),
    # 4.262.0 (TE5, his cards of 2026-12-20 14:50 to 15:02 MT): numbers and dashes (G4, G6)
    "num_start": (FIXED, "9.5", "Copy Review checks it"),
    "num_category": (FIXED, "9.7", "Copy Review checks it"),
    "range_from": (FIXED, "9.62", "Copy Review fixes it; Word: Fix Dashes and Numbers"),
    "dash_break": (CHOICE, "6.91", "Copy Review fixes it; Word: Fix Dashes and Numbers"),
    "colon_cap": (FIXED, "6.67", "Copy Review checks it"),
    "eg_comma": (FIXED, "6.51", "Copy Review fixes it; Word: Fix Dashes and Numbers"),
    "quote_punct": (FIXED, "6.9", "Copy Review fixes it; Word: Fix Dashes and Numbers"),
    "us_form": (CHOICE, "10.33", "Copy Review fixes it; Word: Fix Dashes and Numbers"),
    # 4.263.0 (TE6, his cards G7 14:58 and G8 15:00 MT): prefixes and compounds, vertical lists, units (G7 to G9)
    "prefix_closed": (CHOICE, "7.96", "Copy Review fixes it; Word: Fix Dashes and Numbers (Hyphens)"),
    "ly_hyphen": (FIXED, "7.93", "Copy Review fixes it; Word: Fix Dashes and Numbers (Hyphens)"),
    "compound_mod": (FIXED, "7.89", "Copy Review fixes it; Word: Fix Dashes and Numbers (Hyphens)"),
    "list_punct": (CHOICE, "6.142", "Copy Review fixes it; Word: Fix List Punctuation"),
    "list_caps": (FIXED, "6.142", "Copy Review fixes it; Word: Fix List Punctuation"),
    "list_lead": (FIXED, "6.140", "Copy Review checks it; Word: Fix List Punctuation"),
    "list_parallel": (FIXED, "6.140", "Copy Review checks it"),
    "unit_symbol": (FIXED, "10.49", "Copy Review fixes it; Word: Fix Dashes and Numbers (Units)"),
    "unit_numeral": (FIXED, "9.13", "Copy Review fixes it; Word: Fix Dashes and Numbers (Units)"),
    "unit_mixed": (FIXED, "10.49", "Copy Review checks it"),
    "data_rate": (CHOICE, "", "Copy Review fixes it; Word: Fix Dashes and Numbers (Units)"),
    # 4.264.0 (TE7, his card G2 15:02 MT "Title case 1-3, sentence below"): the check; each level's case is a value below
    "heading_case": (SWITCH, "2.65", "Copy Review fixes it; Word: Fix Heading Case (tracked, with a comment)"),
}
# A writing rule's value: (default, choices, what the sentence says with it)
VALUES = {
    "long_sentence": (30, (20, 25, 30, 35, 40), "Sentences are at most {v} words."),
    "percent": ("%", ("%", "percent", "%; percent"), "A number with a percentage is written with {w}, the same way through the draft."),
    "numbered_parts": ("Capitalized", ("Capitalized", "Lower case"),
                       "A numbered part is {w} with its number (Section L.4, Figure 3)."),
    "dash_break": ("Closed em dash", ("Closed em dash", "Spaced en dash"),
                   "A break in a sentence takes {w}."),
    "us_form": ("US", ("US", "U.S.", "US; U.S."), "The United States, as a modifier, is written {w}."),
    "prefix_closed": ("Closed", ("Closed", "Hyphenated"),
                      "Words with prefixes such as non, re, multi, pre and co are {w}."),
    "list_punct": ("Period only on sentences", ("Period only on sentences", "Period on every item", "No end marks"),
                   "Items in a vertical list start with a capital and end {w}."),
    "data_rate": ("Mbps", ("Mbps", "Mb/s", "Mbps; Mb/s"), "Data rates are written {w}."),
    "heading_case_1": ("Title case", ("Title case", "Sentence case"), "Heading 1 is in {w}."),
    "heading_case_2": ("Title case", ("Title case", "Sentence case"), "Heading 2 is in {w}."),
    "heading_case_3": ("Title case", ("Title case", "Sentence case"), "Heading 3 is in {w}."),
    "heading_case_4": ("Sentence case", ("Title case", "Sentence case"), "Heading 4 and lower are in {w}."),
}
# 4.262.0 (TE5, his words of 2026-12-20 14:55 MT): a choice rule may allow more than one form ("US; U.S."); either is
# fine, and a draft that mixes them is flagged (his card G6-2, "Both allowed, one per draft").
FORMS = ("percent", "us_form", "data_rate")
# What Chicago itself says for a choice rule: (Chicago's value, in words). A value in force that differs, or that allows
# more than one form, is ours and reads "Ours" (his words of 2026-12-20 16:25 MT: "Chicago Ones say Chicgo. Ours say Ours",
# no label that says a rule departs from Chicago).
CHICAGO_SAYS = {
    "percent": ("%", "% with numerals in scientific and technical copy (15%)"),
    "numbered_parts": ("Lower case", "lower case in running text (chapter 5, figure 2)"),
    "dash_break": ("Closed em dash", "an em dash, closed up (the bus\u2014not the car\u2014left)"),
    "us_form": ("US", "US, with no periods"),
    "prefix_closed": ("Closed", "prefixes closed up (noncompliant, reuse), with a hyphen before a capital or a numeral"),
    "list_punct": ("Period only on sentences", "a period only after items that are sentences; if any item is one, every item"),
}
OURS = "Ours"
PCT_WORDS = {"%": "% (15%)", "percent": "percent spelled out (15 percent)",
             "%; percent": "% or percent, one way through the draft"}
FORM_WORDS = {"Closed em dash": "an em dash, closed up (the bus\u2014not the car\u2014left)",
              "Spaced en dash": "an en dash with a space each side (the bus \u2013 not the car \u2013 left)",
              "US": "US", "U.S.": "U.S.", "US; U.S.": "US or U.S., one way through the draft",
              "Closed": "closed up, with a hyphen before a capital or a numeral (noncompliant, non-US)",
              "Hyphenated": "hyphenated (non-compliant)",
              "Period only on sentences": "with a period only when they are sentences (if one is, every item takes one)",
              "Period on every item": "with a period on every item", "No end marks": "with no end mark",
              "Title case": "title case (Chicago 8.159: Plan for the Ground Segment)",
              "Sentence case": "sentence case (Plan for the ground segment)",
              "Mbps": "Mbps and Gbps", "Mb/s": "Mb/s and Gb/s", "Mbps; Mb/s": "Mbps or Mb/s, one way through the draft"}
PART_WORDS = {"Capitalized": "capitalized", "Lower case": "lower case"}
# Rules of the writing tab that the starter rules do not hold (they are settings the checks and macros read)
EXTRA_WRITING = (("numbered_parts", "Chicago style", "Section L.4 and Figure 3 capitalized with their number", CHOICE, "8.180",
                  "Copy Review capitals check; Word: Technical Edit capitals", "section L.4 -> Section L.4"),) + tuple(
    (f"heading_case_{n}", "Headings", f"The case of Heading {n}" + (" and lower" if n == 4 else ""), CHOICE, "2.65",
     "Copy Review headings check; Word: Fix Heading Case", "System Overview / System overview") for n in (1, 2, 3, 4))

# The rule each starter check keeps, as one sentence (the check says what it finds; the rule says what we write)
WRITING_TEXT = {
    "doubled": "No word is written twice in a row.", "spaces": "One space between words, and one after a period.",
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
    "claims": "A claim carries a number beside it.", "captions": "A caption states a benefit.",
    "placeholders": "No placeholders or notes are left in.", "stale": "No other effort's name is left in from reused text.",
    "file_left": "No tracked changes, comments or hidden text are left in the file.",
    "acr_case": "An acronym is written as the acronym list writes it.", "acr_twice": "An acronym is spelled out once.",
    "banned": "No banned phrases; use what the team's list says instead.",
    # 4.262.0 (TE5): numbers and dashes
    "num_start": "A numeral never starts a sentence (a year may).",
    "num_category": "Numbers of one kind in a sentence are all numerals when one is 10 or more (8 to 12 sensors).",
    "range_from": "from and between take words, not a dash (from 10 to 20, between 10 and 20).",
    "colon_cap": "A full sentence after a colon starts with a capital.",
    "eg_comma": "e.g. and i.e. are followed by a comma.",
    "quote_punct": "Periods and commas go inside the closing quotation mark.",
    # 4.263.0 (TE6): hyphens, lists and units
    "ly_hyphen": "An adverb ending in -ly is never hyphenated (highly reliable).",
    "compound_mod": "A compound is hyphenated before its noun and open after it (real-time data; data in real time).",
    "list_caps": "Each item in a vertical list starts with a capital.",
    "list_lead": "A full-sentence lead-in to a vertical list ends with a colon.",
    "list_parallel": "Items in a vertical list start the same way.",
    "unit_symbol": "A unit symbol keeps its case, is never plural and takes no period (kHz, kg).",
    "unit_numeral": "A number with a unit symbol is a numeral (5 kg).",
    "unit_mixed": "One unit is written one way through the draft (km or kilometers).",
    "heading_case": "Each heading level keeps one case, as Rules sets it for the level.",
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
    if v not in (None, ""):
        v = readable(rid, v)
        if v is None:
            return None                                  # cannot be read: nothing changes
    if v in (None, "") or v == VALUES[rid][0]:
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
    body = {k: v for k, v in dict(ws.get(EFFORT_KEY) or {}).items() if k not in ("values", "on", "except")}   # limits, page-limited
    body.update({k: v for k, v in (("values", e.get("values")), ("on", e.get("on")), ("except", e.get("except"))) if v})
    ws.set(EFFORT_KEY, body)
    try:
        __import__("teamlib").mark_effort_dirty(ws)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def readable(rid, v):
    """A writing rule's value as typed, in the form kept; None when it cannot be read (it is refused, never defaulted)."""
    if rid not in VALUES or v in (None, ""):
        return None
    _d, choices, _t = VALUES[rid]
    if rid == "long_sentence":
        try:
            n = int(str(v).strip())
        except (TypeError, ValueError):
            return None
        return n if 10 <= n <= 80 else None
    t = str(v).strip()
    if rid in FORMS and ";" in t:                        # more than one allowed form, typed in any order
        got = [readable(rid, x) for x in t.split(";") if x.strip()]
        if None in got or not got:
            return None
        t = "; ".join(c for c in choices if c in got and ";" not in str(c))
    for c in choices:
        if str(c).casefold() == t.casefold() or str(_show(c)).casefold() == t.casefold():
            return c
    return None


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
    return t.format(v=v, w=PCT_WORDS.get(v) or PART_WORDS.get(v) or FORM_WORDS.get(v) or v)


def forms(v):
    """The allowed forms of a choice rule's value ("US; U.S." -> ["US", "U.S."])."""
    return [x.strip() for x in str(v if v is not None else "").split(";") if x.strip()]


def shown_source(r):
    """What the From column says: what the rule belongs to (his words of 2026-12-20 14:55 and 16:25 MT, "Chicago Ones
    say Chicgo. Ours say Ours"; 16:34 MT, "all the rules set as ours and chicago are the efforts rules"). "Chicago 9.20"
    for a rule from Chicago with Chicago's value; "Ours" for our own rules (writing and look) and for a choice whose
    standard value we chose (another value, or more than one form). Read from the standard value, so a value set for
    one effort never changes what a rule belongs to: that is the Set for effort mark (RF1, open item 213)."""
    if r.get("tab") != WRITING:
        return OURS
    says = CHICAGO_SAYS.get(r["id"])
    std = r.get("std_value", r.get("value"))
    if not r.get("chicago") or (r["kind"] == CHOICE and says and std != says[0]):
        return OURS
    return "Chicago " + r["chicago"]


# RF1 (open item 213, his card of 2026-12-20 16:35 MT): what a rule affects, from how it is kept; a Show menu on Rules
COPY_REVIEW, WORD_MACROS, TEMPLATE, SUBMISSION, PEOPLE = ("Copy Review", "Word macros", "Styles and template",
                                                          "Submission Check", "Checklist for people")
AFFECTS = (COPY_REVIEW, WORD_MACROS, TEMPLATE, SUBMISSION, PEOPLE)
# Where a value set for one effort came from (a confirmed change, a customer exception): the Set for effort mark.
# Presets that follow from the effort (its type, page-limited) are the standards' own and carry no mark.
SET_SOURCES = ("This effort", "Customer")
SET_FOR_EFFORT = "Set for effort"


def affects(r):
    """The tools and outputs a rule reaches, in AFFECTS order: from its "kept" words (writing), and for the look rules
    from rulebook's kept (checked by the app or with Word: Submission Check; a checklist item: people) or, for a
    formatting value, the styles and template it is built into."""
    k = r.get("kept") or ""
    got = set()
    if "Copy Review" in k:
        got.add(COPY_REVIEW)
    if "Word:" in k:
        got.add(WORD_MACROS)
    if "Submission Check" in k or "Checked by the app" in k or "Checked with Word" in k:
        got.add(SUBMISSION)
    if "Checklist for people" in k:
        got.add(PEOPLE)
    if "template" in k.lower() or "styles" in k.lower() or r.get("preset"):     # a preset sets look values
        got.add(TEMPLATE)
    return [a for a in AFFECTS if a in got]


def is_set(r):
    """True when the effort's value departs from the standard rule (a confirmed change on Rules, Fit to, a switch for
    this effort, a fixed rule set aside as the customer asks)."""
    return r.get("source") in SET_SOURCES


def standard_text(r):
    """The standard value in words, as the confirm, the panel and the macros say it."""
    if r["kind"] == SWITCH:
        return "On" if r.get("std_on", r["on"]) else "Off"
    if r["kind"] == FIXED:
        return "Followed"
    return _show(r.get("std_value", r.get("value"))) or "not set"


def effort_text(r):
    """The value in force for the effort, in words."""
    if r["kind"] == SWITCH:
        return "On" if r["on"] else "Off"
    if r["kind"] == FIXED:
        return ("Set aside as the customer asks" + (f" ({r['customer']})" if r.get("customer") else "")) if not r["on"] else "Followed"
    return _show(r.get("value")) or "not set"


def set_for_effort(config_dir, ws):
    """The rules whose value is set for this effort (none without an effort): the Set for effort filter shows only
    while this is not empty."""
    if ws is None:
        return []
    return [r for r in rules(config_dir, ws) if r.get("set")]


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
    order = {}
    for x in rows:
        order.setdefault(x[1], len(order))
    rows.sort(key=lambda x: order[x[1]])                     # 4.264.0: one group's rules together (a value row beside its check)
    for rid, group, finds, kind, cmos, kept, ex in rows:
        r = {"id": rid, "tab": WRITING, "group": group, "kind": kind, "chicago": cmos, "kept": kept, "example": ex,
             "where": "Rules", "choices": (), "value": None, "on": True, "customer": "",
             "source": "Chicago" if cmos else "Global Standards"}
        if kind == CHOICE:
            v = value_of(rid, gvals)
            r["std_value"] = v                            # RF1: the standard value, before the effort's own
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
            r["std_on"] = on
            if ws is not None:
                if rid in soff:
                    on, r["source"] = False, "This effort"
                elif rid in e["on"] and not on:
                    on, r["source"] = True, "This effort"
            r["on"] = on
        if ws is not None and kind == FIXED and rid in e["except"]:
            r["on"], r["source"], r["customer"] = False, "Customer", e["except"][rid]
        r["shown"] = shown_source(r)
        r["affects"], r["set"] = affects(r), ws is not None and is_set(r)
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
                    "own": r["own"], "where_key": tuple(r["where"]), "std_on": r["on"]})
    import prodrules as PRL
    data = PRL.load(config_dir)
    pre = (preset_layer(config_dir, ws).get("variables") or {}) if ws is not None else {}
    plain = None
    if ws is not None:                                        # the Global Standards for this volume, without the effort type
        _d, _eid, default, _v = EFM.ids(config_dir, ws, data)
        plain = PRL.resolved_type(data, default, None)
    for key, group, label, path, kind in EFM.FIELDS:
        extra = {}
        try:
            if ws is not None:
                got = EFM.get(config_dir, ws, key)
                v = got["shown"]
                extra["std_value"] = got["team"]                # RF1: the standard value, before the effort's own
                if got["effort"] is not None:
                    src = "This effort"
                elif key in pre:
                    src = "Page-limited"
                elif EFM.value(plain, key) != got["team"]:
                    src = "Effort type"
                else:
                    src = "Global Standards"
                lim = limit_of(ws, key)
                if lim:
                    extra = {"std_value": got["team"], "limit": lim[0], "limit_said": lim[1], "limit_where": lim[2] if len(lim) > 2 else "",
                             "breaks": EFM.breaks(v, key, {key: (lim[0], lim[1])}), "fit": lim[0]}
            else:
                v, src = EFM.value(data["company"], key), "Global Standards"
        except Exception:  # noqa: BLE001
            diag.swallowed()
            v, src = None, "Global Standards"
        out.append({"id": "L-" + key, "tab": LOOK, "group": group, "kind": CHOICE, "label": label,
                    "text": (LOOK_TEXT.get(key, label + ": {v}.").format(v=_show(v)) if _show(v) else f"{group}, {label}: not set."),
                    "value": v,
                    "choices": (), "on": True, "chicago": "", "kept": "Built into the styles and the template; Submission Check",
                    "where": _where_of(path), "example": "", "customer": "", "source": src, "field": key, "reach": LOOK_REACH,
                    "options": LOOK_CHOICES.get(kind, ()), **extra})
    if ws is None:                                            # RU3: the page-limited preset, edited for every effort
        for key, v in preset(config_dir).items():
            out.append({"id": "P-" + key, "tab": LOOK, "group": "When an effort is page-limited", "kind": CHOICE,
                        "text": PRESET_TEXT[key].format(v=_show(v)).replace(" pt pt", " pt").replace(f"{CUSTOMER_MIN} pt", CUSTOMER_MIN),
                        "value": v, "choices": (), "on": True, "chicago": "", "where": "Rules (the page-limited preset)",
                        "kept": "Applied to every effort marked page-limited (Shred or Effort Home); the effort's own values win",
                        "example": "", "customer": "", "source": "Global Standards", "preset": key, "reach": LOOK_REACH,
                        "options": (LOOK_CHOICES["spacing"] if key == "line_spacing" else
                                    (CUSTOMER_MIN, 8, 9, 10) if key == "table_size" else (0, 3, 6))})
    for r in out:
        r["shown"] = shown_source(r)                          # a look rule of ours reads Ours (his words 2026-12-20 16:25 MT)
        r["affects"], r["set"] = affects(r), ws is not None and is_set(r)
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
    if v not in (None, ""):
        v = readable(rid, v)
        if v is None:
            return None                                  # cannot be read: nothing changes
    if v in (None, "") or v == inherited:
        e["values"].pop(rid, None)
    else:
        e["values"][rid] = v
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
EFFORT_COLS = COLS[:9] + (SET_FOR_EFFORT, "Customer asks (where)") + COLS[9:]   # RF1: Set for effort (read only)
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
               "On": "" if r["kind"] != SWITCH else (YES if r["on"] else NO), "Source": r.get("shown") or r["source"],
               "Chicago": ("CMOS " + r["chicago"]) if r["chicago"] else "", "Kept by": r["kept"], "Where it is kept": r["where"]}
        if ws is not None:
            row[SET_FOR_EFFORT] = YES if r.get("set") else ""
            row["Customer asks (where)"] = r.get("customer", "")
        out.append(row)
    if ws is not None:                                   # as written, so a value inherited then is not read as the effort's
        d = dict(ws.get(EFFORT_KEY) or {})
        written = {row["ID"]: [row["Value"], row["On"], row.get("Customer asks (where)", "")] for row in out}
        if d.get("written") != written:
            d["written"] = written
            ws.set(EFFORT_KEY, d)
    return out


def _yes(v):
    return str(v or "").strip().casefold() in ("yes", "y", "on", "true", "1", "x")


def read_rows(config_dir, rows, ws=None):
    """A Rules tab, as typed, back into the values (for every effort with ws None, else this effort). Look values and
    the read-only columns are left alone. Returns the rule ids changed."""
    have = {r["id"]: r for r in rules(config_dir, ws)}
    written = dict(((ws.get(EFFORT_KEY) or {}).get("written") or {})) if ws is not None else {}
    changed = []
    for row in rows or []:
        rid = str(row.get("ID") or "").strip()
        r = have.get(rid)
        if r is None:
            continue
        was = written.get(rid)
        if was and [str(row.get(c) if row.get(c) is not None else "").strip() for c in ("Value", "On", "Customer asks (where)")] \
                == [str(x or "").strip() for x in was]:
            continue                                     # untouched since written: the values in force stand
        if r.get("preset"):
            typed = str(row.get("Value") if row.get("Value") is not None else "").strip()
            if typed and _show(r["value"]) != typed and set_preset(config_dir, r["preset"], typed) is not None:
                changed.append(rid)
        elif r["kind"] == CHOICE and rid in VALUES:
            typed = str(row.get("Value") if row.get("Value") is not None else "").strip()
            if typed and str(_show(r["value"])) != typed and set_value(config_dir, rid, typed, ws) is not None:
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


# ------------------------------------------------------------------ look values (RU2): changed where they are kept
LOOK_CHOICES = {"spacing": ("single", "1.15", "1.5", "double"), "position": ("above", "below"), "onoff": (YES, NO),
                "paper": ("Letter", "A4", "Legal", "Tabloid"),
                "font": ("Arial", "Calibri", "Cambria", "Garamond", "Georgia", "Times New Roman", "Verdana")}


def look_choices(key):
    import effortformat as EFM
    return LOOK_CHOICES.get(EFM.FIELD[key][4], ())


def typed_look(key, v):
    """A look value as typed (a size, inches, On or Off) in the form the standard keeps; None when it cannot be read."""
    import effortformat as EFM
    kind = EFM.FIELD[key][4]
    s = " ".join(str(v if v is not None else "").split())
    if not s:
        return None
    if kind in ("size", "inches"):
        try:
            x = float(s.replace("pt", "").replace("in", "").strip())
        except ValueError:
            return None
        return int(x) if x == int(x) and kind == "size" else x
    if kind == "onoff":
        return _yes(s)
    if kind in ("spacing", "position"):
        return s.lower() if s.lower() in LOOK_CHOICES[kind] else None
    return s


def set_look(config_dir, key, v, ws=None):
    """A look value for every effort (ws None: the Global Standards, where Formatting keeps it) or for this effort (its
    layer, as Effort Formatting keeps it). '' or None takes this effort's value off. Returns the value now in force."""
    import effortformat as EFM
    import prodrules as PRL
    v = typed_look(key, v) if v not in (None, "") else None
    if ws is not None:
        EFM.set_value(config_dir, ws, key, v)
        save_effort(ws, effort(ws))
        return EFM.get(config_dir, ws, key)["shown"]
    if v is None:
        return None
    f = EFM.FIELD[key]
    data = PRL.load(config_dir)
    c = data["company"]
    if f[4] == "position":
        for cap in c.get("captions") or []:
            if cap.get("label") == f[3][1] and cap.get("part", "body") == "body":
                cap["position"] = v
    elif key == "heading_font":
        for h in EFM.HEADINGS:
            EFM._put(c, ("style_defs", h, "font"), v)
    else:
        EFM._put(c, f[3], v)
    PRL.save(config_dir, data)
    return EFM.value(PRL.load(config_dir)["company"], key)


# ------------------------------------------------------------------ RU3: customer limits and presets
# his card RQ4 (2026-12-18 20:32 MT, "A few tight values, editable"): marking an effort page-limited applies these
CUSTOMER_MIN = "the customer's smallest"
PAGE_LIMITED = {"line_spacing": "single", "space_after_body": 6, "table_size": CUSTOMER_MIN}
PRESET_TEXT = {"line_spacing": "When page-limited, body text line spacing is {v}.",
               "space_after_body": "When page-limited, body text has {v} pt after each paragraph.",
               "table_size": "When page-limited, table text is {v} pt."}


def preset(config_dir):
    """The page-limited preset as the Global Standards keep it (his values unless changed on Rules)."""
    import rulebook as RB
    got = dict(PAGE_LIMITED)
    got.update({k: v for k, v in ((RB.load_extra(config_dir).get("presets") or {}).get("page_limited") or {}).items() if k in got})
    return got


def set_preset(config_dir, key, v):
    import rulebook as RB
    if key not in PAGE_LIMITED:
        return None
    pr = dict(RB.load_extra(config_dir).get("presets") or {})
    pl = dict(pr.get("page_limited") or {})
    s = " ".join(str(v if v is not None else "").split())
    if s.casefold() in ("", CUSTOMER_MIN.casefold()) and key == "table_size":
        val = CUSTOMER_MIN
    else:
        val = typed_look(key, s)
        if val is None:
            return None
    if val == PAGE_LIMITED[key]:
        pl.pop(key, None)
    else:
        pl[key] = val
    pr["page_limited"] = pl
    RB.save_extra(config_dir, presets={k: x for k, x in pr.items() if x})
    return preset(config_dir)[key]


def preset_layer(config_dir, ws):
    """The layer the page-limited preset adds for an effort marked page-limited (kept by sync_effort): the effort's own
    values still win over it. Empty for any other effort."""
    d = (ws.get(EFFORT_KEY) if ws is not None else None) or {}
    if not d.get("page_limited"):
        return {}
    v = {}
    for key, val in preset(config_dir).items():
        if val == CUSTOMER_MIN:
            lim = (d.get("limits") or {}).get(key)
            if not lim:
                continue
            val = lim[0]
        v[key] = val
    return {"variables": v} if v else {}


def customer_limits(rows):
    """{look key: (value, what the customer says, where)} from Shred's submission requirements (Format rows)."""
    import effortformat as EFM
    import formatreq as FR
    out = {}
    where = {}
    for r in rows or []:
        if r.get("kind") == "Format":
            where.setdefault(r.get("subject", ""), FR._where(r))
    for key, (val, said) in EFM.rfp(rows or []).items():
        out[key] = (val, said, where.get(said.split(":", 1)[0], ""))
    return out


def sync_effort(ws, rows, page_limited):
    """What the customer requires and whether the effort is page-limited, kept on the effort so every reader (the
    standard in force, the template, the macros) sees the same. Returns True when it changed."""
    if ws is None:
        return False
    d = dict(ws.get(EFFORT_KEY) or {})
    lim = {k: list(v) for k, v in customer_limits(rows).items()}
    pl = page_limited is True
    if (d.get("limits") or {}) == lim and bool(d.get("page_limited")) == pl:
        return False
    d["limits"] = lim
    if pl:
        d["page_limited"] = True
    else:
        d.pop("page_limited", None)
    ws.set(EFFORT_KEY, {k: v for k, v in d.items() if v})
    try:
        __import__("teamlib").mark_effort_dirty(ws)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return True


def refresh_effort(ws):
    """sync_effort from the effort's own files (Shred's submission requirements and the page-limited mark), for the
    places that change them or read them: opening the effort, Effort Home's save, Rules, Make template, the macros."""
    if ws is None:
        return False
    try:
        import docversions as DV
        import effortrec as R
        import formatreq as FR
        import subreq as SR
        lib = DV.Library(ws.p("documents")).load()
        rows = SR.Register(lib).rows()
        return sync_effort(ws, rows, FR.for_effort(lib, R.Record(ws.root))["page_limited"])
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return False


def limit_of(ws, key):
    d = (ws.get(EFFORT_KEY) if ws is not None else None) or {}
    lim = (d.get("limits") or {}).get(key)
    return tuple(lim) if lim else None


def fit_to(r):
    """The nearest value that meets the customer's limit (his card RQ3: red, one click to fit), or None."""
    return r.get("fit")


def fit(config_dir, rid, ws):
    """Fit to: this effort's value set to the nearest that meets the limit; nothing else changes."""
    r = get(config_dir, rid, ws)
    if r is None or not r.get("breaks") or r.get("fit") is None:
        return None
    return set_look(config_dir, r["field"], r["fit"], ws)


# ------------------------------------------------------------------ RU4: the macros' copy, and Make template
def for_macros(config_dir, ws=None):
    """The rules in use as rules.json's "rules" collection (the Rules tab's rows, keyed as the macros read a sheet: lower
    case headers). "on" is Yes or No for every rule (a fixed rule set aside as the customer asks is No)."""
    out = []
    for row, r in zip(sheet_rows(config_dir, ws), rules(config_dir, ws)):
        out.append({"id": row["ID"], "tab": row["Tab"], "group": row["Group"], "rule": row["Rule"], "value": row["Value"],
                    "kind": row["Kind"], "on": YES if r["on"] else NO, "source": row["Source"], "chicago": row["Chicago"],
                    "kept by": row["Kept by"],
                    # RF1 (his card 2026-12-20 16:35 MT, "Yes, macros flag on every run"): every macro run names these
                    "set for effort": YES if r.get("set") else "", "standard": standard_text(r) if r.get("set") else "",
                    "effort value": effort_text(r) if r.get("set") else ""})
    return out


def make_template(config_dir, ws, folder, name, word=None):
    """Make template (call e of the direction, Rules' main button): a .dotx built from the rules in use (the Global
    Standards, the presets and, for an effort, its own values), named and versioned in the template list. Returns the job."""
    import prodrules as PRL
    import prodtemplate as PT
    import templatereg as TR
    refresh_effort(ws)
    std = PRL.for_effort(config_dir, ws)
    name = TR.clean_name(name or std.get("name") or "Template") or "Template"
    ver = TR.next_version(config_dir, name)
    std["_template_name"], std["_template_version"], std["_standard"] = name, ver, std.get("name", "")
    std["name"] = f"{name} v{ver}"
    job = PT.make(std, folder, "", word=word, parts_dir=std.get("_parts_dir"))
    try:
        TR.record(config_dir, name, ver, job.copy, std["_standard"], getattr(job, "validation", None),
                  (ws.name if ws is not None and hasattr(ws, "name") else ""))
    except Exception:  # noqa: BLE001
        diag.swallowed()
    job.template_name, job.template_version = name, ver
    return job
