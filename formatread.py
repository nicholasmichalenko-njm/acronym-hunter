"""The customer's formatting sentences, read into parts (4.303.0, SF-1; claude/stationkeeper-shred-one-menu-direction.md):
what is set (a page limit, a font, margins), the value and its sense (at least, at most, exactly), what it applies to,
where (the whole proposal, a volume, a section), what it leaves out, and the sentence. subreq keeps the register these
feed. Rules only (No AI); standard library only; nothing leaves the PC.

find(sentence) -> [(kind, subject, value)]: the Page limit and Format rows one sentence sets
parts(row)     -> {"what", "value", "sense", "applies", "where", "scope", "except", "list", "sentence"}
say(parts)     -> "at least 11-point"
only(sentence) -> True when all the sentence does is set formatting (so it is no response instruction)"""
import re

TABLES, HEADERS, BANNED = "Font in tables and figures", "Font in headers and footers", "Fonts not allowed"
FOLDOUTS, RUNNING, NOT_COUNTED = "Foldouts", "Headers and footers", "Not counted in the page limit"
LINES_TABLES, BETWEEN = "Line spacing in tables and figures", "Space between paragraphs"
WHOLE = "Whole proposal"

FACES = r"Times New Roman|Arial Narrow|Arial|Calibri|Helvetica|Garamond|Cambria|Courier New|Courier|Verdana|Tahoma|Georgia|Century Schoolbook|Book Antiqua"
FACE = re.compile(rf"\b(?:{FACES})\b", re.I)
SIZE = re.compile(r"(?<![\d.])(\d{1,2}(?:\.5)?)\s*(?:-\s*)?(?:points?|pts?)\b(?!\s+of\b)", re.I)
NUMBERS = {w: n for n, w in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                                      "sixteen seventeen eighteen nineteen twenty".split(), 1)}
NUMBERS.update({w: n * 10 for n, w in enumerate("thirty forty fifty sixty seventy eighty ninety".split(), 3)})
_WORDS = "|".join(sorted(NUMBERS, key=len, reverse=True))
_NUM = rf"(?:(?:[a-z]+(?:-[a-z]+)?\s+)?\(?(\d{{1,3}})\)?|((?:{_WORDS})(?:-(?:{_WORDS}))?))"


def _number(m, *groups):
    """The number of a match, in digits or in words ('two', 'twenty-five')."""
    g = next((m.group(i) for i in groups if m.group(i)), "")
    return int(g) if g.isdigit() else sum(NUMBERS.get(x, 0) for x in g.lower().split("-"))


_LIMIT = (r"(?:not\s+(?:to\s+)?exceed|limited\s+to|limit\b[^.;]{0,40}?\s+to|maximum\s+of|no\s+(?:more|longer|greater)\s+than|"
          r"up\s+to|not\s+\w+\s+more\s+than|not\s+be\s+(?:more|longer|greater)\s+than)")
PAGES = re.compile(rf"\b{_LIMIT}\s+(?:a\s+(?:total|maximum)\s+of\s+)?{_NUM}\s*(?:-\s*)?(?:(?:single|double)[- ]sided\s+|total\s+|typed\s+)?pages?\b|"
                   r"\b(\d{1,3})[- ]page\s+(?:limit|maximum)\b|"
                   rf"\bpage\s+(?:limit|limitation|maximum)\s+(?:for|of|on)\s+(?P<whose>[^.;]{{2,60}}?)\s+(?:is|shall\s+be|will\s+be)\s+{_NUM}(?:\s+pages?)?\b|"
                   rf"\bpage\s+(?:limit|limitation|maximum)\s*(?:is|shall\s+be|:)\s*{_NUM}(?:\s+pages?)?\b|"
                   rf"\b(?:shall|must|will|may)\s+be\s+{_NUM}\s+pages?\s+(?:or\s+(?:less|fewer)|maximum)\b", re.I)
# a sentence about the work, not the response: its pages are the contractor's, not ours
_WORK = re.compile(r"\bthe\s+contractor\s+(?:shall|must|will)\s+(?!submit\b)", re.I)
_SECTION = re.compile(r"\b(?:sub)?(?:section|paragraph|tab|factor|appendix|annex)\s+[A-Z0-9]+(?:[.-]\d+)*(?:\([a-z0-9]+\))*(?![\w])", re.I)
_PROPOSAL = re.compile(r"^(?:(?:entire|total|complete|written|full|technical|cost|price|offeror'?s?|offer|vendor'?s?|quoter'?s?|our|their|all|its)\s+)*"
                       r"(?:proposals?|offers?|quotes?|quotations?|responses?|submissions?|submittals?|page\s+counts?|page\s+limits?|"
                       r"pages?|text|narratives?|documents?|totals?|offerors?|quoters?|vendors?|it|this|these|they|which|that)$", re.I)
_SUBJ = re.compile(r"^(?:.*[,;:]\s+)?(?:(?P<each>each|every)\s+|the\s+|all\s+|an?\s+|any\s+)?(?P<name>[\w][\w'’&/ -]{1,60}?)\s*,?\s+"
                   r"(?:shall|must|will|should|may|can|is|are|(?:be\s+)?limited|not\s+to)\b", re.I)
_OPENING = re.compile(r"^(?:in\s+(?:addition|total)|note|therefore|however|for\s+(?:this|the)\s+\w+)\b", re.I)

_TABLE_WORD = re.compile(r"\b(?:tables?|figures?|graphics?|captions?|footnotes?|charts?|illustrations?|exhibits?)\b", re.I)
_ALSO = re.compile(r"\bincluding\b[^,;]{0,40}\b(?:tables?|figures?|graphics?|captions?|charts?)\b", re.I)
_HF_WORD = re.compile(r"\b(?:headers?|footers?)\b", re.I)
_TYPE_WORD = re.compile(r"\b(?:fonts?|typefaces?|type|text|print|letter(?:ing|s)?|characters?|size|captions?|tables?|graphics?|figures?|headings?|"
                        r"headers?|footers?|point|pt)\b", re.I)
_CLAUSE = re.compile(r"\s*;\s*|\s*,?\s+(?=(?:except|but|while|whereas|however)\b)|(?<=\D)\.\s+|,\s+(?:and\s+)?(?=(?:text\s+(?:in|within)|tables?|figures?|"
                     r"graphics?|captions?|headers?|footers?)\b[^,;]*\b(?:shall|must|may|can|will|is|are)\b)|"
                     r"\s+and\s+(?=(?:text\s+(?:in|within)|tables?|figures?|graphics?|captions?)\b[^,;]*\b(?:shall|must|may|can|will)\b)", re.I)
_REFUSED = re.compile(r"\b(?:shall|must|may|can|will|is|are)\s+not\s+(?:be\s+)?(?:used|permitted|allowed|acceptable|accepted)\b|\bprohibited\b|"
                      r"\bunacceptable\b|\bnot\s+(?:permitted|allowed|acceptable)\b|\b(?:shall|must|may|do)\s+not\s+use\b", re.I)
_ODD_FACE = re.compile(r"\b(?:condensed|compressed|narrow|script|decorative|serif|sans[- ]serif)\s+(?:fonts?|type(?:faces?)?|text)\b", re.I)

_INCH = r"(?:[- ]?inch(?:es)?|\s?[\"\u201d\u2033]|\s?in\.?(?=\s))"
_MNUM = r"(one-half|one-quarter|three-quarters?|one|\d?\.\d+|\d)(?:\s+\(\d(?:\.\d+)?\))?"
MARGIN = re.compile(rf"\b{_MNUM}{_INCH}\s+(?:(?:top|bottom|left|right|side)[\w, ]{{0,40}}?\s+)?margins?\b|"
                    rf"\bmargins?\b[^.;]{{0,40}}?\s{_MNUM}{_INCH}(?=\W|$)", re.I)
_FRAC = {"one-half": "0.5", "one-quarter": "0.25", "three-quarter": "0.75", "three-quarters": "0.75", "one": "1"}
PAGESIZE = re.compile(r"\b8[.,]5\s*(?:[\"\u201d]\s*)?(?:x|by|×)\s*11\b|\bletter[- ]size\b|\bA4\b", re.I)
SPACING = re.compile(r"\b(single|double|1\.5)[- ]spaced\b|\b(single|double)\s+spacing\b", re.I)
PARA_SPACE = re.compile(r"\b(\d{1,2}(?:\.\d)?)[- ]?(?:points?|pts?)\b[^.;]{0,30}?\b(?:between|before|after)\s+(?:each\s+)?paragraphs?\b|"
                        r"\b(?:spac(?:e|ing)\s+between\s+paragraphs?|paragraph\s+spacing)\b[^.;]{0,40}?\b(\d{1,2}(?:\.\d)?)[- ]?(?:points?|pts?)\b", re.I)
_FOLD = re.compile(r"\bfold[- ]?outs?\b", re.I)
_FOLD_AS = re.compile(r"\bcount(?:s|ed)?\s+(?:as|for)\s+(?:\w+\s+\()?(\w+)\)?\s+pages?\b", re.I)
_RUN = re.compile(r"\b(?:in|on|within)\s+(?:the|each|every|a)\s+(?:(?:page|document)\s+)?(?:headers?|footers?)\b|"
                  r"\b(?:headers?|footers?)\b(?:\s+(?:and|or)\s+(?:headers?|footers?))?\s+(?:shall|must|will|should|may)\b|"
                  r"\bpages?\s+(?:shall|must|will|should)\s+(?:carry|bear|have|be\s+marked\s+with)\s+(?:an?\s+)?(?:headers?|footers?)\b|"
                  r"\bpages?\s+(?:shall|must|will|should)\s+be\s+(?:\w+ly\s+)?numbered\b", re.I)   # 4.312.0 (G6): each page carries a header
_UNCOUNTED = re.compile(r"^(?P<what>.{3,160}?)\s+(?:do(?:es)?|will|shall|are|is)\s+not\s+(?:be\s+)?(?:count(?:ed)?|included?)\s+(?:toward|against|in|within|as\s+part\s+of)s?\s+"
                        r"(?:the\s+|any\s+|this\s+)?(?:page|\d+[- ]page)|^(?P<what2>.{3,160}?)\s+(?:is|are)\s+(?:excluded|exempt)\s+from\s+(?:the\s+|any\s+|this\s+)?page\b", re.I)
_EXCEPT = re.compile(r"\b(?:excluding|not\s+including|exclusive\s+of|not\s+counting|except(?:\s+for|\s+that|\s+in)?|with\s+the\s+exception\s+of|other\s+than)\s+"
                     r"(?P<what>[^.;()]{3,160})", re.I)

AT_LEAST = re.compile(r"\b(?:at\s+least|minimum|no\s+(?:smaller|less|fewer)\s+than|not\s+(?:be\s+)?(?:smaller|less)\s+than|or\s+(?:larger|greater|more|higher))\b", re.I)
AT_MOST = re.compile(r"\b(?:at\s+most|not\s+(?:to\s+)?exceed|no\s+(?:larger|more|greater|longer)\s+than|not\s+(?:be\s+)?(?:larger|more|greater|longer)\s+than|"
                     r"maximum|limited\s+to|up\s+to|or\s+(?:smaller|less|fewer))\b", re.I)
_ANSWER = re.compile(r"\b(?:provide|submit|describe|discuss|address|explain|demonstrate|identify|propose|present|summarize|detail|deliver|furnish)\b", re.I)


def _clean(s):
    return " ".join((s or "").split())


def faces(text):
    """The font names a text names, each once, in its order."""
    out = []
    for m in FACE.finditer(text or ""):
        if m.group(0).casefold() not in [x.casefold() for x in out]:
            out.append(m.group(0))
    return out


def _one_of(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1] if names else ""


def _volume(text):
    import subreq as SR
    return SR.volume_key(text)


def _whose(text):
    """Whose pages these are, from the words before the limit: 'Volume I', 'Executive Summary', 'Section 3.2',
    'Staffing Plan (Volume II)' or 'Proposal'."""
    before = _clean(text)
    vol = _volume(before[-120:])
    sec = _SECTION.search(before)
    if sec:
        name = sec.group(0)
        return f"{name[0].upper()}{name[1:]}" + (f" ({vol})" if vol else "")
    m = _SUBJ.match(before + " shall ")
    name = _clean(m.group("name")) if m else ""
    of = re.search(r"\s+(?:of|in|for|to|under|within)\s+(?:the\s+)?(?:technical|management|cost|price|past performance)?\s*(?:volume|proposal|offer|response)\b.*$", name, re.I)
    if of:
        name = name[:of.start()]
    name = re.sub(r"\s+(?:of|for|to|in|with)$", "", name, flags=re.I)   # 4.312.0: "A resume of no more than" is the resume's
    if not name or _OPENING.match(name) or _PROPOSAL.match(name) or re.match(r"(?:the\s+)?volume\b", name, re.I) or re.search(r"\b(?:volumes?|proposals?)$", name, re.I):
        if m and m.group("each") and re.search(r"\bvolumes?$", name, re.I):
            return "Each volume"
        return vol or "Proposal"
    if len(name.split()) > 6 or re.search(r"\b(?:shall|must|will|be|not|submit|limit)\b", name, re.I):
        return vol or "Proposal"
    name = (m.group("each").capitalize() + " " + name) if m.group("each") else name[0].upper() + name[1:]
    return name + (f" ({vol})" if vol else "")


def _page_limits(s):
    out, at = [], 0
    if _WORK.search(s) or s.endswith("?"):                 # 4.312.0 (G2): a question asks about a limit; it sets none
        return out
    for m in PAGES.finditer(s):
        n = _number(m, *(i for i in range(1, PAGES.groups + 1) if i != PAGES.groupindex["whose"]))
        if not n:
            continue
        if m.group("whose"):
            who = _whose(m.group("whose"))
        else:
            before = re.sub(r"(?:^|(?<=[,;]))\s*(?:(?:,|;|and|while|but)\s+)+", " ", s[at:m.start()], flags=re.I).strip()
            if at and not re.search(r"[a-z]{3,} ", before, re.I):
                before = s[:m.start()]
            who = _whose(before)
            if who == "Proposal":                          # nothing named before the limit: the volume named anywhere
                aft = re.match(r"\s+(?:for|to)\s+((?:the|each|its|their)\s+)?([\w][\w' -]{2,50}?)(?=[,.;]|$|\s+(?:and|in|that|which|excluding)\b)", s[m.end():])
                who = _volume(before[-120:]) or (_whose((aft.group(1) or "") + aft.group(2)) if aft else "Proposal")
                if who == "Proposal":
                    who = _volume(s) or who
        if re.match(r"(?:tables?|figures?|graphics?|charts?)$", who, re.I):
            at = m.end()
            continue                                       # how long one table may run, not a limit on the response
        out.append(("Page limit", who, f"{n} page{'s' if n != 1 else ''}"))
        at = m.end()
    return out


def _fonts(s):
    if _REFUSED.search(s) and (FACE.search(s) or _ODD_FACE.search(s)) and not SIZE.search(s):
        names = faces(s) + [m.group(0) for m in _ODD_FACE.finditer(s)]
        return [("Format", BANNED, ", ".join(dict.fromkeys(names)))]
    out = []
    for c in _CLAUSE.split(s):
        if not c:
            continue
        size, face = SIZE.search(c), faces(c)
        if size and PARA_SPACE.search(c) and "font" not in c.lower() and not face:
            size = None                                    # the points are between paragraphs, not a type size
        if not (size or face) or not (_TYPE_WORD.search(c) or face):
            continue
        val = " ".join(x for x in ((size.group(1) + "-point") if size else "", _one_of(face)) if x)
        if size and sense(c, size.start()) == "at most":
            val = "no larger than " + val
        if _HF_WORD.search(c):
            subj = HEADERS
        elif _TABLE_WORD.search(c) and not _ALSO.search(c) and not re.match(r"\W*except\s+(?:for\s+)?[^,]*$", c):
            subj = TABLES
        else:
            subj = "Font"
        out.append(("Format", subj, val))
        if subj == "Font" and _ALSO.search(c):
            out.append(("Format", TABLES, val))
    return out


def base(subject):
    """A subject without its volume: 'Font (Volume II)' -> 'Font'."""
    return re.sub(r"\s*\((?:Volume|Vol) [^)]*\)$", "", subject or "")


def volume_in(subject):
    """The volume a subject is for: 'Font (Volume II)' -> 'Volume II'; "" for the whole proposal's."""
    m = re.search(r"\(((?:Volume|Vol) [^)]*)\)$", subject or "")
    return m.group(1) if m else ""


def find(sentence):
    """The page limits and formatting one sentence sets. 4.305.0 (SF-3): formatting set for one volume carries the volume
    in its subject ('Font (Volume II)'), so it is never read as the whole proposal's."""
    s = _clean(sentence)
    vol = _volume(s) if s else ""
    return [(k, f"{subj} ({vol})" if k == "Format" and vol and subj not in _WHOLE else subj, val) for k, subj, val in _find(s)]


_WHOLE = (NOT_COUNTED, FOLDOUTS, RUNNING, BANNED)     # these name what they are about; they set no value of a volume's


def _find(s):
    if not s:
        return []
    out = _page_limits(s)
    m = _UNCOUNTED.search(s)
    if m:
        what = re.split(r"\s+(?:is|are|shall|must|will|may)\b", _clean(m.group("what") or m.group("what2")))[0]
        what = re.sub(r"^(?:the|any|all)\s+", "", what, flags=re.I)
        out.append(("Format", NOT_COUNTED, what))
    out += _fonts(s)
    m = MARGIN.search(s)
    if m:
        n = (m.group(1) or m.group(2)).lower()
        out.append(("Format", "Margins", _FRAC.get(n, n) + "-inch margins"))
    fold = _FOLD.search(s)
    if fold:
        big = re.search(r"\b11\s*(?:[\"\u201d]\s*)?(?:x|by|×)\s*17\b", s, re.I)
        as_n = _FOLD_AS.search(s)
        bits = [x for x in ("11 x 17" if big else "",) if x]
        if as_n:
            n = _number(as_n, 1)
            if n:
                bits.append(f"each counts as {n} page{'s' if n != 1 else ''}")
        out.append(("Format", FOLDOUTS, "Not allowed" if _REFUSED.search(s) else ", ".join(bits) or "Allowed"))
    m = PAGESIZE.search(s)
    if m and not fold:
        out.append(("Format", "Page size", "8.5 x 11" if "8" in m.group(0) else m.group(0)))
    m = SPACING.search(s)
    if m:
        tables = re.search(r"\b(?:tables?|figures?|graphics?|charts?)\b", s, re.I) and (
            re.search(r"\b(?:may|can|allowed)\b", s, re.I) or re.match(r"\W*(?:(?:all\s+)?text\s+(?:in|within)\s+)?(?:the\s+|all\s+)?(?:tables?|figures?|graphics?|charts?)\b", s, re.I))
        out.append(("Format", LINES_TABLES if tables else "Line spacing", (m.group(1) or m.group(2)).lower() + "-spaced"))
    m = PARA_SPACE.search(s)
    if m:
        out.append(("Format", BETWEEN, next(g for g in m.groups() if g) + " points"))
    if _RUN.search(s) and not SIZE.search(s) and not FACE.search(s) and re.search(r"\b(?:shall|must|will|should|may)\b", s, re.I):
        out.append(("Format", RUNNING, s.rstrip(". ")[:160]))
    return out


# ------------------------------------------------------------------ the parts
def sense(text, at=None):
    """'at least', 'at most' or 'exactly', from the words nearest a value."""
    t = text or ""
    if at is not None:
        t = t[max(0, at - 60):at + 40]
    lo, hi = AT_LEAST.search(t), AT_MOST.search(t)
    if lo and hi:                                          # both said: the one closest before the value
        near = min(at if at is not None else len(t), 60)
        return "at least" if abs(near - lo.end()) <= abs(near - hi.end()) else "at most"
    return "at least" if lo else "at most" if hi else "exactly"


_APPLIES = {TABLES: "Tables and figures", HEADERS: "Headers and footers", LINES_TABLES: "Tables and figures",
            "Font": "Body text", "Line spacing": "Body text", BETWEEN: "Body text", "Margins": "Every page", "Page size": "Every page",
            FOLDOUTS: "Foldout pages", RUNNING: "Every page", BANNED: "All text", NOT_COUNTED: "The page limit"}


def parts(row):
    """One register row (kind, subject, value, sentence) as its parts. The value is the row's, so a person's edit shows."""
    kind, subj, val, s = row.get("kind", ""), row.get("subject", ""), str(row.get("value") or ""), _clean(row.get("sentence"))
    own = volume_in(subj) if kind == "Format" else ""
    subj = base(subj) if own else subj
    out = {"what": subj, "value": val, "sense": "", "applies": _APPLIES.get(subj, ""), "where": WHOLE, "scope": "proposal",
           "except": "", "list": faces(val), "sentence": s}
    m = _EXCEPT.search(s)
    if m and not SIZE.search(m.group("what")):
        out["except"] = _clean(m.group("what")).rstrip(" ,")
    if kind == "Page limit":
        out.update(what="Page limit", sense="at most", applies="Pages", list=[])
        if subj and subj.lower() != "proposal":
            out["where"], out["scope"] = subj, "volume" if is_volume(subj) else "section"
        return out
    number = re.search(r"\d+(?:\.\d+)?", val)
    if number and subj in ("Font", TABLES, HEADERS, "Margins", BETWEEN):
        clause = next((c for c in _CLAUSE.split(s) if c and (SIZE.search(c) if "Font" in subj else re.search(r"margin|paragraph", c, re.I))
                       and (number.group(0) in c or not out["value"])), s)
        at = clause.find(number.group(0))
        out["sense"] = "at most" if val.startswith("no larger than") else sense(clause, at if at >= 0 else None)
    elif subj == BANNED:
        out["sense"] = "never"
    elif val:
        out["sense"] = "exactly"
    vol = own or (_volume(s) if kind == "Format" else "")
    if vol:
        out["where"], out["scope"] = vol, "volume"
    return out


def is_volume(subject):
    """True for a page limit's subject that is a volume (not the proposal, and not a section, a plan or a resume)."""
    s = (subject or "").strip().lower()
    return bool(re.fullmatch(r"(?:each\s+volume|volume\s+\w+|[\w ]+\s+volume)", s))


def inside(subject):
    """True for a limit on part of a volume (a numbered section, each resume, a plan in Volume II): never a whole
    file's limit, so the macros and the totals leave it out."""
    s = subject or ""
    return bool(_SECTION.match(s) or re.search(r"\(Volume \w+\)$", s) or (s.lower().startswith("each ") and not is_volume(s)))


def say(p):
    """A part's value with its sense: 'at least 11-point', '1-inch margins'."""
    v = p.get("value", "")
    return v if p.get("sense") in ("", "exactly", "never") or v.lower().startswith(("no ", "at ")) else f"{p['sense']} {v}"


def words(sentence):
    """What a formatting sentence sets, for a line of the menu: 'Volume I, 25 pages; Margins, 1-inch margins'."""
    out = []
    for kind, subj, val in find(sentence):
        p = parts({"kind": kind, "subject": subj, "value": val, "sentence": sentence})
        out.append(f"Page limit, {val}" if subj == "Proposal" else f"{subj}, {say(p) if kind != 'Page limit' else val}")
    return "; ".join(out)


def only(sentence):
    """True when the sentence only sets formatting, so it is never something to write to. A sentence that also asks for
    an answer ("submit a Management Plan not to exceed 10 pages") is not."""
    s = _clean(sentence)
    return bool(s) and bool(find(s)) and not _ANSWER.search(s)
