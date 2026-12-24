"""Quotation marks and apostrophes, one way (4.339.0, TW-1 of claude/stationkeeper-technical-editing-direction.md, "One
Technical Edit window in Word, and where every macro belongs"). Rules says Smart (Chicago 6.117) or Straight.

Smart curls double quotes, single quotes and apostrophes, one that starts a word included (the '90s, 'em). A mark for feet
or inches after a numeral is no quotation mark (12" pipe, 6'2"): it has its own row on Rules, straight marks or words (his
pick 2026-12-23 21:19 MT, "Set it on Rules"). Straight takes every curl out. Hidden words are never touched.
The Technical Edit window in Word reads the same rule the same way (Stationkeeper Macros, SKW_TeText: change both).

marks(text, way, hide, gaps) -> [(start, end, the right mark, why)], one for each wrong mark, in order. hide: [(start, end)]
of the hidden words; gaps: where a tab or a line break stands that the text leaves out (a mark after one opens).
measures(text, way, hide, gaps) -> [(start, end, the right words, why)], one for each measurement in feet or inches written another
way than Rules says (6'2" is one). Rules only (No AI); nothing leaves the PC."""
import re

SMART, STRAIGHT = "Smart", "Straight"
STRAIGHT_MARKS, WORDS = "Straight marks", "Words"            # the feet and inches row
LD, RD, LS, RS = "\u201c", "\u201d", "\u2018", "\u2019"
FEET, INCHES = "'" + RS + "\u2032", '"' + RD + "\u2033"        # straight, curly and prime
WHY = {SMART: "Chicago 6.117: smart quotation marks and apostrophes; feet and inches stay straight.",
       STRAIGHT: "Rules: straight quotation marks and apostrophes (ours)."}
SIZE_WHY = {STRAIGHT_MARKS: "Rules: feet and inches take straight marks (ours).", WORDS: "Rules: feet and inches are written ft and in (ours)."}
_OPENS = " \t\n\r\u00a0([{/-\u2013\u2014"                  # a mark after one of these, or at the start, opens
_ELIDED = re.compile(r"(?:\d\ds?|tis|twas|em|til|cause|round|bout|n)(?!\w)", re.I)      # what follows an apostrophe that starts a word
_AMOUNT = re.compile(r"(?:(?<![\w.,/\u00b0])|(?<=[\d\"'\u201d\u2019 ]x))(?:\d(?:[\d,]*\d)?(?:\.\d+)?(?:[ -]\d+/\d+)?|\d+/\d+)$")   # right before the mark
_NO_AMOUNT = re.compile(r"(?:1[5-9]|20)\d\d")                # a year: the mark after it closes a quotation
_CURLED = re.compile(LS + r"(?=\d\ds?(?!\w))")               # Word curls the '90s the wrong way


def _opening(text, i):
    before = text[i - 1:i]
    after = text[i + 1:i + 2]
    return (not before or before in _OPENS or before in "\"'" + LD + LS and _opening(text, i - 1)) and bool(after) and not after.isspace()


def _closes_later(text, i, mark, curl):
    """A closing mark of the same kind follows, before another opens (one after a numeral may be inches, so it is no proof)."""
    for j in range(i + 1, len(text)):
        if text[j] == curl:
            return True
        if text[j] == LD and mark == '"':
            return False
        if text[j] == mark:
            if _opening(text, j):
                return False
            if mark == '"' and not text[j - 1:j].isdigit() or mark == "'" and not text[j + 1:j + 2].isalnum():
                return True
    return False


def _amount(text, i):
    """The start of the number a mark at i measures, or None."""
    a = max(0, i - 24)
    m = _AMOUNT.search(text[a:i])
    if m is None or _NO_AMOUNT.fullmatch(m.group(0)) or text[max(0, a + m.start() - 2):a + m.start()].strip()[-1:] == "\u00b0":
        return None
    at = a + m.start()
    if at > 1 and text[at - 1] in FEET and text[at - 2].isdigit() and _amount(text, at - 1) is None:
        return None                                        # 45\u00b030'15" is an angle
    return at


def _walk(text):
    """([(start, end, the right mark)] for Smart, [where a mark for feet or inches stands])."""
    out, sizes, open_double, open_single = [], [], False, False
    for i, c in enumerate(text):
        if c == LD:
            open_double = True
        elif c == RD:
            if _amount(text, i) is not None and (not open_double or _closes_later(text, i, '"', RD)):
                sizes.append(i)
            else:
                open_double = False
        elif c == RS:
            if _amount(text, i) is not None and not text[i + 1:i + 2].isalpha() and not open_single:
                sizes.append(i)
            elif not text[i + 1:i + 2].isalnum():
                open_single = False
        elif c in FEET + INCHES and c not in "'\"":         # a prime
            if _amount(text, i) is not None:
                sizes.append(i)
        elif c == LS:
            if _CURLED.match(text, i):
                out.append((i, i + 1, RS))
            else:
                open_single = True
        elif c == '"':
            numeral = text[i - 1:i].isdigit()
            if _opening(text, i):
                out.append((i, i + 1, LD)); open_double = True
            elif numeral and (not open_double or _closes_later(text, i, '"', RD)) or text[i - 1:i] == "'" and text[i - 2:i - 1].isdigit() and not open_double:
                if _amount(text, i) is not None:
                    sizes.append(i)                        # inches
            else:
                out.append((i, i + 1, RD)); open_double = False
        elif c == "'":
            if text[i - 1:i].isdigit() and not text[i + 1:i + 2].isalpha() and not open_single:
                if _amount(text, i) is not None:
                    sizes.append(i)                        # feet
                continue                                   # or minutes
            if _opening(text, i):
                closes = _closes_later(text, i, "'", RS)
                starts = _ELIDED.match(text, i + 1)
                if starts and (starts.group(0)[0].isdigit() or not closes) or not closes:
                    out.append((i, i + 1, RS))
                else:
                    out.append((i, i + 1, LS)); open_single = True
            else:
                out.append((i, i + 1, RS))
                open_single = open_single and text[i + 1:i + 2].isalnum()
    return out, sizes


def _whole(text, gaps):
    """The text with a tab at each gap, and each place in it -> its place in text."""
    whole, cut = text, sorted(gaps, reverse=True)
    for g in cut:
        whole = whole[:g] + "\t" + whole[g:]
    return whole, [i for i in range(len(text) + 1) for _ in range(1 + cut.count(i))]


def sizes(text, gaps=()):
    """Where a mark for feet or inches stands."""
    if not any(c in text for c in FEET + INCHES):
        return []
    whole, back = _whole(text, gaps)
    return [back[i] for i in _walk(whole)[1]]


def measures(text, way=STRAIGHT_MARKS, hide=(), gaps=()):
    out, at = [], sizes(text, gaps)
    while at:
        i = at.pop(0)
        a, b, feet = _amount(text, i), i + 1, text[i] in FEET
        if a is None:
            continue
        parts = [(text[a:i], feet)]
        if feet and at and text[at[0]] in INCHES and re.fullmatch(r"[ -]?\d(?:[\d,]*\d)?(?:\.\d+)?(?:[ -]\d+/\d+)?|[ -]?\d+/\d+", text[b:at[0]]):
            parts.append((text[b:at[0]], False)); b = at.pop(0) + 1
        if way == WORDS:
            new = " ".join(n.lstrip(" -") + (" ft" if f else " in") for n, f in parts) + (" " if text[b:b + 1].isalnum() else "")
        else:
            new = "".join(n + ("'" if f else '"') for n, f in parts)
        if new != text[a:b] and not any(s < b and a < e for s, e in hide):
            out.append((a, b, new, SIZE_WHY[way]))
    return out


def marks(text, way=SMART, hide=(), gaps=()):
    if way == STRAIGHT:
        got = [(m.start(), m.end(), '"' if m.group(0) in LD + RD else "'") for m in re.finditer(f"[{LD}{RD}{LS}{RS}]", text)]
    elif '"' in text or "'" in text or LS in text:
        way = SMART
        whole, back = _whole(text, gaps)
        got = [(back[a], back[a] + 1, new) for a, _b, new in _walk(whole)[0]]
    else:
        return []
    return [(a, b, new, WHY[way]) for a, b, new in got if not any(s < b and a < e for s, e in hide)]
