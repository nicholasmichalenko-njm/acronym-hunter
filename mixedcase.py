"""4.210.0: mixed-case terms for the scan (Nicholas 2026-12-16: "the acronym scan missed (ConMon) each time I ran a draft").

Two shapes, from build_matcher: mixed_re (DoD, PhD, DoDAF, PoP) and camel_re (short capitalised pieces joined: ConMon,
DevSecOps, NetOps, or ending in capitals: FedRAMP). A mixed_re find that spells a common word is still a term (PoP, SoW, DoE, DoN, DoT, MoD, DoS); only a
slip of the keys (ThE, AnD) is not. A camel_re find that starts as a surname or brand does (McKay, DeVos, LaRue,
MacBook) is not. PowerPoint and JavaScript never match: a piece is two to four letters."""
import re

SLIPS = frozenset("""
the and for but not you are was has had his her its our can all one any she him who how why yes may new now out see two
use get own off too few did per via yet nor
""".split())
NAME_PIECES = frozenset("Mc Mac De Di Da Du Del La Le Lo Van Von Ten Ter St".split())
MIXED = re.compile(r'\b([A-Z][a-z]?[A-Z][A-Za-z]{0,2}[A-Z]|[A-Z][a-z][A-Z])\b')            # DoD, DoE, IoT, MoU, PhD, DoDAF
# 4.210.0: short capitalised pieces joined: ConMon, DevSecOps, FedRAMP (PowerPoint, JavaScript: a piece too long)
CAMEL = re.compile(r'(?<![\w-])((?:[A-Z][a-z]{1,3}){2,4}|(?:[A-Z][a-z]{1,3}){1,3}[A-Z]{2,6})(?![\w-])')
_FIRST = re.compile(r'[A-Z][a-z]*')


def camel_name(tok):
    """True when a joined capitalised word reads as a surname or a brand: McKay, DeVos, LaRue, MacBook."""
    m = _FIRST.match(tok)
    return bool(m) and m.group(0) in NAME_PIECES


def _known(tok, m):
    return tok in m['include_db'] or tok in m['exclude_db'] or tok.upper() in m['exclude_upper']


def finds(text, m, in_code=lambda span: False):
    """The mixed-case candidates in one passage, in order (each use, so counts and first use hold). A find inside a code
    or a held term (in_code: Eb/N0 holds N0, 4.208.0) is not one."""
    taken = set()
    for match in m['mixed_re'].finditer(text):
        tok = match.group(1)
        taken.add(match.span(1))
        if not (in_code(match.span(1)) or _known(tok, m) or tok.isupper() or tok.lower() in SLIPS):
            yield tok
    for match in m['camel_re'].finditer(text):
        tok = match.group(1)
        if not (match.span(1) in taken or in_code(match.span(1)) or _known(tok, m) or camel_name(tok)):   # DoDAF: one shape is enough
            yield tok


def prefixed_word(tok, prefixes, common):
    """Re-Do, Co-Op, Pre-Bid: a prefix before an ordinary word (redo, coop are words; bid is one). No-Op is a term:
    noop and op are not words (Nicholas 2026-12-16: "Didn't catch No-Op")."""
    first, _sep, rest = tok.partition("-")
    if first.lower() not in prefixes:
        return False
    return (first + rest).lower() in common or (len(rest) >= 3 and rest.lower() in common)   # Word's macro reads the same
