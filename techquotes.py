"""Quotation marks and apostrophes, one way (4.339.0, TW-1 of claude/stationkeeper-technical-editing-direction.md, "One
Technical Edit window in Word, and where every macro belongs"). Rules says Smart (Chicago 6.117) or Straight.

Smart curls double quotes, single quotes and apostrophes, one that starts a word included (the '90s, 'em). A mark for feet
or inches after a numeral stays straight (12" pipe, 6'2"). Straight takes every curl out. Hidden words are never touched.
The Technical Edit window in Word reads the same rule the same way (Stationkeeper Macros, SKW_TeText: change both).

marks(text, way, hide, gaps) -> [(start, end, the right mark, why)], one for each wrong mark, in order. hide: [(start, end)]
of the hidden words; gaps: where a tab or a line break stands that the text leaves out (a mark after one opens). Rules only (No AI); nothing leaves the PC."""
import re

SMART, STRAIGHT = "Smart", "Straight"
LD, RD, LS, RS = "\u201c", "\u201d", "\u2018", "\u2019"
WHY = {SMART: "Chicago 6.117: smart quotation marks and apostrophes; feet and inches stay straight.",
       STRAIGHT: "Rules: straight quotation marks and apostrophes (ours)."}
_OPENS = " \t\n\r\u00a0([{/-\u2013\u2014"                  # a mark after one of these, or at the start, opens
_ELIDED = re.compile(r"(?:\d\ds?|tis|twas|em|til|cause|round|bout|n)(?!\w)", re.I)      # what follows an apostrophe that starts a word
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
        if text[j] == mark:
            if _opening(text, j):
                return False
            if mark == '"' and not text[j - 1:j].isdigit() or mark == "'" and not text[j + 1:j + 2].isalnum():
                return True
    return False


def _smart(text):
    out, open_double, open_single = [], False, False
    for i, c in enumerate(text):
        if c in LD + RD:
            open_double = c == LD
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
                continue                                   # inches
            else:
                out.append((i, i + 1, RD)); open_double = False
        elif c == "'":
            if text[i - 1:i].isdigit() and not text[i + 1:i + 2].isalpha() and not open_single:
                continue                                   # feet, or minutes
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
    return out


def marks(text, way=SMART, hide=(), gaps=()):
    if way == STRAIGHT:
        got = [(m.start(), m.end(), '"' if m.group(0) in LD + RD else "'") for m in re.finditer(f"[{LD}{RD}{LS}{RS}]", text)]
    elif '"' in text or "'" in text or LS in text:
        way, whole, cut = SMART, text, sorted(gaps, reverse=True)
        for g in cut:
            whole = whole[:g] + "\t" + whole[g:]
        back = [i for i in range(len(text) + 1) for _ in range(1 + cut.count(i))]        # a place in whole -> its place in text
        got = [(back[a], back[a] + 1, new) for a, _b, new in _smart(whole)]
    else:
        return []
    return [(a, b, new, WHY[way]) for a, b, new in got if not any(s < b and a < e for s, e in hide)]
