"""Copy Review's later groups ("Later groups" of claude/stationkeeper-technical-editing-direction.md, designed by his
cards of 2026-12-20 14:50 to 15:02 MT and his words of 14:55 MT). One place that the review calls after capitals and
Keep Together (techedit._caps_and_keep):

    4.262.0 (TE5)  numbers and dashes, G4 and G6: a numeral starting a sentence (Chicago 9.5, a year may), one kind of
                   number one way in a sentence (9.7), "from 10 to 20" (9.62), an en dash in every number range (6.83;
                   identifiers such as FAR 52.212-4 are never changed), the break dash Rules says (his card G6-1:
                   "Closed em dash (Chicago)", 6.91), a capital after a colon when a full sentence follows (6.67),
                   e.g. and i.e. with a comma (6.51), periods and commas inside quotation marks (6.9), US or U.S. as
                   Rules allows (10.33; his card G6-2: "Both allowed, one per draft").
    4.263.0 (TE6)  prefixes, compounds, vertical lists and units, G7 to G9 (techforms.py; his cards G7 "Closed
                   (Chicago), with exceptions" 14:58 MT and G8 "Chicago: period only on sentences" 15:00 MT).
    4.264.0 (TE7)  heading case per level, G2 (techheads.py; his card G2 "Title case 1-3, sentence below" 15:02 MT).

review(paras, sheet, acronyms, on, add): add(rule id, paragraph i, start, end, fix, why, level=None, hit=None) for each
finding. Running text only (no headings or tables) unless a check says otherwise. The same rules as the Technical Edit
macros in Word (Fix Dashes and Numbers). Rules and word lists only; nothing leaves the PC."""
import re

EN, EM = "\u2013", "\u2014"
FIX, CHECK = "Fix", "Check"
NUM = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"
SMALL = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}
UNIT_AFTER = (r"\s*(?:%|percent\b|kg\b|g\b|km\b|cm\b|mm\b|m\b|mi\b|ft\b|in\.|lb\b|V\b|kV\b|W\b|kW\b|MW\b|A\b|Hz\b|kHz\b|"
              r"MHz\b|GHz\b|dB\b|dBm\b|s\b|ms\b|min\b|h\b|hr\b|hrs\b|K\b|°C|°F|Mbps\b|Gbps\b|kbps\b|MB\b|GB\b|TB\b|psi\b|"
              r"days?\b|weeks?\b|months?\b|years?\b|hours?\b|minutes?\b|seconds?\b|people\b|staff\b|FTEs?\b)")
RANGE_BEFORE = re.compile(r"\b(?:pages?|pp?\.|ages?|years?|days?|weeks?|months?|hours?|steps?|levels?|items?|paragraphs?|"
                          r"chapters?|weeks|FY|CY|Q)\s*$", re.I)
# 4.342.0: the number right after one of these is the thing's own (Table 2-1), never a range; so is one later in its list
# (Tables 2-1, 2-2 and 2-4; Tables 2-1 to 2-6) unless years or a unit say otherwise. The same in Word (SKW_TeFix, LABEL)
_LABEL = r"\b(?:Figures?|Figs?\.?|Tables?|Exhibits?|Sections?|Appendix|Appendices|Attachments?)\s*"
LABEL_BEFORE = re.compile(_LABEL + "$", re.I)
LABEL_LIST = re.compile(_LABEL + r"(?:[A-Z]?\d+(?:[.-]\d+)*\s*(?:,\s*and\b|,|and\b|to\b|through\b|" + EN + r")\s*)+$", re.I)
# a hyphen between numbers right after one of these is an identifier (FAR 52.212-4, DD Form 254, Part 15-3): never changed
IDENT_BEFORE = re.compile(r"(?:\b(?:FAR|DFARS|MIL|STD|DoD[DI]?|DOD[DI]?|No\.?|Nos\.?|Part|Clause|Form|DD|SF|ISO|IEEE|RFC|NIST|"
                          r"SP|CLIN|SLIN|Rev\.?|Model|Serial|S/N|P/N|Phone|Tel\.?|ext\.?|Ext\.?|Lot|Contract|Order|TO|AR|AFI|"
                          r"FIPS|ANSI|AS|DID|DI|CDRL|Item No\.?)|[A-Z]{2,}[-/]?)\s*$")
SUBJECT = {"the", "we", "our", "this", "these", "that", "those", "it", "they", "each", "every", "a", "an", "all", "its", "their",
           "there", "he", "she", "you", "i", "no", "one", "some", "most", "many", "both", "everyone", "nothing"}
STARTERS = SUBJECT | {"in", "on", "at", "for", "with", "as", "by", "if", "when", "after", "before", "since", "while", "however",
                      "then", "also", "to", "from", "because", "although"}
SENT_SPLIT = re.compile(r"(?<=[.!?])[\"'”’)]?\s+(?=[A-Z0-9\"“(])")


def _sentences(text):
    out, s = [], 0
    for m in SENT_SPLIT.finditer(text):
        out.append((s, m.start() + 1))
        s = m.end()
    if s < len(text):
        out.append((s, len(text)))
    return [(a, b) for a, b in out if text[a:b].strip()]


def _year(x):
    return bool(re.fullmatch(r"(?:1[5-9]|20)\d\d", x))


def _ident(text, at):
    """True when the number at `at` is part of an identifier (a word of capitals or a clause label right before it, or a
    number with two points, such as 52.212)."""
    before = text[max(0, at - 16):at]
    return bool(IDENT_BEFORE.search(before)) or bool(re.search(r"\d\.\d+\.\s*$", before))


def big_in_sentence(sentence):
    """True when a sentence holds a count of 10 or more written as a numeral (not a year, a part number or a range
    end of an identifier): then Chicago 9.7 keeps every number of that kind a numeral, and one to nine are not spelled
    out there."""
    for m in re.finditer(r"(?<![\w.,/-])(" + NUM + r")(?![\w/-])", sentence):
        x = m.group(1).replace(",", "")
        if _year(x) or _ident(sentence, m.start()):
            continue
        before = sentence[max(0, m.start() - 12):m.start()]
        if re.search(r"(Figure|Table|Exhibit|Section|Volume|Appendix|Attachment|page|para|p\.|No\.|Rev|Phase|Step|Level|Tier|Option|CLIN|Item)\s*$",
                     before, re.I):
            continue
        try:
            if float(x) >= 10:
                return True
        except ValueError:
            continue
    return False


# ------------------------------------------------------------------ TE5: numbers (G4)
def numbers(p, on, add):
    t = p["text"]
    running = not p.get("heading") and not p.get("table")
    if running and on("num_start"):
        for a, b in _sentences(t):
            m = re.match(r"\s*(" + NUM + r")", t[a:b])
            if not m:
                continue
            x = m.group(1).replace(",", "")
            if _year(x) or (a == 0 and re.match(r"\s*\d+(?:\.\d+)*[.)]?\s", t) and "." in t[:m.end(1) + 2]):
                continue                                           # a year may; a typed list or section number (2.3.4, 1.)
            if not re.match(r"[ \u00a0]+[a-z(]", t[a + m.end(1):]):
                continue                                           # a label or a note mark (1 Fully burdened), not prose
            s = a + m.start(1)
            add("num_start", p["i"], s, a + m.end(1), "",
                "Chicago 9.5: a numeral never starts a sentence (a year may). Reword it, or spell the number out.")
    if running and on("num_category"):
        for a, b in _sentences(t):
            sent = t[a:b]
            if not big_in_sentence(sent):
                continue
            for m in re.finditer(r"\b(" + "|".join(SMALL) + r")\b(?=\s+(?:to|and|or|of|\w+s\b))", sent, re.I):
                if re.match(r"\s+of\s+(?:the|our|its|their|these|those|them)\b", sent[m.end():], re.I):
                    continue                                       # "two of the sites" is not a count beside a numeral
                add("num_category", p["i"], a + m.start(), a + m.end(), str(SMALL[m.group(1).lower()]),
                    "Chicago 9.7: numbers of one kind in a sentence are numerals when one of them is 10 or more.")
    if on("range_from"):
        for m in re.finditer(r"\b(from|between)\s+(" + NUM + r")\s*[-‐‑" + EN + EM + r"]\s*(" + NUM + r")(?![\w-])", t, re.I):
            word = "to" if m.group(1).lower() == "from" else "and"
            add("range_from", p["i"], m.start(2), m.end(3), f"{m.group(2)} {word} {m.group(3)}",
                f"Chicago 9.62: {m.group(1).lower()} takes {word}, not a dash.")
    if on("range_dash") and not p.get("heading"):
        for m in re.finditer(r"(?<![\w.,/\-" + EN + r"])(" + NUM + r")-(" + NUM + r")(?![\w/\-]|\.\d)", t):
            a, b = m.group(1).replace(",", ""), m.group(2).replace(",", "")
            if _ident(t, m.start()) or re.match(r"\d{3}-\d{4}$", m.group(0)):          # FAR 52.212-4, a phone number
                continue
            if re.search(r"\b(?:from|between)\s*$", t[:m.start()], re.I):
                continue                                           # range_from says it with words
            if LABEL_BEFORE.search(t[:m.start()]):
                continue
            sure = (_year(a) and _year(b)) or bool(re.match(UNIT_AFTER, t[m.end():])) or bool(RANGE_BEFORE.search(t[:m.start()]))
            if not sure and LABEL_LIST.search(t[:m.start()]):
                continue
            add("range_dash", p["i"], m.start(), m.end(), f"{m.group(1)}{EN}{m.group(2)}",
                "Chicago 6.83: an en dash in a range of numbers." + ("" if sure else
                " Check it is a range and not a code or an identifier."), level=FIX if sure else CHECK)


# ------------------------------------------------------------------ TE5: dashes and punctuation (G6)
def _forms(v):
    return [x.strip() for x in str(v or "").split(";") if x.strip()]


PUNCT_OUT = re.compile(r"(?<=[A-Za-z.!?%)])([”\"])([.,])")      # a period or comma after the closing quotation mark


def punctuation(p, on, add, values, us):
    t = p["text"]
    if on("dash_break") and not p.get("table") and not p.get("heading") and not t.isupper():   # a title's separator is left
        way = values.get("dash_break") or "Closed em dash"
        if way == "Spaced en dash":
            want, why = f" {EN} ", "Rules: a spaced en dash for a break (ours)."
            rx = r"(?<=[A-Za-z,)’'”])(?:\s*--\s*|\s+-\s+|\s*" + EM + r"\s*)(?=[A-Za-z(“‘'\"])"
        else:
            want, why = EM, "Chicago 6.91: an em dash, closed up, for a break."
            rx = r"(?<=[A-Za-z,)’'”])(?:\s*--\s*|\s+-\s+|\s+" + EN + r"\s+|\s+" + EM + r"\s*|\s*" + EM + r"\s+)(?=[A-Za-z(“‘'\"])"
        for m in re.finditer(rx, t):
            if m.group(0) == want:
                continue
            add("dash_break", p["i"], m.start(), m.end(), want, why)
    sized = []
    if on("feet_inches"):                                    # 4.341.0 (his pick 2026-12-23 21:19 MT, "Set it on Rules")
        import techquotes as TQ
        for a, b, fix, why in TQ.measures(t, values.get("feet_inches") or TQ.STRAIGHT_MARKS, p.get("hide") or (), p.get("gaps") or ()):
            sized.append((a, b)); add("feet_inches", p["i"], a, b, fix, why)
    way = (values.get("quotes") or "Smart") if on("quotes") else ""            # 4.339.0 (TW-1): Smart or Straight
    if way:
        import techquotes as TQ
        moved = {m.start() for m in PUNCT_OUT.finditer(t)} if on("quote_punct") and not p.get("heading") and not p.get("table") else ()
        for a, b, fix, why in TQ.marks(t, way, p.get("hide") or (), p.get("gaps") or ()):
            if a not in moved and not any(s <= a < e for s, e in sized):   # quote_punct makes that one right as it moves it
                add("quotes", p["i"], a, b, fix, why)
    if p.get("heading") or p.get("table"):
        return
    if on("colon_cap"):
        for m in re.finditer(r"(?<![\d\s]):\s+([a-z][a-z'’]*)\b", t):
            rest = t[m.start(1):]
            end = re.search(r"[.!?](?:\s|$)", rest)
            clause = rest[:end.start()] if end else rest
            if m.group(1) in SUBJECT and len(clause.split()) >= 5 and ";" not in clause:
                w = m.group(1)
                add("colon_cap", p["i"], m.start(1), m.end(1), w[0].upper() + w[1:],
                    "Chicago 6.67: a full sentence after a colon starts with a capital.")
    if on("eg_comma"):
        for m in re.finditer(r"\b(e\.g\.|i\.e\.)(?=[ \u00a0]+[\w(“\"])", t, re.I):
            add("eg_comma", p["i"], m.start(1), m.end(1), m.group(1) + ",", "Chicago 6.51: e.g. and i.e. take a comma after them.")
    if on("quote_punct"):
        for m in PUNCT_OUT.finditer(t):
            add("quote_punct", p["i"], m.start(), m.end(), m.group(2) + {"Smart": "”", "Straight": '"'}.get(way, m.group(1)),
                "Chicago 6.9: periods and commas go inside the closing quotation mark.")
    if on("us_form") and us[0] and not t.isupper():           # a line in capitals may say "US" for "us"
        minor, allowed = us
        rx = r"\bU\.\s?S\.(?!\s?A\b)" if minor == "U.S." else r"(?<![\w.])US(?![\w.])"
        fix = "U.S." if minor == "US" else "US"
        if len(allowed) > 1:
            why = f"Rules allow US and U.S., one way through the draft; this draft uses {fix} more."
        elif fix == "US":
            why = "Chicago 10.33: US, with no periods."
        else:
            why = "Rules: U.S. (ours)."
        for m in re.finditer(rx, t):
            nxt = re.match(r"\s+[“\"]?([A-Z][a-z]*)", t[m.end():])      # "in the U.S. The team" ends a sentence
            ends = minor == "U.S." and (not t[m.end():].strip() or (nxt and nxt.group(1).lower() in STARTERS))
            add("us_form", p["i"], m.start(), m.end(), fix + ("." if ends else ""), why)


def us_minor_of(alltext, values):
    """(the form of US to flag in this draft, the forms Rules allows): the form Rules does not allow, or, when both are
    allowed, the one the draft uses less ("" when there is nothing to flag)."""
    allowed = _forms(values.get("us_form") or "US") or ["US"]
    n_us = len(re.findall(r"(?<![\w.])US(?![\w.])", alltext))
    n_dot = len(re.findall(r"\bU\.\s?S\.(?!\s?A\b)", alltext))
    if len(allowed) == 1:
        other = "U.S." if allowed[0] == "US" else "US"
        return (other if (n_dot if other == "U.S." else n_us) else ""), allowed
    if n_us and n_dot:
        return ("U.S." if n_us >= n_dot else "US"), allowed
    return "", allowed


# ------------------------------------------------------------------ the review
def review(paras, sheet, acronyms, on, add):
    values = (sheet or {}).get("values") or {}
    body = [p for p in paras if p["text"].strip()]
    alltext = "\n".join(p["text"] for p in body if not p.get("heading"))
    us = us_minor_of(alltext, values) if on("us_form") else ("", [])
    for p in body:
        numbers(p, on, add)
        punctuation(p, on, add, values, us)
    import techforms                                           # 4.263.0 (TE6)
    techforms.review(paras, sheet, acronyms, on, add)
    import techheads                                           # 4.264.0 (TE7)
    techheads.review(paras, sheet, acronyms, on, add)
