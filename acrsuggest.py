"""Acronyms v2 (3.88.0, claude/stationkeeper-acronyms-v2-2026-11-08.md): what each term's definition could be, in a
stated order, each with its source and its reason; the terms one click can add; meanings that need a choice, each with
its place; table and figure numbers suggested as Not a term; plurals joined to their term.

Definition order (stated on screen; 4.151.0, CL1, his words 2026-12-07 10:48 MT): the effort's list, then the customer's
list, then the customer's documents, then the Acronym Database. Suggest, never decide: the bulk add names its terms and its reason.

suggestions(d) -> [{"definition", "source", "why", "where"}]     source: "List" | "Program" | "Customer's list" | "Customer" | "Text" | "This PC"
    a customer's-list row also has "lists" (the lists' names) and "customer": True (its color on the card)
one_customer(results, kind_of=None) -> [terms]: to decide, exactly one customer meaning (one customer-list meaning, or
    one spelled out in the customer's documents with no customer list), nothing that disagrees; customer_meaning(d) is it
meanings(d) -> [{"definition", "where"}] for a term the customer spells out more than one way
not_a_term_hint(term) -> reason or "": "Looks like a table or figure number" (L-3, J-1, F-2.1)
plural_base(term, results) -> the singular term this plural joins (FTEs -> FTE), or ""
Rules only (No AI); nothing leaves the PC."""
import re

import acrcustlist as CL

ORDER = ("List", "Program", CL.SOURCE, "Customer", "Text", "This PC")
_NUMBERED = re.compile(r"^(?:[A-Z]{1,2}-\d+(?:\.\d+)*[a-z]?|[A-Z]\.\d+(?:\.\d+)*|\d+[A-Z]?)$")


def _clean(s):
    return " ".join((s or "").split())


def suggestions(d):
    out, seen = [], set()

    def add(defn, source, why, where="", **more):
        k = _clean(defn).casefold()
        if not k or k in seen or k.startswith(("[", "multiple", "rescan")):
            return
        seen.add(k)
        out.append({"definition": _clean(defn), "source": source, "why": why, "where": where, **more})
    if _clean(d.get("list_definition")):
        add(d["list_definition"], "List", "In the effort's list")
    for x in d.get("program_meanings") or []:            # 4.295.0 (PB-B): decided in another document of the program
        add(x["definition"], "Program", x["why"])
    for x in d.get("client_definitions") or []:          # 4.151.0 (CL1): the customer's list before their documents
        ns = CL.names(d, x)
        add(x, CL.SOURCE, CL.says(ns), lists=ns, customer=True)
    for h in d.get("custdef_all") or []:
        w = h.get("where", "")
        add(h.get("definition", ""), "Customer", f"Spelled out by the customer, {w}" if w else "Spelled out by the customer", w)
    for x in d.get("customer_definitions") or []:
        add(x, "Customer", "Spelled out by the customer")
    db = (list(d.get("definitions") or []) + list(d.get("db_definitions") or [])) if d.get("in_db") else []
    import acrtextdef as TX                              # 4.168.3 (TX1): what the text itself spells out, with its place
    for h in d.get("text_defs") or []:
        w = h.get("where", "")
        same = [x for x in db if _clean(x).casefold() == _clean(h.get("definition")).casefold()]
        if same:                                         # the database's own wording, first of the database's
            add(same[0], "This PC", "In the Acronym Database, and from the text" + (f", {TX.place(w)}" if w else ""), text=w)
        else:
            add(h.get("definition", ""), TX.SOURCE, TX.why(w), w, text=w)
    for x in db:                                         # 4.151.0: beside a customer's list the scan keeps db_definitions
        add(x, "This PC", "In the Acronym Database")
    for x in d.get("unit_meanings") or []:               # UP-A: in³ is offered cubic inch, built from the unit's own
        add(x, "Unit", "Built from the unit and its power")
    return out


def meanings(d):
    """A term the customer spells out two or more ways: each meaning with the place it is spelled out."""
    by = {}
    for h in d.get("custdef_all") or []:
        k = _clean(h.get("definition")).casefold()
        if k and k not in by:
            by[k] = {"definition": _clean(h["definition"]), "where": h.get("where", "")}
    return list(by.values()) if len(by) > 1 else []


def one_customer(results, to_decide=None):
    """Terms one click can add: still to decide, exactly one customer definition, and no list or client definition that
    says otherwise. to_decide(d) -> bool (the page's own filter); default: not excluded, not in the list, not gone."""
    out = []
    for term, d in sorted(results.items()):
        ok = to_decide(d) if to_decide else (not d.get("excluded") and not d.get("effort") and not d.get("gone")
                                             and not d.get("file_error"))
        if not ok:
            continue
        if customer_meaning(d):
            out.append(term)
    return out


def customer_meaning(d):
    """The one meaning one_customer adds: the customer's list's single meaning (4.151.0, CL1), or else the one the customer
    spells out in their documents; "" when there is none or anything (the list, another customer source) disagrees."""
    lst = {_clean(x).casefold() for x in (d.get("client_definitions") or []) if _clean(x)}
    doc = {_clean(x).casefold() for x in (d.get("customer_definitions") or []) if _clean(x)}
    mine = {_clean(d["list_definition"]).casefold()} if _clean(d.get("list_definition")) else set()
    if len(lst) == 1:
        return CL.one(d) if not ((mine | doc) - lst) else ""
    if lst or len(doc) != 1 or (mine - doc):
        return ""
    return _clean((d.get("customer_definitions") or [""])[0])


def not_a_term_hint(term):
    t = (term or "").strip()
    if _NUMBERED.match(t):
        return "Looks like a table or figure number"
    return ""


def plural_base(term, results):
    """FTEs joins FTE when FTE is a term too (the scan's own plural_of wins when it set one)."""
    d = results.get(term) or {}
    if d.get("plural_of"):
        return d["plural_of"]
    if len(term) > 2 and term.endswith("s") and term[:-1] in results and term[:-1].isupper():
        return term[:-1]
    return ""


# ---- 4.120.0: the whole list against the Acronym Database (his words, 2026-12-05: "cross ref with a acronym database I
# have and suggest too"). The customer's meaning still wins: a term the customer spells out is left to one_customer.
def _key(s):
    s = _clean(s).casefold().replace("&", " and ")
    return " ".join(re.sub(r"[^\w\s]", " ", s).split())


def _db_meanings(d):
    """The Acronym Database meanings of a term ([] when the database does not hold it)."""
    if not d.get("in_db"):
        return []
    out, seen = [], set()
    for x in d.get("definitions") or []:
        k = _key(x)
        if k and not _clean(x).startswith("[") and k not in seen and not k.startswith(("multiple", "rescan")):
            seen.add(k)
            out.append(_clean(x))
    return out


def one_database(results, to_decide=None):
    """Terms one click can add from the database: still to decide, exactly one database meaning, no customer
    definition (the customer's wins, one_customer), and no list or client definition that says otherwise."""
    out = []
    for term, d in sorted(results.items()):
        ok = to_decide(d) if to_decide else (not d.get("excluded") and not d.get("effort") and not d.get("gone")
                                             and not d.get("file_error"))
        if not ok or d.get("customer_definitions") or d.get("custdef_all"):
            continue
        db = _db_meanings(d)
        if len(db) != 1:
            continue
        others = {_key(x) for x in (d.get("client_definitions") or []) if _key(x)}
        if _key(d.get("list_definition")):
            others.add(_key(d["list_definition"]))
        if others - {_key(db[0])}:
            continue
        out.append(term)
    return out


def database_meaning(d):
    """The one database meaning one_database adds."""
    db = _db_meanings(d)
    return db[0] if len(db) == 1 else ""


def differs_from_database(results):
    """{term: (ours, [database meanings])}: terms whose meaning in the effort's list (or, not yet decided, the customer's
    one meaning) is none of the database's. Not a term and terms the database does not hold are left out."""
    out = {}
    for term, d in sorted(results.items()):
        if d.get("excluded") or d.get("file_error") or d.get("gone"):
            continue
        db = _db_meanings(d)
        if not db:
            continue
        ours = _clean(d.get("list_definition")) or (_clean(d.get("selected_definition")) if d.get("effort") else "")
        if not ours:
            cust = {_key(x): _clean(x) for x in (d.get("customer_definitions") or []) if _key(x)}
            ours = next(iter(cust.values())) if len(cust) == 1 else ""
        if not ours or ours.startswith("[") or ours == "Keep All Possibilities":
            continue
        if _key(ours) not in {_key(x) for x in db}:
            out[term] = (ours, db)
    return out
