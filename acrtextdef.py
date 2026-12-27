"""A meaning the text itself spells out (4.168.3, TX1).

His words, 2026-12-09 12:01 MT: "Is there a way to suggest a definition based on context of the document. For example,
I am defining a lot of acronyms that are defined in the document somewhere, oftentimes near the acronym itself."

As a passage is read, a term written with its meaning beside it, "Ground Support Equipment (GSE)" or "GSE (Ground
Support Equipment)", or on a line of an acronym table, keeps that meaning and its place with the find (d["text_defs"]).
The same rules read the customer's documents (custdefs, Schwartz and Hearst 2003): the words must fit the term's
letters. It is shown as a suggestion (acrsuggest), never taken on its own.

note(findings, label, text) -> None: adds to the finds this passage spells out (at most MOST meanings a term)
4.348.0 (HP-A): every place that spells a meaning out is kept too (d["spelled"]), so a document that uses another meaning
than the list's is held for a look (acrdoubt).
read(findings, label, text) -> None: the reader's confidence for the terms read from a picture here (note calls it)
place(label) -> the place in short words: "p. 3", "slide 4", "under 1. SCOPE OF WORK", or the file
why(label) -> "From the text, p. 3"
Rules only (No AI); nothing leaves the PC."""
import re

MOST = 5
PLACES = 200                                                    # 4.348.0: the places one term's meanings are kept for
SOURCE = "Text"


def _same(a, b):
    return " ".join(str(a).split()).casefold() == " ".join(str(b).split()).casefold()


def spell(d, definition, where):
    """This place spells out this meaning for the term (each meaning once a place)."""
    rows = d.setdefault("spelled", [])
    if len(rows) < PLACES and not any(x["where"] == where and _same(x["definition"], definition) for x in rows):
        rows.append({"definition": definition, "where": where})


def read(findings, label, text):
    """4.348.0 (HP-B): how sure the reader was of each term read from a picture here (d["read_conf"]: {place: [confidence,
    line]}), so a doubtful reading of a term on the list is held for a look (acrdoubt)."""
    import picreadings
    if not picreadings.active():
        return
    here = [t for t, d in findings.items() if d.get("locations") and d["locations"][-1] == label]
    try:
        got = __import__("picsure").of(text, here)
    except Exception:                                           # noqa: BLE001  no confidence known: the find stands as it did
        __import__("diag").swallowed()
        return
    for t, (conf, line) in got.items():
        mine = findings[t].setdefault("read_conf", {})
        if label not in mine or conf > mine[label][0]:
            mine[label] = [conf, line]


def note(findings, label, text):
    read(findings, label, text)
    if not findings or "(" not in text and "\t" not in text and "  " not in text and ":" not in text:
        return
    import custdefs
    try:
        got = custdefs.extract([(label, text)])
    except Exception:                                           # noqa: BLE001 (a passage it cannot read spells out nothing)
        return
    for sf, hits in got.items():
        d = findings.get(sf)
        if d is None:
            continue
        for h in hits:
            spell(d, h["definition"], label)
        mine = d.setdefault("text_defs", [])
        for h in hits:
            if len(mine) >= MOST:
                break
            if not any(_same(x["definition"], h["definition"]) for x in mine):
                mine.append({"definition": h["definition"], "where": label})
        if not mine:
            d.pop("text_defs", None)


def offer(d, mine, rows):
    """4.356.0 (D58, 14): the meanings a filed draft spells out (rows, as spell keeps them) are the card's suggestions too,
    in place of those its volume's draft before gave: mine(where) tells them. A term with none keeps no empty list."""
    out = [x for x in d.get("text_defs") or [] if not mine(x.get("where", ""))]
    for x in rows:
        if len(out) >= MOST:
            break
        if not any(_same(y["definition"], x["definition"]) for y in out):
            out.append({"definition": x["definition"], "where": x["where"]})
    if out:
        d["text_defs"] = out
    else:
        d.pop("text_defs", None)


def place(label):
    t = str(label or "")
    m = re.search(r"\(\s*(?:p\.|page)\s*(\d+)", t, re.I)
    if m:
        return f"p. {m.group(1)}"
    m = re.search(r"\(\s*(slide|sheet)\s*(\d+)", t, re.I)
    if m:
        return f"{m.group(1).lower()} {m.group(2)}"
    m = re.search(r"(?:\(|\| )section '(.+?)'[,)]", t)      # 4.356.0: a filed draft's place too
    if m:
        return f"under {m.group(1)}"
    return t.split(" (", 1)[0]


def why(label):
    return f"From the text, {place(label)}" if label else "From the text"
