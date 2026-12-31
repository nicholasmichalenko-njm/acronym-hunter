"""Copy Review's heading case (4.264.0, TE7 of the "Later groups" in claude/stationkeeper-technical-editing-direction.md;
called by techlater.review). His card of 2026-12-20 15:02 MT, "Title case 1-3, sentence below": each heading level is a
value on Rules (Heading 1 to 3 title case, Heading 4 and lower sentence case), one case per level (Chicago 2.65).

Title case, Chicago 18th (8.159 to 8.162): the first and last words, and a word after a colon, are capitalized; articles
(a, an, the), the conjunctions and, but, for, or, nor, and prepositions of four letters or fewer (at, by, in, of, on, to,
up, as, via, per, from, into, onto, over, upon, with...) are lower case; a preposition of five letters or more is
capitalized (about, after, through); each part of a hyphenated compound is capitalized unless it is one of those small
words (Pre-Award, Follow-on). Sentence case: the first word and a word after a colon capitalized, the rest lower case.
Both keep acronyms, words with a capital inside or a numeral, proper nouns (the Style Sheet's, the acronym meanings', and
words the draft capitalizes in its running text mid-sentence), and numbered parts with their number (Section L.4).
A heading in capitals only is left (its style may set the capitals). Captions are not headings and are left out.

review(paras, sheet, acronyms, on, add) as techlater. Rules only; nothing leaves the PC."""
import re

FIX = "Fix"
LEVEL_KEYS = ("heading_case_1", "heading_case_2", "heading_case_3", "heading_case_4")
DEFAULTS = ("Title case", "Title case", "Title case", "Sentence case")
SMALL = {"a", "an", "the", "and", "but", "for", "or", "nor", "as", "at", "by", "in", "of", "off", "on", "to", "up", "via", "per",
         "from", "into", "onto", "over", "upon", "with", "down", "near", "past", "like", "than", "vs", "vs."}          # 4.378.0 (239): out is an adverb in what we write (Write It Out Here), so it takes a capital
PARTS = {"section", "volume", "vol", "figure", "table", "attachment", "appendix", "exhibit", "chapter", "part", "annex", "clin"}
NUMBERING = re.compile(r"^\s*(?:(?:[A-Z]\.)?\d+(?:\.\d+)*\.?|[A-Z]\.|[IVXLC]+\.|\(?[a-z0-9]{1,2}\))[ \t\u00a0]+")
TOKEN = re.compile(r"[A-Za-z][A-Za-z'’.]*(?:-[A-Za-z0-9][A-Za-z'’]*)*|[^A-Za-z]+")


def level_of(p):
    """1, 2, 3... for a heading paragraph (its style Heading N, or its outline level); 0 for a title or no level."""
    m = re.search(r"heading\s*(\d)", p.get("style") or "", re.I)
    if m:
        return int(m.group(1))
    if p.get("outline") is not None and (p.get("style") or "").lower() not in ("title", "subtitle"):
        return int(p["outline"]) + 1
    return 0


def _keep(word, proper):
    """A word kept as written: an acronym, a capital inside it, a numeral, or a proper noun."""
    core = re.sub(r"['’]s$", "", word.strip(".'’"))
    if any(c.isdigit() for c in core) or (len(core) > 1 and any(c.isupper() for c in core[1:])):
        return True
    return core.casefold() in proper and core[:1].isupper()


def _cap(w):
    return w[:1].upper() + w[1:]


def _title_word(w, first, last, proper):
    if "-" in w:                                               # each part of a compound (8.162)
        parts = w.split("-")
        return "-".join(p if _keep(p, proper) else (_cap(p) if (i == 0 and first) or p.lower() not in SMALL else p.lower())
                        for i, p in enumerate(parts))
    if _keep(w, proper):
        return w
    if not first and not last and w.lower() in SMALL:
        return w.lower()
    return _cap(w)


def _sentence_word(w, first, proper, prev):
    if _keep(w, proper):
        return w
    if first:
        return _cap(w)
    if prev.lower().strip(".") in PARTS and w[:1].isupper() and len(w) <= 3:
        return w                                               # Section L, Appendix B
    if w.lower() in PARTS and w[:1].isupper():
        return w                                               # a numbered part keeps its capital with its number (checked by caller)
    return "-".join(p if _keep(p, proper) else p.lower() for p in w.split("-"))


def cased(text, way, proper=frozenset()):
    """The heading's words in the case Rules says: "Title case" or "Sentence case"."""
    toks = TOKEN.findall(text)
    words = [i for i, t in enumerate(toks) if t[:1].isalpha()]
    out = list(toks)
    prev = ""
    after_colon = True
    for n, i in enumerate(words):
        w = toks[i]
        between = "".join(toks[words[n - 1] + 1:i]) if n else ""
        if n and re.search(r"[:?!]\s*$|[\u2014\u2013]\s*$", between):
            after_colon = True
        first, last = after_colon, n == len(words) - 1
        if way == "Title case":
            out[i] = _title_word(w, first, last, proper)
        else:
            nxt = toks[i + 1] if i + 1 < len(toks) else ""
            if w.lower() in PARTS and not re.match(r"\s+[A-Z0-9]", nxt + (toks[i + 2] if i + 2 < len(toks) else "")):
                out[i] = w if first else w.lower()                 # "the Section" lower; "Section L.4" kept
            else:
                out[i] = _sentence_word(w, first, proper, prev)
        prev = w
        after_colon = False
    return "".join(out)


def _proper(paras, sheet, acronyms):
    """Proper nouns the heading check leaves capitalized: the Style Sheet's and the acronym meanings' (techsheet), and
    words the draft's running text capitalizes mid-sentence and never writes in lower case."""
    import techsheet as TS
    got = {w.casefold() for w in TS.proper_nouns({"terms": (sheet or {}).get("terms") or {}, "proper": (sheet or {}).get("proper") or []},
                                                  acronyms or {})}
    caps, lower = set(), set()
    for p in paras:
        if p.get("heading") or p.get("table"):
            continue
        for m in re.finditer(r"(?<=[a-z,;]\s)([A-Z][a-z]+)\b|\b([a-z]+)\b", p["text"]):
            if m.group(1):
                caps.add(m.group(1).casefold())
            else:
                lower.add(m.group(2))
    return frozenset(got | (caps - lower))


def review(paras, sheet, acronyms, on, add):
    if not on("heading_case"):
        return
    values = (sheet or {}).get("values") or {}
    proper = None
    for p in paras:
        t = p["text"]
        lv = level_of(p) if p.get("heading") else 0
        if not lv or not t.strip() or t.isupper() or not re.search(r"[a-z]", t):
            continue
        way = values.get(LEVEL_KEYS[min(lv, 4) - 1]) or DEFAULTS[min(lv, 4) - 1]
        if way not in ("Title case", "Sentence case"):
            continue
        if proper is None:
            proper = _proper(paras, sheet, acronyms)
        m = NUMBERING.match(t)
        a = m.end() if m else 0
        body = t[a:].rstrip()
        want = cased(body, way, proper)
        if want != body:
            add("heading_case", p["i"], a, a + len(body), want,
                f"Rules: Heading {lv} in {way.lower()} (Chicago 2.65: one case for each heading level"
                + ("; title case by Chicago 8.159 to 8.162)." if way == "Title case" else ")."))
