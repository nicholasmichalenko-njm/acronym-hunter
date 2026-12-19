"""First use (FT-B, 4.233.0, his answer FT5 "Before and after, plus Change the fix"): a fix's words now and after,
and the edit that makes a changed fix. Plain text only; acrfix writes it into the draft's copy."""


def after(e):
    """FT-B (his answer FT5): the words around an edit as the fix leaves them."""
    c, a = e.get("context", ""), int(e.get("at", 0) or 0)
    return c[:a] + e.get("replace", "") + c[a + len(e.get("find", "")):]


def diff(before, now):
    """[("same"|"del"|"ins", text)]: the words kept, taken out and put in, from the common start and end."""
    p = 0
    while p < min(len(before), len(now)) and before[p] == now[p]:
        p += 1
    q = 0
    while q < min(len(before), len(now)) - p and before[len(before) - 1 - q] == now[len(now) - 1 - q]:
        q += 1
    while p > 0 and not before[p - 1].isspace():          # whole words: "KGS" becomes "Kestrel Ground Station (KGS)"
        p -= 1
    while q > 0 and not before[len(before) - q].isspace():
        q -= 1
    out = [("same", before[:p])] if p else []
    if before[p:len(before) - q]:
        out.append(("del", before[p:len(before) - q]))
    if now[p:len(now) - q]:
        out.append(("ins", now[p:len(now) - q]))
    if q:
        out.append(("same", before[len(before) - q:]))
    return out


def edit_from(e, typed):
    """FT-B: the edit that turns an edit's words into what he typed: the same place, its find widened to whole words of
    the draft (so Word finds it again), its replace what he typed there."""
    c = e.get("context", "")
    p = 0
    while p < min(len(c), len(typed)) and c[p] == typed[p]:
        p += 1
    q = 0
    while q < min(len(c), len(typed)) - p and c[len(c) - 1 - q] == typed[len(typed) - 1 - q]:
        q += 1
    a, b = p, len(c) - q
    while a > 0 and not c[a - 1].isspace():
        a -= 1
    while b < len(c) and not c[b].isspace():
        b += 1
    if a == b:                                       # nothing of the draft's own: take the word after (or before) it
        while b < len(c) and c[b].isspace():
            b += 1
        while b < len(c) and not c[b].isspace():
            b += 1
    lead, tail = a, len(c) - b
    return {"para": e.get("para"), "context": c, "at": a, "find": c[a:b], "replace": typed[lead:len(typed) - tail]}
