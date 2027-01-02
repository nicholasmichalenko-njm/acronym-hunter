"""Technical Edit (3.54.0): copy review of a Word draft by rules (claude/stationkeeper-technical-edit-plan-3.54.html,
decisions in claude/stationkeeper-technical-edit-decisions-2026-11-04.md). Starter rules follow the Chicago Manual of
Style (with the team's choice of numbers one to nine spelled out), mechanics and federal plain language; the team's banned
phrases, dictionaries and acronym list, and each effort's style sheet, sit on top. Rules and word lists only, no AI.
A finding is a suggestion: {key, rule, group, level ("Fix" | "Check"), para, start, end, hit, fix, sentence, section,
why}. para is the paragraph's place in document.xml (every w:p in order, tables included), start/end the characters of
hit inside that paragraph's text, so techeditdocx can write the accepted ones as tracked changes in a copy.

read(path) / rules() / LEVELS / review(path or paras, level, sheet, refs) / section_stats(paras) / grade(text).
Nothing leaves the PC."""
import os, re, zipfile, zlib
import fieldcheck as FC
import techcover as TCV
from counted import s as _pl

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"     # a text box again, for an older Word
FIX, CHECK = "Fix", "Check"
GROUPS = ("Mechanics", "Consistency", "Chicago style", "Plain language", "Voice", "Customer language", "Persuasion",
          "Leftovers", "Acronyms", "Banned phrases", "Cross-references")
LEVELS = {"full": ("Full copy review", GROUPS),
          "consistency": ("Consistency and mechanics", ("Mechanics", "Consistency", "Chicago style", "Acronyms", "Leftovers", "Banned phrases",
                                                         "Cross-references")),
          "last": ("Last look", ("Leftovers", "Banned phrases", "Mechanics:doubled", "Leftovers:stale", "Cross-references", "Field codes"))}
SENTENCE_MAX = 25                                   # decision 2; 4.271.0: STE 6.3 (his card 2026-12-20 22:37 MT)
NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
TENS = {"ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
        "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
        "eighty": 80, "ninety": 90, "hundred": 100}
# 4.339.0: "one hundred" is one number; "several hundred" is no count, and "twenty thousand" or "one hundred and ten" stay whole
_W19, _BIG = "|".join(NUMBER_WORDS[1:]), "hundred|thousand|million|billion"
_W10 = "|".join(w for w in TENS if w != "hundred")
_LARGE = re.compile(rf"\b(?:({_W19}) hundred\b(?! (?:and )?(?:{_W19}|{_W10}|{_BIG})\b)|({_W10})\b(?![- ](?:{_W19})\b)(?! (?:{_BIG})\b))", re.I)
_LARGE_IN = re.compile(rf"(?:\b(?:{_BIG})(?: and)?|\b(?:{_W19}|{_W10}))[ -]$", re.I)
UNITS = r"(?:kg|km|cm|mm|nm|µm|um|m|g|mg|lb|lbs|ft|in|V|mV|kV|W|kW|MW|A|mA|Hz|kHz|MHz|GHz|dB|dBW|dBm|s|ms|µs|us|min|hr|h|K|°C|°F|Mbps|Gbps|kbps|MB|GB|TB|N|Pa|kPa|psi)"
WORDY = {"in order to": "to", "due to the fact that": "because", "at this point in time": "now", "in the event that": "if",
         "prior to": "before", "subsequent to": "after", "a number of": "several", "the majority of": "most",
         "has the ability to": "can", "have the ability to": "can", "with regard to": "about", "with respect to": "about",
         "for the purpose of": "to", "in close proximity to": "near", "each and every": "each", "first and foremost": "first",
         "in spite of the fact that": "although", "at the present time": "now", "in an effort to": "to",
         "on a regular basis": "regularly", "is able to": "can", "are able to": "can", "in addition to": "besides",
         "a large number of": "many", "on an annual basis": "yearly", "until such time as": "until"}
NOMINAL = {"make a decision": "decide", "made a decision": "decided", "conduct an analysis": "analyze", "perform an analysis": "analyze",
           "provide assistance": "help", "perform an assessment": "assess", "conduct an assessment": "assess",
           "give consideration to": "consider", "make a recommendation": "recommend", "reach a conclusion": "conclude",
           "take action": "act", "make an adjustment": "adjust", "conduct a review": "review", "perform a review": "review",
           "provide an explanation": "explain", "make a determination": "determine", "achieve compliance": "comply"}
VARIANTS = (("website", "web site"), ("email", "e-mail"), ("online", "on-line"), ("dataset", "data set"), ("timeline", "time line"),
            ("workforce", "work force"), ("healthcare", "health care"), ("lifecycle", "life cycle"), ("database", "data base"),
            ("startup", "start-up"), ("ground station", "groundstation"), ("real time", "realtime"), ("cybersecurity", "cyber security"))
CLAIMS = ("world-class", "best-in-class", "unmatched", "unparalleled", "state-of-the-art", "cutting-edge", "industry-leading",
          "second to none", "unrivaled", "best-of-breed", "premier", "leading-edge")      # a space or hyphen between words both match
CUSTOMER_TERMS = {"client": "Government", "the customer's government": "the Government"}
PASSIVE = re.compile(r"\b(am|is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?(\w+ed|\w+en|built|made|done|held|kept|sent|set|led|met|"
                     r"paid|put|run|said|seen|shown|told|won|bought|brought|caught|found|given|known|taken|written|chosen|"
                     r"drawn|grown|thrown|begun|sold|sought|taught|thought|understood|withheld)\b", re.I)
PLACEHOLDER = re.compile(r"\[(?:insert|tbd|tbr|add|placeholder|customer|company|name|xx+)[^\]]*\]|\bTBD\b|\bTBR\b|\bX{2,}\b|"
                         r"\bX\.X\b|\blorem ipsum\b|<\s*(?:customer|company|insert)[^>]*>|\bCompany Name\b", re.I)
NUMBERED_PART = re.compile(r"\b(Section|Volume|Figure|Table|Attachment|Appendix|Exhibit|Chapter) (?=[A-Z0-9]+\b)")
_WORD = re.compile(r"[A-Za-z][A-Za-z'’]+")
# 4.262.0 to 4.264.0 (TE5 to TE7, "Later groups" of claude/stationkeeper-technical-editing-direction.md): more kinds to
# filter by in Copy Review's list (the page's controls stay as they are)
LATER_GROUPS = ("Numbers", "Punctuation", "Hyphens", "Units", "Lists", "Headings", "Field codes")
GROUPS += LATER_GROUPS
LEVELS["full"] = ("Full copy review", GROUPS)
LEVELS["consistency"] = (LEVELS["consistency"][0], LEVELS["consistency"][1] + LATER_GROUPS)
# 4.267.0 (V1, the direction page's "Voice"): words after is or are that read as a state, not a passive (is based)
STATE_WORDS = {"based", "located", "interested", "involved", "committed", "dedicated", "experienced", "qualified", "pleased",
               "focused", "aligned", "equipped", "positioned"}
BY_WHOM = re.compile(r"\s+by\s+((?:[\w'’-]+\s+){0,5}?[\w'’-]+)(?=\s*[,.;:()]|\s+(?:to|in|for|with|at|on|and|from|during|"
                     r"when|which|that|so|after|before|under)\b|\s*$)")


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Q[1-4]", "FY", "CY", "then", "now")


def passive_finds(text):
    """The passive matches in a text, state words left out (4.267.0)."""
    return [m for m in PASSIVE.finditer(text) if m.group(2).lower() not in STATE_WORDS]


# ------------------------------------------------------------------ reading
def read(path):
    """[{"i", "text", "style", "heading", "table", "outline"}] every paragraph in document.xml in order; also the document's
    leftovers: {"tracked": n, "comments": n, "hidden": n}."""
    from lxml import etree
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"), parser=parser)
        has_comments = "word/comments.xml" in z.namelist()
        ncom = len(re.findall(rb"<w:comment ", z.read("word/comments.xml"))) if has_comments else 0
    out = []
    for i, p in enumerate(root.iter(W + "p")):
        st = p.find(f"{W}pPr/{W}pStyle")
        sid = st.get(W + "val") if st is not None else ""
        ol = p.find(f"{W}pPr/{W}outlineLvl")
        text = _ptext(p)                                         # UP-A: a raised power after a unit reads raised (in³)
        table = any(a.tag == W + "tbl" for a in p.iterancestors())
        head = (ol is not None) or sid.lower().startswith("heading") or sid.lower() in ("title",)
        num = p.find(f"{W}pPr/{W}numPr")                         # 4.263.0 (TE6): a real Word list item
        out.append({"i": i, "text": text, "style": sid, "heading": head, "table": table,
                    "outline": int(ol.get(W + "val")) if ol is not None else None,
                    "list": (num is not None and not head) or sid.lower().startswith("list"), "hide": _hidden(p), "gaps": _gaps(p),
                    "inner": _inner(p), "copy": any(a.tag == MC_FALLBACK for a in p.iterancestors())})
    left = {"tracked": len(root.findall(f".//{W}ins")) + len(root.findall(f".//{W}del")), "comments": ncom,
            "hidden": len(root.findall(f".//{W}vanish"))}
    return out, left


def _hidden(p):
    """[(start, end)] of the paragraph's hidden words, in its text (4.339.0)."""
    out, pos = [], 0
    for t in p.iter(W + "t"):
        v = t.getparent().find(f"{W}rPr/{W}vanish")
        n = len(t.text or "")
        if n and v is not None and v.get(W + "val") not in ("0", "false", "off"):
            out.append((pos, pos + n))
        pos += n
    return out


def _inner(p):
    """[(start, end)] of a text box's words in the paragraph that holds it: they are paragraphs of their own too (4.382.0)."""
    out, pos = [], 0
    for t in p.iter(W + "t"):
        n = len(t.text or "")
        if n and next(a for a in t.iterancestors() if a.tag == W + "p") is not p:
            out.append((pos, pos + n))
        pos += n
    return out


PARTS = (("header", "Header"), ("footer", "Footer"), ("footnotes", "Footnote"), ("endnotes", "Endnote"))
PART_STEP = 1_000_000                                # a paragraph of the k-th part is numbered from k times this


def part_paras(path):
    """The paragraphs of the headers, footers, footnotes and endnotes (4.382.0, NC-1), as read() gives the text's, each with its
    "part" and "where"."""
    from lxml import etree
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    out, k = [], 0
    with zipfile.ZipFile(path) as z:
        for kind, where in PARTS:
            for n in sorted(x for x in z.namelist() if re.fullmatch(rf"word/{kind}\d*\.xml", x)):
                k += 1
                try:
                    root = etree.fromstring(z.read(n), parser=parser)
                except (etree.XMLSyntaxError, zipfile.BadZipFile, zlib.error, EOFError, OSError, NotImplementedError, RuntimeError):     # one that can't be read: the others are
                    import diag
                    diag.swallowed()
                    continue
                for i, p in enumerate(root.iter(W + "p")):
                    st = p.find(f"{W}pPr/{W}pStyle")
                    out.append({"i": k * PART_STEP + i, "text": _ptext(p), "style": st.get(W + "val") if st is not None else "", "heading": False, "table": False,
                                "outline": None, "list": False, "hide": _hidden(p), "gaps": _gaps(p), "inner": _inner(p),
                                "copy": any(a.tag == MC_FALLBACK for a in p.iterancestors()), "part": n, "where": where})
    return out


def _gaps(p):
    """Where a tab or a line break stands in the paragraph's text, which leaves them out (4.339.0)."""
    out, pos = [], 0
    for e in p.iter(W + "t", W + "tab", W + "br"):
        if e.tag == W + "t":
            pos += len(e.text or "")
        elif e.getparent().tag == W + "r" and pos:
            out.append(pos)
    return out


def _unmatched(t, gaps):
    """A parenthesis or quotation mark with no partner, a mark for feet or inches (12") not counted (4.341.0)."""
    import techquotes as TQ
    size = [t[i] for i in TQ.sizes(t, gaps)]
    return t.count("(") != t.count(")") or t.count("\u201c") != t.count("\u201d") - size.count("\u201d") or (t.count('"') - size.count('"')) % 2


_CAPTION_NO = r"\s*(?:Figure|Table|Exhibit)\s+[A-Z]?\d+(?:[.-]\d+)?[.:]?"


def _caption_words(t, gaps, style=""):
    """Where a caption's words start, after its number and a space or a tab (4.374.0, D97: our own captions have the tab,
    which the text leaves out, so none was checked); None when the paragraph is not a caption. A line of a list of
    figures or tables is not one."""
    if style.lower().startswith(("toc", "tableoffigures")):
        return None
    if gaps and re.fullmatch(_CAPTION_NO + r"\s*", t[:gaps[0]]):
        at = gaps[0]
    else:
        m = re.match(_CAPTION_NO + r"\s", t)
        if m is None:
            return None
        at = m.end()
    at += len(t[at:]) - len(t[at:].lstrip())
    return at if at < len(t) else None


def _ptext(p):
    """A paragraph's text as its w:t pieces, a run set Superscript right after a unit read raised (in³, same length)."""
    import unitpower as UP
    out = []
    for t in p.iter(W + "t"):
        x = t.text or ""
        r = t.getparent()
        va = r.find(f"{W}rPr/{W}vertAlign") if r is not None else None
        if x and va is not None and va.get(W + "val") == "superscript":
            x = UP.raised_run("".join(out[-8:]), x)
        out.append(x)
    return "".join(out)


def sentences(text):
    """[(start, end)] of each sentence in a paragraph."""
    out, s = [], 0
    for m in re.finditer(r"(?<=[.!?])[\"'”’)]?\s+(?=[A-Z0-9\"“(])", text):
        out.append((s, m.start() + (1 if text[m.start():m.start() + 1] in "\"'”’)" else 0)))
        s = m.end()
    if s < len(text):
        out.append((s, len(text)))
    return [(a, b) for a, b in out if text[a:b].strip()]


def _sentence_at(text, pos):
    for a, b in sentences(text):
        if a <= pos < b:
            return text[a:b].strip()
    return text.strip()


# ------------------------------------------------------------------ word lists
_WORDS = None


def word_list():
    """The offline word list (assets/spelling_words.txt, from SCOWL) as a set, read once; comment lines left out."""
    global _WORDS
    if _WORDS is None:
        import app_gui as A
        p = A.asset_path("spelling_words.txt") or ""                       # SCOWL, American, sizes up to 70 (4.19.0: built, in _internal)
        try:
            with open(p, encoding="utf-8") as f:
                _WORDS = {w.strip().lower() for w in f if w.strip() and not w.startswith("#")}
        except OSError:
            _WORDS = set()
    return _WORDS


def _known(w, words, extra):
    lw = w.lower().replace("’", "'")
    if lw in words or lw in extra:
        return True
    for suf, rep in (("'s", ""), ("s", ""), ("es", ""), ("ies", "y"), ("ed", ""), ("ed", "e"), ("ing", ""), ("ing", "e"),
                     ("ly", ""), ("er", ""), ("est", ""), ("ment", ""), ("ness", ""), ("ation", "ate"), ("ization", "ize"),
                     ("able", ""), ("al", ""), ("ity", ""), ("ive", "e"), ("ive", "")):
        if lw.endswith(suf) and len(lw) - len(suf) >= 3 and (lw[: -len(suf)] + rep) in words:
            return True
    return False


# ------------------------------------------------------------------ the starter rules
def rules():
    """[{id, group, finds, level, example}] the starter rules, for the rules list and the style sheet's off switches."""
    return [dict(zip(("id", "group", "finds", "level", "example"), r)) for r in (
        ("doubled", "Mechanics", "A word written twice in a row", FIX, "the the"),
        ("spaces", "Mechanics", "Two or more spaces between words", FIX, "the  bus"),
        ("space_punct", "Mechanics", "A space before a comma, period, colon or semicolon", FIX, "word ,"),
        ("unmatched", "Mechanics", "A parenthesis or quote left open", CHECK, "(no closing"),
        ("range_dash", "Mechanics", "A hyphen between years in a range (use an en dash)", FIX, "2027-2029"),
        ("spelling", "Mechanics", "Words in no word list and no team dictionary", CHECK, "telemtry"),
        ("fig_spelling", "Mechanics", "A misspelled word in a figure", CHECK, "Telemtry in a diagram"),   # GS1 (4.265.0), figspell
        ("blank_paras", "Mechanics", "Blank paragraphs used for spacing", CHECK, "two empty paragraphs"),
        ("variants", "Consistency", "One term written two ways in the draft", CHECK, "website and web site"),
        ("hyphen_forms", "Consistency", "A hyphenated word also written closed or open", CHECK, "re-use and reuse"),
        ("names", "Consistency", "A person's name spelled or written another way", CHECK, "Jon Smith for John Smith"),   # NC-1 (4.382.0), namecheck.py
        ("government", "Consistency", "government in lower case when the draft capitalizes it for the customer", CHECK, "the government"),
        ("unit_space", "Consistency", "A number touching its unit", FIX, "5kg"),
        ("numbers_small", "Chicago style", "1 to 9 as numerals in running text (spell out)", CHECK, "7 engineers"),
        ("numbers_large", "Chicago style", "10 and up spelled out (use numerals)", CHECK, "twelve engineers"),
        ("serial_comma", "Chicago style", "A list of three with no comma before and or or", CHECK, "power, thermal and data"),
        ("percent", "Chicago style", "% and percent both used in the draft (keep one way)", CHECK, "15% and 20 percent"),
        ("capitals", "Chicago style", "A capital in running text on a word that is not a proper noun", CHECK, "our Program"),
        ("keep_together", "Chicago style", "Places a line could break where it should not (Keep Together in Word)", CHECK, "10 kg, Section L.4"),
        # 4.262.0 (TE5): numbers and dashes, G4 and G6 (techlater.py)
        ("num_start", "Numbers", "A sentence that starts with a numeral", CHECK, "12 sensors cover the site."),
        ("num_category", "Numbers", "One kind of number written both ways in a sentence", CHECK, "eight to 12 sensors"),
        ("range_from", "Numbers", "from or between with a dash", FIX, "from 10-20"),
        ("dash_break", "Punctuation", "A break in a sentence written another way than Rules says", FIX, "the bus -- not the car"),
        ("colon_cap", "Punctuation", "A full sentence after a colon that starts in lower case", CHECK, "One rule: the team owns it."),
        ("eg_comma", "Punctuation", "e.g. or i.e. with no comma after it", FIX, "e.g. a sensor"),
        ("quote_punct", "Punctuation", "A period or comma outside the closing quotation mark", FIX, "\u201cready\u201d."),
        ("quotes", "Punctuation", "A quotation mark or apostrophe another way than Rules says", FIX, "\"ready\", the crew's"),   # TW-1 (techquotes)
        ("feet_inches", "Punctuation", "Feet or inches written another way than Rules says", FIX, "a curly mark after 12"),
        ("us_form", "Punctuation", "US or U.S. written another way than Rules says", FIX, "U.S. for US"),
        # 4.263.0 (TE6): prefixes, compounds, vertical lists and units, G7 to G9 (techforms.py)
        ("prefix_closed", "Hyphens", "A prefix written another way than Rules says", FIX, "non-linear"),
        ("ly_hyphen", "Hyphens", "An adverb ending in -ly hyphenated to the next word", FIX, "highly-reliable"),
        ("compound_mod", "Hyphens", "A compound hyphenated after its noun, or open before it", FIX, "data in real-time"),
        ("list_punct", "Lists", "A list item's end mark another way than Rules says", FIX, "fragments with periods"),
        ("list_caps", "Lists", "A list item that starts in lower case", FIX, "\u2022 provide reports"),
        ("list_lead", "Lists", "A full-sentence lead-in to a list that ends with a period", CHECK, "The team does three things."),
        ("list_parallel", "Lists", "A list item that starts another way than the others", CHECK, "Testing, Training, Reports"),
        ("unit_symbol", "Units", "A unit symbol in the wrong case, plural or with a period", FIX, "10 KHZ, 5 kgs"),
        ("unit_numeral", "Units", "A number spelled out before a unit symbol", FIX, "five kg"),
        ("unit_mixed", "Units", "One unit written both as a symbol and in words", CHECK, "km and kilometers"),
        ("data_rate", "Units", "A data rate written another way than Rules says", FIX, "Mb/s for Mbps"),
        ("unit_power", "Units", "A power written with ^", FIX, "in^3 for in\u00b3"),   # UP-A (unitpower.py)
        # 4.264.0 (TE7): heading case per level, G2 (techheads.py)
        ("heading_case", "Headings", "A heading in another case than Rules says for its level", FIX, "System overview in Heading 1"),
        ("long_sentence", "Plain language", f"A sentence longer than {SENTENCE_MAX} words", CHECK, "38 words"),
        ("short_last", "Plain language", "A paragraph that ends on a line of one or two words (page-limited)", CHECK, "...of the system."),   # RC5
        ("passive", "Plain language", "Passive voice", CHECK, "was validated by"),
        # 4.267.0 (V1): voice held steady, flag only (techvoice.py)
        ("voice_person", "Voice", "We and the company name both used for us", CHECK, "we deliver ... the company tests"),
        ("voice_tense", "Voice", "What we do told in another tense than the section's usual one", CHECK, "we will deliver ... we track"),
        ("voice_weak", "Voice", "A weak word where we promise something", CHECK, "we will strive to"),
        ("wordy", "Plain language", "Wordy phrases", CHECK, "in order to"),
        ("nominal", "Plain language", "Nouns made from verbs", CHECK, "make a decision"),
        ("customer_terms", "Customer language", "Generic words for the customer's terms", CHECK, "client"),
        ("shall", "Customer language", "shall written by the offeror (the customer's word)", CHECK, "The payload shall"),
        ("claims", "Persuasion", "A claim with no number in its sentence", CHECK, "world-class"),
        ("captions", "Persuasion", "A figure or table caption that states no benefit", CHECK, "Figure 3. Block diagram"),
        ("placeholders", "Leftovers", "Placeholders and notes left in the draft", FIX, "[Insert], TBD, XX"),
        ("stale", "Leftovers", "Another effort's name from reused text", FIX, "a name from another effort"),
        ("file_left", "Leftovers", "Tracked changes, comments or hidden text still in the file", FIX, "3 comments"),
        ("acr_case", "Acronyms", "An acronym written another way than the acronym list", CHECK, "DOD for DoD"),
        ("acr_twice", "Acronyms", "An acronym spelled out more than once", CHECK, "(SOW) twice"),
        ("banned", "Banned phrases", "The Global banned phrases (Words and Terms)", FIX, "utilize"),
        # 4.253.0 (XR1 to XR3): cross-references, read by xrefreview.py; Word fixes them (Apply Cross-reference Fixes)
        ("xref_broken", "Cross-references", "A cross-reference whose target is gone", FIX, "Error! Reference source not found."),
        ("xref_error", "Cross-references", "A cross-reference that shows an error", FIX, "Error! Bookmark not defined."),
        ("xref_stale", "Cross-references", "A cross-reference that shows an old number", FIX, "Figure 3 for Figure 4"),
        ("xref_mismatch", "Cross-references", "A cross-reference whose words name another kind than its target", CHECK, "Table 2 to a figure"),
        ("xref_typed", "Cross-references", "A reference typed by hand, not linked", CHECK, "see Section 2.3"),
        # 4.345.0 (RF-1): ranges and lists (xrefrange.py)
        ("xref_range_ends", "Cross-references", "A range or list that runs backwards, mixes kinds or names a number that is not there", FIX, "Tables 2-6 through 2-1"),
        ("xref_range", "Cross-references", "A range or list with a number typed by hand, not linked", CHECK, "Tables 2-1 through 2-6"),
        ("xref_range_word", "Cross-references", "A range or list worded another way than Rules says", CHECK, "Tables 2-1 to 2-6"),
        *((i, "Field codes", finds, level, ex) for i, finds, level, ex in FC.RULES))]      # 4.346.0 (RF-5): fieldcheck.py


RULE = {r["id"]: r for r in rules()}


def rule_on(rid, level="full", sheet=None):
    """GS1 (4.265.0): whether a rule runs at this level with this sheet (as review's own test), for checks run beside it."""
    g = RULE[rid]["group"]
    groups = set(LEVELS.get(level, LEVELS["full"])[1])
    return rid not in set((sheet or {}).get("off") or []) and (g in groups or f"{g}:{rid}" in groups)


def _f(out, rid, p, start, end, fix, why="", level=None, hit=None, section=""):
    r = RULE[rid]
    text = p["text"]
    h = text[start:end] if hit is None else hit
    out.append({"key": f"{rid}|{p['i']}|{start}|{h}", "rule": rid, "title": r["finds"], "group": r["group"],
                "level": level or r["level"], "para": p["i"], "start": start, "end": end, "hit": h, "fix": fix,
                "sentence": _sentence_at(text, start), "section": section, "why": why})


def _word_re(phrase):
    return re.compile(r"(?<![\w-])" + r"[\s-]+".join(re.escape(w) for w in phrase.split()) + r"(?![\w-])", re.I)


def _matches_case(src, new):
    if src.isupper():
        return new.upper()
    if src[:1].isupper():
        return new[:1].upper() + new[1:]
    return new


# ------------------------------------------------------------------ the review
def review(source, level="full", sheet=None, refs=None, path=None):
    """Findings for one draft. source: a .docx path or (paragraphs, leftovers) from read(). sheet: the effort's style sheet
    {"terms": {written: right}, "off": [rule ids], "skips": [keys]}. refs: {"dictionaries": set of words, "acronyms":
    {term: definition}, "banned": [items], "other_names": [names of other efforts], "customer_terms": {word: theirs},
    "standard": the effort's standard (caption labels for cross-references)}. path: the .docx when source is read()'s (cross-
    references need the file)."""
    paras, left = read(source) if isinstance(source, str) else source
    sheet, refs = sheet or {}, refs or {}
    groups = set(LEVELS.get(level, LEVELS["full"])[1])
    off, skips = set(sheet.get("off") or []), set(sheet.get("skips") or [])
    vals = sheet.get("values") or {}                    # RU1 (4.243.0): the writing rules' values (ruleset)
    most = int(vals.get("long_sentence") or SENTENCE_MAX)
    pct_way = vals.get("percent") or ""

    def on(rid):
        g = RULE[rid]["group"]
        return rid not in off and (g in groups or f"{g}:{rid}" in groups or (level == "last" and f"Mechanics:{rid}" in groups))

    out = []
    words = word_list()
    extra = {w.lower() for w in (refs.get("dictionaries") or set())} | {t.lower() for t in (refs.get("acronyms") or {})}
    body = [p for p in paras if p["text"].strip()]
    alltext = "\n".join(p["text"] for p in body)
    low_all = alltext.lower()
    freq = {}
    for w in _WORD.findall(alltext):
        freq[w.lower()] = freq.get(w.lower(), 0) + 1
    section = ""
    blank_run = 0
    acr = refs.get("acronyms") or {}
    acr_upper = {t.upper(): t for t in acr if t.upper() != t}
    defined = {}
    variant_seen = {}
    for a, b in VARIANTS:
        variant_seen[(a, b)] = (len(_word_re(a).findall(alltext)), len(_word_re(b).findall(alltext)))
    terms = [(_word_re(k), v) for k, v in (sheet.get("terms") or {}).items() if k and v and k.lower() != v.lower()]
    own = {k.casefold() for k in (sheet.get("terms") or {})}
    for right, wrongs in refs.get("global_terms") or []:               # 4.248.0: the Global Wall of Truth; the effort's own wins
        for w in wrongs:
            if not w or w == right or w.casefold() in own:
                continue
            if w.casefold() == right.casefold():                       # only capitals apart: matched as written
                terms.append((re.compile(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])"), right, "The Global Wall of Truth: incorrect letter case."))
            else:
                terms.append((_word_re(w), right, "The Global Wall of Truth."))
    extra |= {w.lower() for w in (sheet.get("words") or [])}
    gov_cap = len(re.findall(r"\bGovernment\b", alltext))
    running = "\n".join(p["text"] for p in body if not p["table"])
    n_sign, n_word = len(re.findall(r"\d\s?%", running)), len(re.findall(r"\d\s+percent\b", running, re.I))
    pct_minor = "" if not (n_sign and n_word) else ("percent" if n_sign >= n_word else "%")
    if pct_way in ("%", "percent"):                      # RU1: the way chosen on Rules stays; the other is flagged
        pct_minor = ("percent" if n_word else "") if pct_way == "%" else ("%" if n_sign else "")
    banned = [(it, __import__("banned").pattern(it["Phrase"])) for it in (refs.get("banned") or []) if it.get("Phrase")]
    others = [n for n in (refs.get("other_names") or []) if len(n) >= 4]
    sec_of = {}
    for p in paras:
        t = p["text"]
        if not t.strip():
            blank_run += 1
            if blank_run == 2 and on("blank_paras"):
                _f(out, "blank_paras", p, 0, 0, "Use spacing before and after instead", "Spacing belongs to the style.", hit="")
            continue
        blank_run = 0
        if p["heading"]:
            section = t.strip()
        sec = section
        sec_of[p["i"]] = sec
        # mechanics
        if on("doubled"):
            for m in re.finditer(r"\b(\w+)(\s+)(\1)\b", t, re.I):
                if m.group(1).lower() not in ("had", "that", "is") and not m.group(1).isdigit():
                    _f(out, "doubled", p, m.start(), m.end(), m.group(1), "Mechanics.", section=sec)
        if on("spaces"):
            for m in re.finditer(r"(?<=\S)  +(?=\S)", t):
                _f(out, "spaces", p, m.start(), m.end(), " ", "One space between words.", section=sec)
        if on("space_punct"):
            for m in re.finditer(r"(?<=\w)\s+([,.;:])(?=\s|$)(?!\s\.)", t):
                _f(out, "space_punct", p, m.start(), m.end(), m.group(1), "No space before punctuation.", section=sec)
        if on("unmatched") and _unmatched(t, p.get("gaps") or ()):
            _f(out, "unmatched", p, 0, min(len(t), 40), "Close it", "A parenthesis or quote opens and does not close.", hit=t[:40])
        # range_dash: every number range, not only years (4.262.0, TE5): techlater.numbers
        if on("spelling") and not p["heading"]:
            for m in _WORD.finditer(t):
                w = m.group(0)
                if len(w) < 4 or w.isupper() or w[0].isupper() or freq.get(w.lower(), 0) >= 3:
                    continue
                if any(m.start() < g < m.end() for g in p.get("gaps") or ()):     # 4.356.0 (E15): two lines, not one word
                    continue
                if not _known(w, words, extra):
                    _f(out, "spelling", p, m.start(), m.end(), "Check the spelling, or add it to a dictionary",
                       "Not in the word list or the Global dictionaries.", section=sec)
        # consistency
        if on("variants"):
            for (a, b), (na, nb) in variant_seen.items():
                if na and nb:
                    minor, major = (b, a) if na >= nb else (a, b)
                    for m in _word_re(minor).finditer(t):
                        _f(out, "variants", p, m.start(), m.end(), _matches_case(m.group(0), major),
                           f"The draft writes both; {major} is used more (or set in the style sheet).", section=sec)
        if on("variants"):                               # the effort's style sheet: the written form is always flagged
            for rx, right, *why in terms:
                for m in rx.finditer(t):
                    if m.group(0) == right:
                        continue
                    fix = right if why else _matches_case(m.group(0), right)
                    _f(out, "variants", p, m.start(), m.end(), fix, why[0] if why else "The effort's style sheet.", section=sec)
        if on("hyphen_forms"):
            for m in re.finditer(r"\b([a-z]{2,})-([a-z]{2,})\b", t):
                closed = m.group(1) + m.group(2)
                if re.search(r"\b" + closed + r"\b", low_all) and m.group(0).lower() not in ("e-mail", "on-line", "start-up"):
                    _f(out, "hyphen_forms", p, m.start(), m.end(), closed, "The draft also writes it closed.", section=sec)
        if on("government") and gov_cap:
            for m in re.finditer(r"\b[Tt]he government\b", t):       # 4.374.0 (D97): at the start of a sentence too
                _f(out, "government", p, m.start() + 4, m.end(), "Government", "Capitalized elsewhere for the customer.", section=sec)
        if on("unit_space"):
            for m in re.finditer(r"\b(?!(?:\d0|[12]\d\d0)s\b)(\d+(?:\.\d+)?)(" + UNITS + r")\b", t):   # 4.341.0: not the 1990s or the '90s
                _f(out, "unit_space", p, m.start(), m.end(), f"{m.group(1)} {m.group(2)}", "A space between a number and its unit.", section=sec)
        # Chicago (with numbers one to nine spelled out)
        if on("numbers_small") and not p["table"] and not p["heading"]:
            for m in re.finditer(r"(?<![\w.,$/\u2013\u2014-])([1-9])(?![\w.,%/:'\"\u2019\u201d\u00b0\u2013\u2014-])(?!\s*(?:" + UNITS + r"|percent)\b)(?!\s*[%\u00b0])", t):
                before = t[max(0, m.start() - 12):m.start()]
                if re.search(r"(Figure|Table|Exhibit|Section|Volume|Appendix|Attachment|page|para|p\.|No\.|Rev|Phase|Step|Level|Tier|Option|CLIN|Item)\s*$", before, re.I):
                    continue
                if re.match(r"^\s*\d", t[m.end():m.end() + 3]) or re.search(r"\d\s*$", before):
                    continue
                if m.start() == 0 or re.search(r"[.!?]\s+$", before):
                    continue
                if __import__("techlater").big_in_sentence(_sentence_at(t, m.start())):   # 4.262.0: Chicago 9.7, one way
                    continue
                _f(out, "numbers_small", p, m.start(), m.end(), NUMBER_WORDS[int(m.group(1))], "One to nine spelled out in running text.", section=sec)
        if on("numbers_large") and not p["table"]:
            for m in _LARGE.finditer(t):
                if m.start() == 0 or re.search(r"[.!?]\s+$", t[:m.start()]) or _LARGE_IN.search(t[:m.start()]):
                    continue
                n = 100 * NUMBER_WORDS.index(m.group(1).lower()) if m.group(1) else TENS[m.group(2).lower()]
                _f(out, "numbers_large", p, m.start(), m.end(), str(n), "10 and up as numerals.", section=sec)
        if on("serial_comma"):
            for m in re.finditer(r"\b(\w+), (\w+(?: \w+)?) (and|or) (\w+)", t):
                if "," not in m.group(2):
                    i = m.start(3) - 1
                    _f(out, "serial_comma", p, m.start(2), m.start(3) - 1, m.group(2) + ",", "Chicago: a comma before and or or in a list of three or more.", section=sec)
        if on("percent") and not p["table"] and pct_minor:        # 4.229.0 (Q6): % is fine; only mixing is flagged
            rx = r"(\d+(?:\.\d+)?)\s?%" if pct_minor == "%" else r"(\d+(?:\.\d+)?)\s+percent\b"
            for m in re.finditer(rx, t, re.I):
                fix = f"{m.group(1)}%" if pct_minor == "percent" else f"{m.group(1)} percent"
                _f(out, "percent", p, m.start(), m.end(), fix, "The draft writes both % and percent; keep "
                   + (f"the way Rules says ({pct_way})" if pct_way in ("%", "percent") else "the way it uses more") + " (CMOS 9.20: % in technical copy).", section=sec)
        # plain language
        if not p["heading"] and not p["table"]:
            for a, b in TCV.lines(t, p.get("gaps"), sentences(t)):       # 4.356.0 (E15): a title page is set out in lines
                n = len(t[a:b].split())
                if n > most and on("long_sentence"):
                    _f(out, "long_sentence", p, a, b, "Split it", f"{n} words; the limit is {most}.", hit=t[a:b], section=sec)
            if on("short_last") and not p.get("list") and vals.get("line_chars"):    # RC5 (4.270.0): page-limited only
                import shortline as SL
                tail = SL.short(t, int(vals["line_chars"]))
                if tail:
                    a = len(t.rstrip()) - len(" ".join(tail))
                    _f(out, "short_last", p, max(0, a), len(t.rstrip()), "Tighten the paragraph",
                       f"About {vals['line_chars']} characters to a line: the last line holds only \u201c{' '.join(tail)}\u201d. "
                       "An estimate; Word decides the lines.", section=sec)
            if on("passive"):
                for m in passive_finds(t):
                    by = BY_WHOM.match(t, m.end())
                    if by and re.match(r"(?:\d|(?:the\s+)?(?:end|start|close)\b|" + "|".join(MONTHS) + r")", by.group(1), re.I):
                        by = None                              # by a date (by March 2027) says when, not who
                    _f(out, "passive", p, m.start(), m.end(), "Say who does it" + (f": {by.group(1)}" if by else ""),
                       "Plain language: active voice.", section=sec)
        for rid, table in (("wordy", WORDY), ("nominal", NOMINAL)):
            if on(rid):
                for phrase, better in table.items():
                    for m in _word_re(phrase).finditer(t):
                        _f(out, rid, p, m.start(), m.end(), _matches_case(m.group(0), better), "Plain language: fewer words.", section=sec)
        # customer language
        if on("customer_terms"):
            for word, theirs in {**CUSTOMER_TERMS, **(refs.get("customer_terms") or {})}.items():
                for m in _word_re(word).finditer(t):
                    _f(out, "customer_terms", p, m.start(), m.end(), theirs, "Use the customer's own word.", section=sec)
        if on("shall"):
            for m in re.finditer(r"\bshall\b", t):
                _f(out, "shall", p, m.start(), m.end(), "will", "shall is the customer's word for a requirement.", section=sec)
        # persuasion
        if on("claims"):
            for c in CLAIMS:
                for m in _word_re(c).finditer(t):
                    if not re.search(r"\d", _sentence_at(t, m.start())):
                        _f(out, "claims", p, m.start(), m.end(), "Say what is better, with a number", "A claim needs proof.", section=sec)
        if on("captions"):
            at = _caption_words(t, p.get("gaps") or (), p.get("style") or "")
            if at is not None and len(t[at:].split()) <= 4:
                _f(out, "captions", p, at, len(t), "Say what the reader gets from it", "An action caption states the benefit.", section=sec)
        # leftovers
        if on("placeholders"):
            for m in PLACEHOLDER.finditer(t):
                _f(out, "placeholders", p, m.start(), m.end(), "Fill it in", "A placeholder left in the draft.", section=sec)
        if on("stale"):
            for n in others:
                for m in re.finditer(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", t):
                    _f(out, "stale", p, m.start(), m.end(), "This effort's name", f"{n} is another effort on this PC.", section=sec)
        # acronyms (read the acronym list; decisions stay in Acronyms)
        if on("acr_case"):
            for m in re.finditer(r"\b[A-Z][A-Z0-9&]{1,9}\b", t):
                right = acr_upper.get(m.group(0))
                if right and right != m.group(0):
                    _f(out, "acr_case", p, m.start(), m.end(), right, "The acronym list writes it this way.", section=sec)
        if on("acr_twice"):
            for m in re.finditer(r"\(([A-Z][A-Za-z0-9&]{1,9})\)", t):
                k = m.group(1)
                if k in defined:
                    _f(out, "acr_twice", p, m.start(), m.end(), "", f"Spelled out before, in {defined[k]}.", section=sec)
                else:
                    defined[k] = sec or "the draft"
        if on("banned"):
            for it, rx in banned:
                for m in rx.finditer(t):
                    lvl = FIX if it.get("Level") == "Banned" else CHECK
                    _f(out, "banned", p, m.start(), m.end(), it.get("Use instead") or "Rewrite", it.get("Why") or "On the team's banned list.",
                       level=lvl, section=sec)
    _caps_and_keep(out, paras, sheet, acr, words, on, sec_of)
    xpath = source if isinstance(source, str) else path
    if xpath and "Cross-references" in groups:            # 4.253.0 (XR1 to XR3): every reference, fine ones as OK
        import xrefreview as XR
        try:
            out += [f for f in XR.findings(xpath, refs.get("standard"), vals.get("xref_range_word") or XR.XG.THROUGH, on) if f["rule"] == "xref_ok" or on(f["rule"])]
        except Exception:  # noqa: BLE001  (a file the field reader refuses: the rest of the review stands)
            import diag
            diag.swallowed()
    if xpath and "Field codes" in groups:                       # 4.346.0 (RF-5): reports only
        try:
            out += FC.findings(xpath, on)
        except Exception:  # noqa: BLE001  (as above)
            import diag
            diag.swallowed()
    import techvoice as TV                                     # 4.267.0 (V1): person, tense and promises
    TV.review(paras, sheet, refs, on, lambda rid, p, a, b, fix, why, sec: _f(out, rid, p, a, b, fix, why, section=sec))
    if on("names"):
        _names(out, paras, sheet, refs, acr, sec_of, xpath)
    if on("file_left") and any(left.values()) and paras:
        what = ", ".join(f"{n} {k}" for k, n in (("tracked changes", left["tracked"]), ("comments", left["comments"]),
                                                   ("hidden text runs", left["hidden"])) if n)
        _f(out, "file_left", paras[0], 0, 0, "Accept or remove them before the copy goes out", what + " still in the file.", hit="")
    return [f for f in _no_overlap(TCV.without(out, paras)) if f["key"] not in skips]


def _names(out, paras, sheet, refs, acr, sec_of, path):
    """4.382.0 (NC-1): people's names, against the effort's own lists (refs "people") and against each other."""
    import namecheck as NC
    import techsheet as TS
    try:
        paras = list(paras) + (part_paras(path) if str(path or "").lower().endswith(".docx") else [])
    except Exception:  # noqa: BLE001  a header that can't be read: the text is still checked
        import diag
        diag.swallowed()
    by = {p["i"]: p for p in paras}
    proper = TS.proper_nouns({"terms": sheet.get("terms") or {}, "proper": sheet.get("proper") or []}, acr)
    for x in NC.places(paras, refs.get("people") or [], [r["name"] for r in sheet.get("names_right") or []], proper):
        p = by[x["para"]]
        _f(out, "names", p, x["start"], x["end"], NC.pick(x["choices"]) if x["choices"] else x["fix"], x["why"], section=p.get("where") or sec_of.get(x["para"], ""))
        out[-1].update({k: v for k, v in (("choices", x["choices"]), ("part", p.get("part"))) if v})


def _caps_and_keep(out, paras, sheet, acr, words, on, sec_of):
    """4.229.0 (TE3): capitals, and one Check per Keep Together group (Word joins them)."""
    import techcaps as TC
    import techsheet as TS
    by = {p["i"]: p for p in paras}
    if on("capitals"):
        proper = TS.proper_nouns({"terms": sheet.get("terms") or {}, "proper": sheet.get("proper") or []}, acr)
        for i, a, b, w, part in TC.capitals(paras, proper, acr, words):
            _f(out, "capitals", by[i], a, b, w[0].lower() + w[1:],
               ("A numbered part keeps its capital only with its number (Section L.4); here it is lower case. " if part else "") +
               "Chicago 8.1: lower case unless a proper noun. A name? Add it to the style sheet as a proper noun.", section=sec_of.get(i, ""))
    if on("capitals") and (sheet.get("values") or {}).get("numbered_parts") == "Lower case":   # RU1: Rules says lower case
        for p in paras:
            if p.get("heading") or p.get("table"):
                continue
            for m in NUMBERED_PART.finditer(p["text"]):
                pre = p["text"][:m.start()].rstrip()
                if pre and pre[-1] not in ".!?:":
                    _f(out, "capitals", p, m.start(1), m.end(1), m.group(1).lower(),
                       "Rules: a numbered part is lower case with its number (CMOS 8.180).", section=sec_of.get(p["i"], ""))
    if on("keep_together"):
        keeps = list(sheet.get("keep") or []) + [{"text": t, "kind": "Acronym"} for t in TS.acronym_keeps(acr)]
        for g, places in TC.keep_places([p for p in paras if not p.get("table")], keeps).items():
            i, a, b, span = places[0]
            _f(out, "keep_together", by[i], a, b, "Keep Together in Word (Stationkeeper Macros, Technical Edit)",
               f"{g}: {len(places)} place{_pl(len(places))} with a plain space. Word's Keep Together lists them; tick and Join.",
               section=sec_of.get(i, ""))
    import techlater as TLG                                    # 4.262.0 to 4.264.0 (TE5 to TE7): the later groups
    TLG.review(paras, sheet, acr, on, lambda rid, i, a, b, fix, why, level=None, hit=None:
               _f(out, rid, by[i], a, b, fix, why, level=level, hit=hit, section=sec_of.get(i, "")))


# a finding covered by a stronger one on the same words is left out (a placeholder is not also a banned phrase)
STRONGER = {"hyphen_forms": ("prefix_closed", "ly_hyphen", "compound_mod"), "banned": ("placeholders", "stale"), "claims": ("banned", "placeholders"), "spelling": ("placeholders", "stale", "acr_case"),
            "passive": (), "acr_case": ("acr_twice",), "voice_weak": ("banned",),
            "capitals": ("names",)}


def _no_overlap(out):
    by = {}
    for f in out:
        by.setdefault(f["para"], []).append(f)
    keep = []
    for f in out:
        over = [g for g in by[f["para"]] if g is not f and g["rule"] in STRONGER.get(f["rule"], ())
                and g["start"] < f["end"] and f["start"] < g["end"]]
        if not over:
            keep.append(f)
    return keep


# ------------------------------------------------------------------ readability
def _syllables(w):
    w = w.lower()
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups) - (1 if w.endswith("e") and len(groups) > 1 else 0)
    return max(1, n)


def grade(text):
    """Flesch-Kincaid grade level of a passage (0 when it has no sentences)."""
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    ws = _WORD.findall(text)
    if not sents or not ws:
        return 0.0
    return round(0.39 * len(ws) / len(sents) + 11.8 * sum(_syllables(w) for w in ws) / len(ws) - 15.59, 1)


def section_stats(paras):
    """[{section, words, sentences, per_sentence, grade, passive_share}] per section (the heading above), running text only."""
    out, cur, buf = [], "", []

    def close():
        text = " ".join(buf)
        if text.strip():
            sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
            ws = _WORD.findall(text)
            out.append({"section": cur or "(before the first heading)", "words": len(ws), "sentences": len(sents),
                        "per_sentence": round(len(ws) / max(1, len(sents)), 1), "grade": grade(text),
                        "passive_share": round(sum(1 for s in sents if passive_finds(s)) / max(1, len(sents)), 2)})
    for p in paras:
        if p["heading"] and p["text"].strip():
            close(); cur, buf = p["text"].strip(), []
        elif not p["table"]:
            buf.append(p["text"])
    close()
    return out
