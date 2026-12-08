"""The customer's own acronym lists come first (4.151.0, CL1; claude/stationkeeper-acronyms-direction.md, "The customer's
own acronym lists").

His words, 2026-12-07 10:48 MT: "their provided definitions take precedence over those found in our database ... those
should be the first defintions to consider when the acronym is found in our docs. There may be one or multiple acronym
lists provided by the customer ... the review process in the app needs to clearly point out that the term defintion
being suggested is from the customer acronym list. I think a different color to indicate this."

SOURCE = "Customer's list"                         the source word of a suggestion from one (was "Client list")
names(d, definition) -> [list names]               which of the customer's lists give that meaning
says(names) -> "Customer's list: A and B"          the words beside the color, so it reads without the color too
choice(d) -> [{"definition", "lists"}]             two or more meanings across the customer's lists: Needs a choice
one(d) -> meaning or ""                            exactly one customer-list meaning (any number of lists agreeing)
against(d, definition) -> "from" | "differs" | ""  a list row's meaning: from the customer's list, or differs from it
differs(results, rows) -> [terms]                  decided terms whose meaning differs from the customer's lists (SF3)
Rules only (No AI); nothing leaves the PC."""
import re

SOURCE = "Customer's list"
DIFFERS = "Differs from the customer's list"


def _key(s):
    s = " ".join(str(s or "").split()).casefold().replace("&", " and ")
    return " ".join(re.sub(r"[^\w\s]", " ", s).split())


def _meanings(d):
    out, seen = [], set()
    for x in d.get("client_definitions") or []:
        x = " ".join(str(x or "").split())
        if x and _key(x) not in seen and not x.startswith("["):
            seen.add(_key(x)); out.append(x)
    return out


def names(d, definition):
    """The customer's lists that give this meaning (all of the term's lists when the scan did not keep them per meaning)."""
    by = d.get("client_lists_of") or {}
    k = _key(definition)
    for dfn, ns in by.items():
        if _key(dfn) == k:
            return [n for n in ns if n]
    return [n for n in (d.get("client_sources") or []) if n]


def says(ns):
    ns = [n for n in ns if n]
    if not ns:
        return SOURCE
    return f"{SOURCE}: " + (ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " and " + ns[-1])


def choice(d):
    ms = _meanings(d)
    return [{"definition": m, "lists": names(d, m)} for m in ms] if len(ms) > 1 else []


def one(d):
    ms = _meanings(d)
    return ms[0] if len(ms) == 1 else ""


def against(d, definition):
    ms = _meanings(d)
    if not ms or not " ".join(str(definition or "").split()):
        return ""
    mine = {_key(x) for x in re.split(r"\s*;\s*", str(definition)) if _key(x)}   # 4.167.5: a term kept with both meanings
    return "from" if mine & {_key(m) for m in ms} else "differs"


def differs(results, rows):
    """4.167.4 (SF3): the decided terms whose meaning in the effort's list is none the customer's lists give, A to Z.
    Not a term is left out; nothing is changed on its own (The list's Use this picks the customer's meaning)."""
    out = []
    for t, r in (rows or {}).items():
        if str(r.get("Status", "")) == "Not a term":
            continue
        if against((results or {}).get(t) or {}, r.get("Definition", "")) == "differs":
            out.append(t)
    return sorted(out, key=str.casefold)
