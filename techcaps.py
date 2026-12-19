"""Capitals and keep together for Copy Review (4.229.0, TE3 of claude/stationkeeper-technical-editing-direction.md; his
answers of 2026-12-18: Q2 "Non-breaking spaces and capitals", Q5 "Capitalized when numbered").

capitals(paras, proper, acronyms, words): a capital mid-sentence on an ordinary word that is not a proper noun. The same
rule as Stationkeeper Macros' Fix Capitals (SKW_TechEdit.bas): a word of one capital and small letters, in running text
(not a heading, a table or a caption), not first in its sentence (or after a colon, a list mark or an enumerator
such as "(a)"), not "I", not beside
another capitalized word (a name; "of", "and", "the", "for" may sit between), not a proper noun or an acronym on the
lists, not a numbered part followed by its number or letter (Section L.4 keeps its capital; "the Section" does not), whose
lower case is in the word list, and not a word the draft capitalizes three times or more mid-sentence and never writes in
lower case (numbered-part words aside). Returns [(para, start, end, word, is_part)].

keep_places(paras, keeps): the places a line could break where it should not, by group, as Keep Together in Word lists
them: {group: [(para, start, end)]}. Copy Review shows one Check per group pointing to the macro; Word does the joining.
"""
import re

PARTS = {"section", "volume", "vol", "figure", "table", "attachment", "appendix", "exhibit", "chapter"}
SMALL = {"of", "and", "the", "for"}
LEAD = {"the", "a", "an", "this", "that", "these", "those", "our", "their", "its", "each", "every", "all", "any", "no", "we",
        "it", "in", "on", "for", "to", "with", "by", "as", "at", "if", "when"}
_TOKEN = re.compile(r"[A-Za-z][A-Za-z']*")
_CAPWORD = re.compile(r"[A-Z][a-z']+")
_LIST_MARK = re.compile(r"^\s*(\(?[0-9a-zA-Z]{1,3}[.)]|[\u2022\u25aa\u2013*-])\s*$")
_ENUM_END = re.compile(r"(^|\s)\(?[0-9a-z]{1,3}\)$")
_PART_FOLLOWS = re.compile(r"^\.?[ \u00a0]+([0-9]|[A-Z](?:[.\-0-9]|\b)|[IVX]+\b)")
_LEAD_TRIM = " \t\"'([\u201c\u2018\u00a0"

GROUPS = ("Numbers and units", "Initials", "Enumerators", "Ellipses", "Numbered parts", "Acronyms with a space or slash",
          "Document names", "Keep together list")
UNITS = ("kg|mg|g|lb|lbs|oz|km|cm|mm|nm|m|mi|ft|yd|kW|MW|GW|kWh|W|kV|mV|V|mA|Hz|kHz|MHz|GHz|THz|dB|dBm|dBi|°C|°F|ms|µs|ns|"
         "sec|min|hr|hrs|mL|Mbps|Gbps|kbps|bps|KB|MB|GB|TB|PB|psi|kPa|MPa|Pa|kN|lbf|kJ|MJ|J|%|percent|million|billion|trillion")
PATTERNS = (("Numbered parts", r"\b(?:Section|Volume|Vol\.|Figure|Table|Attachment|Appendix|Exhibit|Chapter) "
                               r"(?:[0-9](?:[\w.\-]*\w)?|[A-Z](?:[.\-][\w.\-]*\w)?\b|[IVX]+\b)"),
            ("Numbers and units", r"\d(?:[\d,.]*\d)? (?:" + "|".join(re.escape(u) for u in UNITS.split("|")) + r")(?=$|[^A-Za-z0-9])"),
            ("Initials", r"\b[A-Z]\.(?: [A-Z]\.)+"),
            ("Enumerators", r"\((?:[a-z]|[0-9]{1,2}|[ivx]{1,4})\) [^\s.,;:]+"),
            ("Ellipses", r"\. \. \."))
KEEP_GROUP = {"Document name": "Document names", "Acronym": "Acronyms with a space or slash", "Term": "Keep together list"}


def sentence_first(pre):
    """True when the text before a word ends a sentence, is empty, or is only a list mark."""
    pre = pre.rstrip(_LEAD_TRIM)
    if not pre:
        return True
    if pre[-1] in ".!?:\u2014":
        return True
    return bool(_LIST_MARK.match(pre) or _ENUM_END.search(pre))


def _is_cap(w):
    return len(w) >= 2 and bool(_CAPWORD.fullmatch(w))


def _gap(g):
    g = g.replace("\u00a0", " ").replace(" & ", " ")
    return g in (" ", "-")


def _running(p):
    st = (p.get("style") or "").lower()
    return not (p.get("heading") or p.get("table") or st.startswith(("caption", "toc", "title", "subtitle")) or st == "tableoffigures")


def capitals(paras, proper=None, acronyms=None, words=None):
    proper = {w.lower() for w in (proper or ())}
    acronyms = set(acronyms or ())
    words = words or set()
    low_use, cap_mid, cand = set(), {}, []
    for p in paras:
        t = p.get("text") or ""
        toks = list(_TOKEN.finditer(t))
        low_use.update(m.group(0).lower() for m in toks if m.group(0)[0].islower())
        if not _running(p):
            continue
        for i, m in enumerate(toks):
            w = m.group(0)
            if not _is_cap(w) or sentence_first(t[:m.start()]):
                continue
            part = w.lower() in PARTS
            if part and _PART_FOLLOWS.match(t[m.end():]):
                continue
            name = False
            if i > 0:
                pv = toks[i - 1]
                gp = t[pv.end():m.start()]
                if _gap(gp) and pv.group(0)[0].isupper():
                    if not (sentence_first(t[:pv.start()]) and pv.group(0).lower() in LEAD):
                        name = True
                if not name and i > 1 and pv.group(0).lower() in SMALL and _gap(gp):
                    p2 = toks[i - 2]
                    if p2.group(0)[0].isupper() and not sentence_first(t[:p2.start()]):
                        name = True
            if not name and i < len(toks) - 1:
                nx = toks[i + 1]
                gn = t[m.end():nx.start()]
                if _gap(gn) and nx.group(0)[0].isupper():
                    name = True
                if not name and i < len(toks) - 2 and nx.group(0).lower() in SMALL and _gap(gn) and toks[i + 2].group(0)[0].isupper():
                    name = True
            if name or w.lower() in proper or w in acronyms or w.lower() not in words:
                continue
            cand.append((p["i"], m.start(), m.end(), w, part))
            if not part:
                cap_mid[w.lower()] = cap_mid.get(w.lower(), 0) + 1
    return [c for c in cand if c[4] or cap_mid.get(c[3].lower(), 0) < 3 or c[3].lower() in low_use]


def keep_places(paras, keeps=()):
    """{group: [(para, start, end, text)]}: places with a plain space (or a slash with no no-width non-break after it) that
    should not break. keeps: [{"text", "kind"}] from the style sheet (and the acronyms with a space or slash)."""
    out = {g: [] for g in GROUPS}
    lists = [(KEEP_GROUP.get(k.get("kind"), "Keep together list"), k["text"]) for k in keeps or () if k.get("text")]
    for p in paras:
        t = p.get("text") or ""
        if (" " not in t and "/" not in t) or (p.get("style") or "").lower().startswith("toc"):
            continue
        claimed = set()

        def add(g, a, b):
            span = t[a:b]
            sp = {a + i for i, c in enumerate(span) if c == " "}
            sl = any(c == "/" and i < len(span) - 1 and span[i + 1] != "\u200d" for i, c in enumerate(span))
            if sp & claimed or not (sp or sl):
                return
            claimed.update(sp)
            out[g].append((p["i"], a, b, span))
        for kind in ("Document names", "Acronyms with a space or slash", "Keep together list"):
            for g, w in lists:
                if g == kind:
                    for m in re.finditer(r"(?<![A-Za-z0-9])" + re.escape(w) + r"(?![A-Za-z0-9])", t, re.I):
                        add(g, m.start(), m.end())
        for g, rx in PATTERNS:
            for m in re.finditer(rx, t):
                add(g, m.start(), m.end())
    return {g: v for g, v in out.items() if v}
