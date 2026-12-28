"""The number a picture's version goes by (4.358.0, ID-2, call h; claude/stationkeeper-documents-hub-direction.md): the one in its
file's name when it has one ("Flow v3.png" is v3), so the app and the people who drew it say the same number. A version with
no number, or one not past the version before it, is one more than that version. Saved numbers do not change; this is only
what is shown. Standard library only (Graphics Review carries it)."""
import re

_NAME = re.compile(r"(?:^|[\s_\-.(\[])(?:v|ver|version|rev|revision)[\s_\-.]?(\d{1,3})(?![\d.]*\d)(?![A-Za-z])", re.I)


def in_name(name):
    """The version number in a file's name, or None. "v3.2" is none: it is not a whole number."""
    got = _NAME.findall(str(name or ""))
    return int(got[-1]) if got and int(got[-1]) else None


def numbers(p):
    """{saved number: shown number} of a picture's versions, deleted ones too, so a number never changes when one goes."""
    out, last = {}, 0
    for v in sorted(p["versions"], key=lambda v: v["n"]):
        said = in_name(v.get("name"))
        last = said if said and said > last else max(last + 1, v["n"] if not last else 0)
        out[v["n"]] = last
    return out


def no(p, n):
    return numbers(p).get(n, n)


def word(p, n):
    """ "v3" """
    return f"v{no(p, n)}"
