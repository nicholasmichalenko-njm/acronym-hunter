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
import re

import diag
import fieldcheck as FC

WRITING, LOOK = "Writing", "Look"
# 4.270.0 (his card 2026-12-20 20:35 MT, "Split Writing in two"): the sections Rules shows. A rule keeps its tab (Writing
# or Look, as stored); its section is read from its tab and group. Claude's calls on which group goes where are listed on
# claude/stationkeeper-rules-direction.md.
TECH, STYLE, FORMATTING = "Technical Editing", "Style and Voice", "Formatting"
STYLE_GROUPS = {"Plain language", "Voice", "Customer language", "Persuasion", "Banned phrases"}


def section(r):
    """The Rules section a rule shows in: Technical Editing, Style and Voice, Formatting, or its own (Graphics, Submission)."""
    tab = r.get("tab")
    if tab == LOOK:
        return FORMATTING
    if tab == WRITING:
        return STYLE if r.get("group") in STYLE_GROUPS else TECH
    return tab or TECH
FIXED, CHOICE, SWITCH = "fixed", "choice", "switch"
KIND_WORD = {FIXED: "Fixed", CHOICE: "Our choice", SWITCH: "On or off"}
SOURCES = ("Chicago", "Global Standards", "Effort type", "Page-limited", "Customer", "This effort")
EFFORT_KEY = "rules_effort"
YES, NO = "Yes", "No"

# Writing rules beyond the starter rules' finds: (kind, Chicago paragraph, kept by). Starter rules not named are switches.
WRITING_META = {
    "doubled": (FIXED, "", "Copy Review fixes it; Word: Technical Edit window"),
    "spaces": (FIXED, "6.11", "Copy Review fixes it; Word: Technical Edit window"),
    "space_punct": (FIXED, "", "Copy Review fixes it; Word: Technical Edit window"),
    "unmatched": (FIXED, "", "Copy Review checks it"),
    "range_dash": (FIXED, "6.83", "Copy Review fixes it; Word: Fix Dashes and Numbers"),
    "serial_comma": (FIXED, "6.19", "Copy Review checks it; Word: Technical Edit window"),
    "unit_space": (FIXED, "", "Copy Review fixes it; Word: Technical Edit window"),
    "placeholders": (FIXED, "", "Copy Review and Submission Check"),
    "file_left": (FIXED, "", "Copy Review and Submission Check"),
    "numbers_small": (FIXED, "9.3", "Copy Review checks it; Word: Technical Edit window"),
    "numbers_large": (FIXED, "9.3", "Copy Review checks it; Word: Technical Edit window"),
    "percent": (CHOICE, "9.20", "Copy Review checks it"),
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
    "quotes": (CHOICE, "6.117", "Copy Review fixes it; Word: Technical Edit window"),   # TW-1 (4.339.0)
    "feet_inches": (CHOICE, "", "Copy Review fixes it; Word: Technical Edit window"),   # his pick 2026-12-23 21:19 MT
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
    # UP-A (his cards 2026-12-21 16:42 and 16:43 MT): a unit's power written with ^; Word sets it superscript
    "unit_power": (FIXED, "", "Copy Review fixes it; Word: Fix Dashes and Numbers (Unit powers)"),
    # 4.264.0 (TE7, his card G2 15:02 MT "Title case 1-3, sentence below"): the check; each level's case is a value below
    "heading_case": (SWITCH, "2.65", "Copy Review fixes it; Word: Fix Heading Case (tracked, with a comment)"),
    # 4.267.0 (V1, his cards of 2026-12-20 16:15 to 16:20 MT): voice, flag only; Chicago sets none of these
    "voice_person": (CHOICE, "", "Copy Review checks it; the author rewrites"),
    "xref_range_word": (CHOICE, "", "Copy Review checks it"),      # 4.345.0 (RF-1): his pick 2026-12-23 22:38 MT, "Through"
    "voice_tense": (SWITCH, "", "Copy Review checks it; the author rewrites"),
    "voice_weak": (SWITCH, "", "Copy Review checks it against the Style Sheet's weak words; the author rewrites"),
}
# What a rule belongs to when Chicago does not set it (his words 2026-12-20 16:25 MT: "Chicago Ones say Chicgo. Ours say
# Ours."): the Source column says Ours; the side panel says what it rests on.
OURS = "Ours"
BASIS = {
    "voice_person": "Ours. Chicago sets no rule for how a proposal names its writer.",
    "voice_tense": "Ours, resting on plain language: the Federal Plain Language Guidelines ask for the simplest verb form. "
                   "One tense per section is ours.",
    "voice_weak": "Ours. Chicago sets no rule for promises.",
    "xref_range_word": "Ours. Chicago takes a word, not a dash, after from or between. A word keeps 2-1 and 2-6 apart.",
}
# A writing rule's value: (default, choices, what the sentence says with it)
VALUES = {
    "long_sentence": (25, (20, 25, 30, 35, 40), "Sentences are at most {v} words."),   # 4.271.0: STE 6.3, 25 words
    "percent": ("%", ("%", "percent", "%; percent"), "A number with a percentage is written with {w}, the same way through the draft."),
    "numbered_parts": ("Capitalized", ("Capitalized", "Lower case"),
                       "A numbered part is {w} with its number (Section L.4, Figure 3)."),
    "dash_break": ("Closed em dash", ("Closed em dash", "Spaced en dash"),
                   "A break in a sentence takes {w}."),
    "quotes": ("Smart", ("Smart", "Straight"), "Quotation marks and apostrophes are {w}."),
    "feet_inches": ("Straight marks", ("Straight marks", "Words"), "Feet and inches after a numeral are written with {w}."),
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
    "fig_sure": ("80%", ("60%", "70%", "80%", "90%"),          # GS1 (4.265.0): the graphics spelling check's sure level
                 "A word read from a picture is a finding when the reader is at least {v} sure of it; below that it is "
                 "Check by eye."),
    "xref_range_word": ("through", ("through", "to", "En dash"),
                        "A range of tables, figures, exhibits or sections is written {w}."),
    "voice_person": ("Not set", ("Not set", "We", "The company name"), "We write of ourselves {w}, one way through the draft."),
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
    "quotes": ("Smart", "smart (curly) marks, an apostrophe that starts a word included (the \u201990s)"),
    "us_form": ("US", "US, with no periods"),
    "prefix_closed": ("Closed", "prefixes closed up (noncompliant, reuse), with a hyphen before a capital or a numeral"),
    "list_punct": ("Period only on sentences", "a period only after items that are sentences; if any item is one, every item"),
}
PCT_WORDS = {"%": "% (15%)", "percent": "percent spelled out (15 percent)",
             "%; percent": "% or percent, one way through the draft"}
FORM_WORDS = {"Closed em dash": "an em dash, closed up (the bus\u2014not the car\u2014left)",
              "Spaced en dash": "an en dash with a space each side (the bus \u2013 not the car \u2013 left)",
              "Smart": "smart (\u201cready\u201d, the crew\u2019s, the \u201990s)", "Straight marks": "straight marks (6'2\", a 12\" pipe)", "Words": "words, ft and in (6 ft 2 in, a 12 in pipe)", "Straight": "straight (\"ready\", the crew's)",
              "US": "US", "U.S.": "U.S.", "US; U.S.": "US or U.S., one way through the draft",
              "Closed": "closed up, with a hyphen before a capital or a numeral (noncompliant, non-US)",
              "Hyphenated": "hyphenated (non-compliant)",
              "Period only on sentences": "with a period only when they are sentences (if one is, every item takes one)",
              "Period on every item": "with a period on every item", "No end marks": "with no end mark",
              "Title case": "title case (Chicago 8.159: Plan for the Ground Segment)",
              "Sentence case": "sentence case (Plan for the ground segment)",
              "through": "with through (Tables 2-1 through 2-6)", "to": "with to (Tables 2-1 to 2-6)", "En dash": "with an en dash (Tables 2-1\u20132-6)",
              "Mbps": "Mbps and Gbps", "Mb/s": "Mb/s and Gb/s", "Mbps; Mb/s": "Mbps or Mb/s, one way through the draft"}
OWN_WORD = re.compile(r"(?!(?:and|or|thru)$)[^\W\d_](?:[^\W\d_ ]| (?! )){0,18}[^\W\d_]|[-\u2014/~:+>\u2192]{1,3}", re.I)   # 4.349.0: a joining word or mark of his own


def _joined(v):
    """A range's joining word as the row says it, with its example (4.349.0)."""
    from xrefrange import joined
    return FORM_WORDS.get(v) or f"with {v} (Tables 2-1{joined(v)}2-6)"


PERSON_WORDS = {"Not set": "as the draft does most (we or the company name)", "We": "as we",
                "The company name": "by the company name"}
PART_WORDS = {"Capitalized": "capitalized", "Lower case": "lower case"}
# Rules of the writing tab that the starter rules do not hold (they are settings the checks and macros read)
EXTRA_WRITING = (("numbered_parts", "Chicago style", "Section L.4 and Figure 3 capitalized with their number", CHOICE, "8.180",
                  "Copy Review capitals check; Word: Technical Edit capitals", "section L.4 -> Section L.4"),
                 ("fig_sure", "Mechanics", "How sure the reader must be of a word in a picture for a graphics spelling finding",
                  CHOICE, "", "Copy Review and the Graphics tab's Check; below it, Check by eye", "80%")) + tuple(
    (f"heading_case_{n}", "Headings", f"The case of Heading {n}" + (" and lower" if n == 4 else ""), CHOICE, "2.65",
     "Copy Review headings check; Word: Fix Heading Case", "System Overview / System overview") for n in (1, 2, 3, 4))

# The rule each starter check keeps, as one sentence (the check says what it finds; the rule says what we write)
WRITING_TEXT = {
    "short_last": "A paragraph does not end on a line of one or two words.",          # RC5 (4.270.0)
    "doubled": "No word is written twice in a row.", "spaces": "One space between words, and one after a period.",
    "space_punct": "No space before a comma, period, colon or semicolon.",
    "unmatched": "Every parenthesis and quotation mark is closed.", "range_dash": "A range of numbers or years takes an en dash.",
    "spelling": "Every word is in a word list or a team dictionary.",
    "fig_spelling": "Every word in a figure is in a word list, the Style Sheet or an acronym list.", "blank_paras": "Spacing comes from the style, never blank paragraphs.",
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
    # 4.253.0 (XR1 to XR3): the Copy Review cross-reference checks
    "xref_broken": "Every cross-reference points to a target that is there.",
    "xref_error": "No cross-reference shows an error.",
    "xref_stale": "Every cross-reference shows its target's number now.",
    "xref_mismatch": "A cross-reference names the same kind as its target (a table, a figure, a section).",
    "xref_typed": "A reference to a heading, table or figure is a cross-reference, not typed by hand.",
    "xref_range_ends": "A range of tables or figures runs from first to last, and every one in it is there.",
    "xref_range": "Every number in a range or list of tables or figures is a cross-reference.", **FC.SAYS,      # 4.346.0 (RF-5): the field check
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
    "unit_power": "A unit's power is written raised, never with ^ (in\u00b3, not in^3).",
    "heading_case": "Each heading level keeps one case, as Rules sets it for the level.",
    "voice_tense": "In each section, what we do is told in one tense (will + verb or the present); past performance in the past.",
    "voice_weak": "Where we promise, we say what we will do, not what we may, could or strive to do.",
}

# Look values: one sentence per formatting value (effortformat.FIELDS), {v} the value in force
LOOK_TEXT = {
    "body_font": "Body text is set in {v}.", "body_size": "Body text is {v} pt.", "line_spacing": "Body text line spacing is {v}.",
    "space_after_body": "Body text has {v} pt after each paragraph.", "table_font": "Table text is set in {v}.",
    "table_size": "Table text is {v} pt.", "caption_font": "Captions are set in {v}.", "caption_size": "Captions are {v} pt.",
    "caption_table": "Table captions sit {v} the table.", "caption_figure": "Figure captions sit {v} the figure.",
    "heading_font": "Headings 1 to 3 are set in {v}.", "heading1_size": "Heading 1 is {v} pt.",
    "heading_before": "Headings 1 to 3 have {v} pt before them.",
    "heading_numbers": "Headings are numbered: {v}.", "paper": "Paper is {v}.", "margin_top": "The top margin is {v} in.",
    "margin_bottom": "The bottom margin is {v} in.", "margin_left": "The left margin is {v} in.",
    "margin_right": "The right margin is {v} in.", "hf_left": "The header's left part holds {v}.",
    "hf_center": "The header's center part holds {v}.", "hf_right": "The header's right part holds {v}.",
    "team_line": "The footer's team line reads {v}.", "marking": "The restriction marking reads {v}.",
}
LOOK_UNSET = {"heading_before": "Headings 1 to 3 have the space before them that each heading style sets."}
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
    "off": [rules with a value, off here though on for every effort (4.271.0; a switch's Off is on the style sheet)],
    "except": {id: where the customer asks}}."""
    d = (ws.get(EFFORT_KEY) if ws is not None else None) or {}
    return {"values": dict(d.get("values") or {}), "on": [str(x) for x in d.get("on") or []],
            "off": [str(x) for x in d.get("off") or []],
            "except": {str(k): str(v) for k, v in (d.get("except") or {}).items() if str(v).strip()}}


def save_effort(ws, e):
    if ws is None:
        return
    body = {k: v for k, v in dict(ws.get(EFFORT_KEY) or {}).items() if k not in ("values", "on", "off", "except")}   # limits, page-limited
    body.update({k: v for k, v in (("values", e.get("values")), ("on", e.get("on")), ("off", e.get("off")),
                                   ("except", e.get("except"))) if v})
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
    if rid == "xref_range_word":                          # his words of 2026-12-24: "change through to a word or - or something"
        return "En dash" if t == "\u2013" else t if OWN_WORD.fullmatch(t) else None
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
    return v if v in choices or (rid == "xref_range_word" and readable(rid, v) == v) else default


def _text(rid, v):
    t = VALUES[rid][2]
    if rid == "xref_range_word":
        return t.format(w=_joined(v))
    return t.format(v=v, w=PCT_WORDS.get(v) or PART_WORDS.get(v) or FORM_WORDS.get(v) or PERSON_WORDS.get(v) or v)


def forms(v):
    """The allowed forms of a choice rule's value ("US; U.S." -> ["US", "U.S."])."""
    return [x.strip() for x in str(v if v is not None else "").split(";") if x.strip()]


# 4.271.0 (his card 2026-12-20 22:37 MT, "Name the guide, every rule On/Off"; open item 216): the guide behind each rule
# that Chicago does not hold. (name, its rule, the values it backs or None for any). Mapping on
# claude/stationkeeper-rules-direction.md, "Every rule names its guide and has On/Off".
PLAIN, STE, NIST, GPO, SHIPLEY = "Plain Language", "STE", "NIST", "GPO", "Shipley"
GUIDES = {PLAIN: "Federal Plain Language Guidelines (plainlanguage.gov)",
          STE: "ASD-STE100 Simplified Technical English, Issue 9",
          NIST: "NIST Guide to the SI (SP 811)", GPO: "GPO Style Manual (2016)",
          SHIPLEY: "Shipley Proposal Guide", "Chicago": "The Chicago Manual of Style"}
GUIDE = {
    "long_sentence": (STE, "6.3", lambda v: int(v) <= 25),      # 25 words at most in a description
    "passive": (PLAIN, "", None), "nominal": (PLAIN, "", None), "wordy": (PLAIN, "", None), "shall": (PLAIN, "", None),
    "variants": (PLAIN, "", None), "acr_twice": (PLAIN, "", None),
    "unit_space": (NIST, "7.2", None),
    "unit_power": (NIST, "6.1", None),                             # UP-A (design: guide NIST SP 811, On by default)
    "government": (GPO, "3.21", None),
    "hyphen_forms": ("Chicago", "7.89", None),
    "customer_terms": (SHIPLEY, "", None), "claims": (SHIPLEY, "", None), "captions": (SHIPLEY, "", None),
}
# Rules no guide backs: they start Off for every effort until someone turns them on (his same card). Mistake checks and
# the Formatting, Graphics and Submission settings stay Ours and On (his card 22:53 MT, "Yes, they stay On as Ours").
START_OFF = ("short_last", "data_rate", "numbered_parts")


def global_off(config_dir):
    """The rule ids off for every effort: turned off on Rules, and a rule with no guide not yet turned on."""
    import rulebook as RB
    d = RB.load(config_dir)
    return set(d["off"]) | (set(START_OFF) - set(d.get("on") or []))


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
    if r.get("chicago") and not (r["kind"] == CHOICE and says and std != says[0]):
        return "Chicago " + r["chicago"]
    g = GUIDE.get(r["id"])                                  # 4.271.0: another guide, when it backs the standard value
    if g is None:
        return OURS
    try:
        backs = g[2] is None or g[2](std)
    except (TypeError, ValueError):
        backs = False
    return (g[0] + (" " + g[1] if g[1] else "")) if backs else OURS


# RF1 (open item 213): what a rule affects and the Set for effort mark live in rulemarks (kept apart for size)
from rulemarks import (AFFECTS, COPY_REVIEW, PEOPLE, SET_FOR_EFFORT, SET_SOURCES, SUBMISSION, TEMPLATE,  # noqa: E402,F401
                       WORD_MACROS, affects, effort_text, is_set, set_for_effort, standard_text)


# ------------------------------------------------------------------ the list
def writing(config_dir, ws=None):
    import rulebook as RB
    import techedit as T
    import techsheet as TS
    gvals, goff = global_values(config_dir), global_off(config_dir)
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
             "where": "Rules", "choices": (), "value": None, "on": True, "customer": "", "own": rid == "xref_range_word",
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
        on = rid not in goff                              # 4.271.0: every writing rule is on or off
        r["std_on"] = on
        if ws is not None and kind != FIXED:
            if rid in (soff if kind == SWITCH else e["off"]) and on:     # an old style sheet's Off counts for a switch only
                on, r["source"] = False, "This effort"
            elif rid in e["on"] and not on:
                on, r["source"] = True, "This effort"
        r["on"] = on
        if ws is not None and kind == FIXED and rid in e["except"]:
            r["on"], r["source"], r["customer"] = False, "Customer", e["except"][rid]
        r["basis"] = BASIS.get(rid, "")                          # 4.267.0: what a rule of ours rests on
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
                elif limit_read(ws, key):                      # 4.303.0 (SF-1): shown, and it holds nothing
                    rd = limit_read(ws, key)
                    extra.update(read_said=rd[1], read_where=rd[2] if len(rd) > 2 else "", confirm=["Format | " + EFM.RFP_SUBJECT[key]])
            else:
                v, src = EFM.value(data["company"], key), "Global Standards"
        except Exception:  # noqa: BLE001
            diag.swallowed()
            v, src = None, "Global Standards"
        out.append({"id": "L-" + key, "tab": LOOK, "group": group, "kind": CHOICE, "label": label,
                    "text": (LOOK_TEXT.get(key, label + ": {v}.").format(v=_show(v)) if _show(v) else
                             LOOK_UNSET.get(key) or f"{group}, {label}: not set."),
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
                        "options": LOOK_CHOICES["spacing"] if key == "line_spacing" else PRESET_OPTIONS[key]})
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
    """The writing rule ids not in force (Copy Review and the macros leave them out); RC5: a page-limited rule is in
    force only in a page-limited effort."""
    import ruleguard as RG
    pl = RG.page_limited(ws)
    return sorted(r["id"] for r in writing(config_dir, ws) if not r["on"] or (r["id"] in RG.PL_ONLY and not pl))


def writing_values(config_dir, ws=None):
    """{id: value} for the writing rules with a value, as Copy Review and the macros read them."""
    return {r["id"]: r["value"] for r in writing(config_dir, ws) if r["kind"] == CHOICE and r["id"] in VALUES}


# ------------------------------------------------------------------ changes
def set_on(config_dir, rid, on, ws=None):
    """A rule on or off: for every effort (ws None) or for this effort. 4.271.0: every writing rule has On/Off for every
    effort; an effort sets a fixed rule aside only as the customer asks (set_exception)."""
    import rulebook as RB
    r = get(config_dir, rid, None)
    if r is None or (r["kind"] != SWITCH and (r["tab"] != WRITING or (ws is not None and r["kind"] == FIXED))):
        return None
    if r["tab"] == LOOK:
        if ws is None:
            return RB.set_on(config_dir, rid[1:], on)
        RB.set_effort_on(ws, rid[1:], on)
        save_effort(ws, effort(ws))                            # the effort's workbook follows
        return on
    if ws is None:
        d = RB.load(config_dir)
        d["off"] = [x for x in d["off"] if x != rid] + ([] if on or rid in START_OFF else [rid])
        d["on"] = [x for x in d.get("on") or [] if x != rid] + ([rid] if on and rid in START_OFF else [])
        RB.save(config_dir, d)
        return on
    e = effort(ws)
    if r["kind"] == SWITCH:
        import techsheet as TS
        s = TS.sheet(ws)
        s["off"] = [x for x in s["off"] if x != rid] + ([] if on else [rid])
        TS.save(ws, s)
    else:
        e["off"] = [x for x in e["off"] if x != rid] + ([] if on or rid in global_off(config_dir) else [rid])
    e["on"] = [x for x in e["on"] if x != rid] + ([rid] if on and rid in global_off(config_dir) else [])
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
        row = {"ID": r["id"], "Tab": section(r), "Group": r["group"], "Rule": r["text"],
               "Value": _show(r["value"]) if r["kind"] == CHOICE else "",
               "Choices": "; ".join(_show(c) for c in r["choices"]), "Kind": KIND_WORD[r["kind"]],
               "On": (YES if r["on"] else NO) if _has_on(r, ws) else "", "Source": r.get("shown") or r["source"],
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


def _has_on(r, ws=None):
    """A switch, and (4.271.0) every writing rule but a fixed one on an effort (its customer exception instead)."""
    return r["kind"] == SWITCH or (r["tab"] == WRITING and not (ws is not None and r["kind"] == FIXED))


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
        if r["kind"] != SWITCH and _has_on(r, ws) and row.get("On") not in (None, "") and _yes(row.get("On")) != r["on"]:
            if set_on(config_dir, rid, _yes(row.get("On")), ws) is not None:     # 4.271.0: a writing rule typed on or off
                changed.append(rid)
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
    return list(dict.fromkeys(changed))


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


# ------------------------------------------------------------------ RU3: customer limits and presets (rulelimits.py)
from rulelimits import (CUSTOMER_MIN, PAGE_LIMITED, PRESET_OPTIONS, PRESET_TEXT, customer_limits, fit, fit_to, limit_of, limit_read,  # noqa: E402,F401
                        preset, preset_layer, refresh_effort, set_preset, sync_effort)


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
    return __import__("ruleguard").for_macros(config_dir, ws, out)      # RC-C: when each applies, and its strength


def make_template(config_dir, ws, folder, name, word=None):
    """Make template (call e of the direction, Rules' main button): a .dotx built from the rules in use (the Global
    Standards, the presets and, for an effort, its own values), named and versioned in the template list. Returns the job."""
    import prodrules as PRL
    import prodtemplate as PT
    import templatereg as TR
    import effortset as ES
    import settemplate as SET
    refresh_effort(ws)
    with ES.own(ws):
        std = SET._whole(PRL.for_effort(config_dir, ws), config_dir)       # 4.344.0: with the set's styles and Quick Parts
    name = TR.clean_name(name or std.get("name") or "Template") or "Template"
    ver = TR.next_version(config_dir, name)
    std["_template_name"], std["_template_version"], std["_standard"] = name, ver, std.get("name", "")
    std["name"] = f"{name} v{ver}"
    with ES.own(ws):
        job = PT.make(std, folder, "", word=word, parts_dir=std["_parts_dir"])
    try:
        TR.record(config_dir, name, ver, job.copy, std["_standard"], getattr(job, "validation", None),
                  (ws.name if ws is not None and hasattr(ws, "name") else ""))
    except Exception:  # noqa: BLE001
        diag.swallowed()
    job.template_name, job.template_version = name, ver
    return job
