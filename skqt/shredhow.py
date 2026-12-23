"""How to Submit and Key Date, suggested in Shred (4.312.0; UF-1, G6 of claude/stationkeeper-user-flows.md): a sentence
on how or when the proposal is handed in goes to the Submission Check or the calendar, never to the outline. The menu
says what it sets; taking it files the customer's rule with the piece as its source, or the date, and opens the next
piece. A date the app cannot read, or one that differs from a date already there, asks first (skqt/keypass.py). Rules
only; nothing leaves the PC."""
import howsubmit as HS

GOES = {"sub": "Submission Check", "date": "the calendar and Submission Check"}


def cat(page, it):
    """"sub", "date" or "": the suggestion waiting on the piece."""
    from . import typechips as TC
    if it is None or not TC.suggested(page, it):
        return ""
    c = ((getattr(page, "sg", None) or {}).get(it.get("id")) or {}).get("cat", "")
    return c if c in GOES else ""


def words(it, c):
    import suggestrules as SR
    return f"{SR.CAT_NAME[c]} ({HS.words(it.get('text', ''))})"


def _accepted(page, it):
    rec = (getattr(page, "sg", None) or {}).get(it.get("id"))
    if rec is not None:
        rec["state"] = "accepted"
        __import__("suggestrules").save_store(page.host.ws, page.sg)


def file(page, it):
    """The sentence's rules, confirmed as the customer's. Returns their keys."""
    import docversions as DV
    import subreq as SR
    from . import captureview as CV, makechecked as MC
    reg = SR.Register(DV.Library(page.host.ws.p("documents")).load())
    got = CV.file_rules(page.host, HS.to_file(it.get("text", ""), reg.rows(), it.get("id", "")), None, MC.source_of(page, it))
    if got:
        _accepted(page, it)
        page.mark_rows("submit", [it["id"]])
    return got


def take(page, it, go_on=True):
    """The suggestion taken. Returns what was filed; "ask" when the date's question is open; None when nothing was."""
    from . import comppass as CP
    c = cat(page, it)
    if c == "date":
        from . import keypass as KP
        due = HS.which_date(it.get("text", ""))
        if KP.start(page, only=due) != "ask":
            return None
        if (page._key_ask or {}).get("v") is None:
            return "ask"
        out = KP.take(page)
        if getattr(page, "_key_ask", None):                  # another date is there already: Replace or Keep, asked
            return "ask"
        if out:
            _accepted(page, it)
    elif c == "sub":
        out = file(page, it)
        if out:
            page.host.changed()
            CP.done(page, "On the Submission Check: " + HS.words(it.get("text", "")) + ".")
    else:
        return None
    if out and go_on:
        CP.go_next(page)
    return out or None
