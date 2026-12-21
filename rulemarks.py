"""What a rule affects and whether an effort has set it (RF1 of claude/stationkeeper-rules-direction.md, open item 213,
his card of 2026-12-20 16:35 MT, "Yes, macros flag on every run"). Read by ruleset (each rule's "affects" and "set"),
the Rules page's Show menus and the data the Word macros read. Rules only; nothing leaves the PC."""

FIXED, CHOICE, SWITCH = "fixed", "choice", "switch"          # as ruleset names them


def _show(v):
    if v is True:
        return "Yes"
    if v is False:
        return "No"
    return "" if v is None else str(v)


# RF1 (open item 213, his card of 2026-12-20 16:35 MT): what a rule affects, from how it is kept; a Show menu on Rules
COPY_REVIEW, WORD_MACROS, TEMPLATE, SUBMISSION, PEOPLE = ("Copy Review", "Word macros", "Styles and template",
                                                          "Submission Check", "Checklist for people")
AFFECTS = (COPY_REVIEW, WORD_MACROS, TEMPLATE, SUBMISSION, PEOPLE)
# Where a value set for one effort came from (a confirmed change, a customer exception): the Set for effort mark.
# Presets that follow from the effort (its type, page-limited) are the standards' own and carry no mark.
SET_SOURCES = ("This effort", "Customer")
SET_FOR_EFFORT = "Set for effort"


def affects(r):
    """The tools and outputs a rule reaches, in AFFECTS order: from its "kept" words (writing), and for the look rules
    from rulebook's kept (checked by the app or with Word: Submission Check; a checklist item: people) or, for a
    formatting value, the styles and template it is built into."""
    k = r.get("kept") or ""
    got = set()
    if "Copy Review" in k:
        got.add(COPY_REVIEW)
    if "Word:" in k:
        got.add(WORD_MACROS)
    if "Submission Check" in k or "Checked by the app" in k or "Checked with Word" in k:
        got.add(SUBMISSION)
    if "Checklist for people" in k:
        got.add(PEOPLE)
    if "template" in k.lower() or "styles" in k.lower() or r.get("preset"):     # a preset sets look values
        got.add(TEMPLATE)
    return [a for a in AFFECTS if a in got]


def is_set(r):
    """True when the effort's value departs from the standard rule (a confirmed change on Rules, Fit to, a switch for
    this effort, a fixed rule set aside as the customer asks)."""
    return r.get("source") in SET_SOURCES


def standard_text(r):
    """The standard value in words, as the confirm, the panel and the macros say it."""
    if r["kind"] == SWITCH:
        return "On" if r.get("std_on", r["on"]) else "Off"
    if r["kind"] == FIXED:
        return "Followed"
    return _show(r.get("std_value", r.get("value"))) or "not set"


def effort_text(r):
    """The value in force for the effort, in words."""
    if r["kind"] == SWITCH:
        return "On" if r["on"] else "Off"
    if r["kind"] == FIXED:
        return ("Set aside as the customer asks" + (f" ({r['customer']})" if r.get("customer") else "")) if not r["on"] else "Followed"
    return _show(r.get("value")) or "not set"


def set_for_effort(config_dir, ws):
    """The rules whose value is set for this effort (none without an effort): the Set for effort filter shows only
    while this is not empty."""
    if ws is None:
        return []
    import ruleset as RS
    return [r for r in RS.rules(config_dir, ws) if r.get("set")]
