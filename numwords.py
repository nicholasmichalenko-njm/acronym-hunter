"""Numbers written in words (4.362.0, FE-1): "four", "twenty-five", "one hundred and forty-two" read as the number they
say, so 3 and three count alike. The word "one" alone is left out: it is rarely a count ("at one of the sites").

spelled(text) -> [(start, end, the number as digits)]
Standard library only; rules only (No AI); nothing leaves the PC."""
import re

_SMALL = {w: i for i, w in enumerate(("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
                                      "seventeen eighteen nineteen").split(), 1)}
_TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
_W = "(?:" + "|".join([*_TENS, *sorted(_SMALL, key=len, reverse=True), "hundred", "thousand"]) + ")"
_RUN = re.compile(rf"(?<![\w-]){_W}(?:(?:\s+and\s+|[\s-]+){_W})*(?![\w]|-\w)", re.I)
_ROUND = re.compile(r"\s+(?:million|billion|trillion|dozen)\b", re.I)


def _value(words):
    """The number the words say, or None when they do not say one ("five ten")."""
    total = part = 0
    last = ""
    for w in words:
        if w in _SMALL:
            if last in _SMALL or last in _TENS and _SMALL[w] > 9:
                return None
            part += _SMALL[w]
        elif w in _TENS:
            if last in _SMALL or last in _TENS:
                return None
            part += _TENS[w]
        elif w == "hundred":
            if not 0 < part < (10 if total else 100):      # fifteen hundred, but never two thousand fifteen hundred
                return None
            part *= 100
        else:
            if not part or total:
                return None
            total, part = part * 1000, 0
        last = w
    return total + part


def spelled(text):
    out = []
    for m in _RUN.finditer(text or ""):
        words = [w for w in re.split(r"[\s-]+", m.group(0).lower()) if w != "and"]
        n = _value(words)
        if n is None or words == ["one"] or _ROUND.match(text, m.end()):
            continue
        out.append((m.start(), m.end(), str(n)))
    return out
