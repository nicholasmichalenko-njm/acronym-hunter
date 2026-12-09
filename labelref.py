"""A letter that is only a label (4.168.2, LB1; Nicholas 2026-12-09 10:44 MT: "it found F but it was Appendix F in the
text"; card T16: "The reader leaves it out").

A capital letter, or a letter and a number (F, A-1, J-2, L.4.2), right after a label word (Appendix, Section, Table,
Figure, Attachment and the like, one or several: Sections L and M) names a part of the document. It is not a find in
that place, whether or not the letter is in the database; the same letter elsewhere (72 F) is found as before. The
label words are the ones the reader already has (app_gui._LABEL_WORDS, acrjoined._LABELS). Rules only (No AI)."""
import re

RULE = ("A letter, or a letter and a number, right after a label word (Appendix F, Section L, Table C, Figure A-1, "
        "Attachment J-2) is not a find in that place. The same letter anywhere else is still found.")
_TOKEN = r"[A-Z](?:[-.]?\d+(?:[-.]\d+)*)?(?![A-Za-z0-9&]|[-/.][A-Za-z])"
_MORE = re.compile(r"\s*(?:,\s*(?:and\s+|or\s+)?|\s(?:and|or|through|to)\s+|&\s*)(" + _TOKEN + ")")
MORE_WORDS = {"revision", "amendment", "addendum", "modification", "sheet", "drawing"}   # Revision B: labels the reader's lists lacked
_RE = None


def words():
    """The label words, from the reader's two lists."""
    import app_gui as A, acrjoined as J
    return set(A._LABEL_WORDS) | set(J._LABELS) | MORE_WORDS


def _pattern():
    global _RE
    if _RE is None:
        ws = sorted(words(), key=len, reverse=True)
        plural = [w + "s" for w in ws] + ["appendices", "annexes", "classes"]
        _RE = re.compile(r"(?<![A-Za-z])(?:" + "|".join(map(re.escape, plural + ws)) + r")[ \t ]+(" + _TOKEN + ")", re.I)
    return _RE


def spans(text):
    """[(start, end)] of each label letter in the text, in order."""
    out = []
    for m in _pattern().finditer(text or ""):
        out.append(m.span(1))
        at = m.end(1)
        while True:                                  # Sections L, M and C: each letter of the list
            more = _MORE.match(text, at)
            if not more:
                break
            out.append(more.span(1))
            at = more.end(1)
    return out
