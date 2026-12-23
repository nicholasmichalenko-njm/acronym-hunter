"""The ending of a counted word (4.309.0, the page audit's fix 11): "1 effort", "4 open tasks", never "effort(s)".
s(n) gives "" for one and "s" for any other number; s(n, "es") and s(n, "ies", "y") give the other endings.
Standard library only; nothing leaves the PC."""


def s(n, many="s", one=""):
    return one if str(n) in ("1", "1.0") else many
