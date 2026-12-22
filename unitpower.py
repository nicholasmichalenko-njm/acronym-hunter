"""Unit powers (UP-A of claude/stationkeeper-technical-editing-direction.md, "Unit powers written with a caret"; his words
2026-12-21 16:34 MT: "Also let's say I find in^3 but it should be in³. Can I find it, have it suggest the correct format
and flag it for correcrion later?"; his cards 16:42 to 16:44 MT: "After a unit only", "Superscript formatting", "Yes, the
unit with its power").

    the rule      in^3, m^2, ft^2, s^-1: a unit symbol, ^ and a whole number (a minus sign allowed), with no space. The
                  suggestion is the unit with its power raised (in³, s⁻¹). x^2 (no unit) and m^ 2 are left alone.
    raised runs   a Word run set Superscript right after a unit (in, then a raised 3) reads as in³, not in3.
    the scan      a unit with its power is one find (in³, ft², s⁻¹), with a meaning built from the unit's own (cubic
                  inch); in^3 is tied to in³ as its wrong form (acrwrong), flagged in our drafts and graphics.

Rules only (No AI); nothing leaves the PC; no Qt."""
import re

# The G9 unit symbols (techforms) and in, ft, yd, mi, lb, s, h, m (the direction page; m^2 is his own example)
UNITS = ("kg", "km", "cm", "mm", "m", "in", "ft", "yd", "mi", "lb", "s", "h", "ms", "Hz", "kHz", "MHz", "GHz", "THz", "dB",
         "dBm", "dBi", "dBW", "W", "kW", "V", "kV", "kWh", "Pa", "kPa", "MPa", "Mbps", "Gbps", "kbps")
NAMES = {"kg": "kilogram", "km": "kilometer", "cm": "centimeter", "mm": "millimeter", "m": "meter", "in": "inch", "ft": "foot",
         "yd": "yard", "mi": "mile", "lb": "pound", "s": "second", "h": "hour", "ms": "millisecond", "Hz": "hertz",
         "kHz": "kilohertz", "MHz": "megahertz", "GHz": "gigahertz", "THz": "terahertz", "dB": "decibel", "W": "watt",
         "kW": "kilowatt", "V": "volt", "kV": "kilovolt", "kWh": "kilowatt hour", "Pa": "pascal", "kPa": "kilopascal",
         "MPa": "megapascal"}
TIME = {"s", "h", "ms"}                                  # second squared, not square second
_U = "|".join(sorted(UNITS, key=len, reverse=True))
SUP = str.maketrans("0123456789-\u2212+", "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207b\u207b\u207a")
PLAIN = str.maketrans("\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207b\u207a", "0123456789-+")
_RAISED = "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079"
CARET = re.compile(r"(?<![A-Za-z_^])(" + _U + r")\^([-\u2212]?\d+)(?![\w^]|\.\d)")
RAISED = re.compile(r"(?<![A-Za-z_])(" + _U + r")(\u207b?[" + _RAISED + r"]+)(?![\w])")
_BEFORE = re.compile(r"(?<![A-Za-z_])(?:" + _U + r")$")
_NUMBER = re.compile(r"\d(?:[\d,.]*\d)?[ \u00a0]?$")


def raise_(s):
    """'3' -> '³', '-1' -> '⁻¹'."""
    return str(s).translate(SUP)


def right(term):
    """The raised form of a unit power written with a caret (in^3 -> in³), or None."""
    m = CARET.fullmatch(str(term or ""))
    return m.group(1) + raise_(m.group(2)) if m else None


def raised_run(before, text):
    """A Word run set Superscript, as it reads: raised when it is a power (digits, a minus sign) right after a unit. A raised
    1 stays as it is: after a unit it is a note mark (5 kg, then a raised 1), never a power."""
    if text and text != "1" and re.fullmatch(r"[-\u2212+]?\d+", text) and _BEFORE.search(before[-16:]):
        return raise_(text)
    return text


def parts(term):
    """(unit, power as a whole number) of in³ or in^3, else None."""
    t = str(term or "")
    m = CARET.fullmatch(t)
    if m:
        return m.group(1), int(m.group(2).replace("\u2212", "-"))
    m = RAISED.fullmatch(t)
    if m:
        return m.group(1), int(m.group(2).translate(PLAIN))
    return None


def meaning(term, known=""):
    """The meaning built from the unit's own: cubic inch, square meter, per second, second squared. known: the unit's
    meaning in the database when the unit has no name here."""
    got = parts(term)
    if not got:
        return ""
    unit, n = got
    name = NAMES.get(unit) or str(known or "").strip()
    if not name:
        return ""
    after = unit in TIME
    word = {2: "squared" if after else "square", 3: "cubed" if after else "cubic"}
    if n in word:
        return f"{name} {word[n]}" if after else f"{word[n]} {name}"
    if n == -1:
        return f"per {name}"
    if -n in word:
        return f"per {name} {word[-n]}" if after else f"per {word[-n]} {name}"
    return f"{name} to the power {n}"


def hold(text, loc, m, findings, held):
    """The read (acronym scan): each unit with its power, raised or with a caret, is one find, whole, with the number before
    it held too (5 ft^2 is not ft); returns held with their spans, inside which nothing else is found."""
    import app_gui as A
    out = []
    for rx in (RAISED, CARET):
        for mt in rx.finditer(text):
            a, b = mt.span()
            if mt.group(2) in ("\u00b9", "1") or any(x < b and a < y for x, y in held + out):   # kg, then a note mark 1
                continue
            term = mt.group(0)
            if term in m["include_db"]:
                A.record_included(findings, term, loc, m["include_db"])
            elif term in m["exclude_db"]:
                A.record_excluded(findings, term, loc, m["exclude_db"])
            else:
                A.record_candidate(findings, term, "Unit (Candidate)", loc)
            d = findings.get(term)
            if d is not None and not d.get("unit_meanings"):
                base = (m["include_db"].get(mt.group(1)) or {}).get("definitions") or [""]
                said = meaning(term, base[0])
                if said:
                    d["unit_meanings"] = [said]
            num = _NUMBER.search(text[:a])
            out.append((num.start() if num else a, b))
    return held + out
