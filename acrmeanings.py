"""Every meaning known for a term, shown as suggestions (4.127.0).

His words, 2026-12-06 07:46 MT, confirming that a meaning the team database knows shows grey as a suggestion and is
never added to the database on its own: "sometimes an acronym can have several meanings so all potential meanings
should show as suggestions." (claude/stationkeeper-acronyms-direction.md, His to decide 3.)

others(s, term, definition) -> [{"definition", "source", "why"}]: every meaning known for the term other than the one
    the effort's list holds, in the stated order (the customer's list, the customer's documents, the Acronym Database). A term the
    scan did not see is looked up in the Acronym Database too. Nothing is taken, written or added to a database here.
words(source) -> where a suggestion comes from, in plain words; said(x) -> the same for one suggestion, with its place
tip(xs) -> the lines a tooltip shows
Rules only (No AI); nothing leaves the PC."""
import re

import acrsuggest as AS

WORDS = {"List": "the effort's list", "Customer": "the customer's documents", "Customer's list": "the customer's list",
         "Program": "another program document", "This PC": "the Acronym Database", "Text": "the text",
         "Unit": "built from the unit and its power"}
_DB = {"key": None, "include": {}}


def _norm(x):
    """Case, spacing and punctuation are not a difference; a letter of any script is (\u00b5V is not V)."""
    return " ".join(re.sub(r"[\W_]+", " ", str(x or "").casefold()).split())


def _database():
    """The Acronym Database, read once and again only when its file changes."""
    import app_gui as A
    key = __import__("acrdbs").stamp()                          # 4.252.0 (AM2): every ticked database, and the ticks
    if _DB["key"] != key:
        try:
            _DB["include"] = A.load_database()[0]
        except Exception:                                       # noqa: BLE001 (open in Excel, or unreadable: no suggestions)
            _DB["include"] = {}
        _DB["key"] = key
    return _DB["include"]


def _usable(x):
    x = " ".join(str(x or "").split())
    return x and not x.startswith(("(", "[")) and not x.casefold().startswith(("multiple", "rescan"))


def others(s, term, definition=""):
    d = dict(((getattr(s, "results", None) or {}).get(term)) or {})
    d["list_definition"] = ""                                   # the list's own meaning is the row itself
    if d.get("excluded"):
        d["in_db"] = False                                      # an excluded find carries its reason, not a meaning
    out = [x for x in AS.suggestions(d) if _usable(x["definition"])]
    if not d.get("in_db"):
        import app_gui as A
        info = _database().get(A.fold(term)) or {}
        have = {_norm(x["definition"]) for x in out if x["source"] != "Text"}
        for x in info.get("definitions") or []:
            said = [o for o in out if o["source"] == "Text" and _norm(o["definition"]) == _norm(x)] if _usable(x) else []
            if said:                                            # 4.168.3 (TX1): the text spells out the database's meaning
                import acrtextdef as TX
                said[0].update(definition=" ".join(x.split()), source="This PC", where="",
                               why="In the Acronym Database, and from the text, " + TX.place(said[0].get("text")))
                have.add(_norm(x))
            elif _usable(x) and _norm(x) not in have:
                have.add(_norm(x))
                out.append({"definition": " ".join(x.split()), "source": "This PC", "why": "In the Acronym Database",
                            "where": ""})
    import re
    mine = {_norm(m) for m in re.split(r"\s*;\s*", str(definition or ""))}     # 4.167.5: a row kept with both meanings
    return [x for x in out if _norm(x["definition"]) not in mine]


def not_in_database(s, terms):
    """4.154.0 (DB1, his words 2026-12-07 10:44 MT: "we do often run into items that are not in our list and I need to be
    able to add them to database if I want"): the terms the database does not hold at all, under any meaning."""
    import app_gui as A
    db = _database()
    res = getattr(s, "results", None) or {}
    return [t for t in terms if A.fold(t) not in db and not (res.get(t) or {}).get("in_db")]


def words(source):
    return WORDS.get(source, source)


def said(x):
    """Where one suggestion comes from, as shown beside it (4.168.3, TX1: the text's own, with its place)."""
    return x["why"] if x.get("customer") or x.get("text") or x["source"] == "Program" else words(x["source"])


def tip(xs):
    if not xs:
        return ""
    return ("Other meanings we know, as suggestions (none is taken or added to a database on its own):\n"
            + "\n".join(f"- {x['definition']} ({said(x)})" for x in xs))
