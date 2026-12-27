"""Shapes of term the reading passed over, and capitals that are only words (4.356.0; open item D57 of the pressure test).

read(text, m) -> ([(term, its kind, span)], [span]): Isp, Ka-band, IPv6 and p.m., and TT-C (letters, a hyphen, one
letter); the spans are held, so the p of p.m. is no unit and the TT of TT-C no term of its own.
part_of_number(term): STD of NASA-STD-5009 says what kind of document it is; it is not a term by itself there.
EMPHASIS: words written in capitals to stress them (the vendor MUST respond).
draft(text, listed, skipped) -> [(term, start, end)]: these and the mixed-case terms (DoD, ConMon) for our own drafts, whose
check reads capitals only. stands_alone(term, texts): COTS is a term although "cots" is a word: it stands in running text,
and the draft never writes it in small letters. Rules only (No AI); standard library only; nothing leaves the PC."""
import re

import mixedcase as MXC

NAMED = re.compile(r"(?<![\w-])(Isp|K[au]-[Bb]and|[A-Z]{2,4}[a-rt-z][0-9]{1,2})(?!\w)(?!-[A-Z0-9])")
CLOCK = re.compile(r"(?<![\w.])([ap]\.m\.)(?!\w)|(?<=\d)([ap]\.m\.)(?!\w)")
TAIL = re.compile(r"(?<![\w/&.-])([A-Z]{2,6})-[A-Z](?![\w/&-])")
KIND_OF_DOC = frozenset(("STD", "HDBK", "SPEC", "DTL", "PRF"))
EMPHASIS = frozenset("""must shall will should not note notes important only never always the and each before after until unless required mandatory
optional""".split())
SIGNS = frozenset("warning caution attention".split())     # a scan still asks (SF9); our own draft's are words
MICRO = ("\u03bcm", "\u03bcs", "\u03bcV", "\u03bcA", "\u03bcW", "\u03bcF", "\u03bcg")      # as fold() writes them


def read(text, m):
    found, held = [], []
    for x in NAMED.finditer(text):
        found.append((x.group(1), "Acronym (Candidate)", x.span(1)))
    for x in CLOCK.finditer(text):
        g = 1 if x.group(1) else 2
        found.append((x.group(g), "Abbreviation (Candidate)", x.span(g))); held.append(x.span(g))
    for x in TAIL.finditer(text):
        if not (x.group(1).lower() in m["common_words"] or x.group(1) in m["include_db"] or x.group(0) in m["include_db"]):
            found.append((x.group(0), "Designator (Candidate)", x.span())); held.append(x.span())
    return found, held


def record(findings, text, loc, m, in_held, add):
    """Adds what read() finds here that no list knows; returns the spans to hold."""
    found, held = read(text, m)
    for tok, kind, span in found:
        if not (in_held(span) or tok in m["include_db"] or tok in m["exclude_db"] or tok.upper() in m["exclude_upper"]):
            add(findings, tok, kind, loc)
    return held


def part_of_number(term, span, codes):
    return term in KIND_OF_DOC and any(a <= span[0] and span[1] <= b for a, b in codes)


def draft(text, listed, skipped=()):
    out = [(x.group(1), *x.span(1)) for x in NAMED.finditer(text)]
    for rx in (MXC.MIXED, MXC.CAMEL):
        for x in rx.finditer(text):
            t = x.group(1)
            if not (t.isupper() or t.lower() in MXC.SLIPS or rx is MXC.CAMEL and MXC.camel_name(t) or any(a < x.end(1) and x.start(1) < b for _t, a, b in out)):
                out.append((t, *x.span(1)))
    return [r for r in out if r[0] not in listed and r[0] not in skipped]


def stands_alone(term, texts):
    if term.lower() in EMPHASIS | SIGNS or not term.isalpha():
        return False
    from app_gui import in_caps_run                       # the scan's own rule for a heading's capitals
    small = re.compile(r"(?<!\w)" + re.escape(term.lower()) + r"(?!\w)|(?<!\w)" + re.escape(term.capitalize()) + r"(?!\w)")
    word = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)")
    return not any(small.search(x) for x in texts) and any(not in_caps_run(x, *h.span()) for x in texts for h in word.finditer(x))
