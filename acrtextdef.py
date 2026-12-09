"""A meaning the text itself spells out (4.168.3, TX1).

His words, 2026-12-09 12:01 MT: "Is there a way to suggest a definition based on context of the document. For example,
I am defining a lot of acronyms that are defined in the document somewhere, oftentimes near the acronym itself."

As a passage is read, a term written with its meaning beside it, "Ground Support Equipment (GSE)" or "GSE (Ground
Support Equipment)", or on a line of an acronym table, keeps that meaning and its place with the find (d["text_defs"]).
The same rules read the customer's documents (custdefs, Schwartz and Hearst 2003): the words must fit the term's
letters. It is shown as a suggestion (acrsuggest), never taken on its own.

note(findings, label, text) -> None: adds to the finds this passage spells out (at most MOST meanings a term)
place(label) -> the place in short words: "p. 3", "slide 4", "under 1. SCOPE OF WORK", or the file
why(label) -> "From the text, p. 3"
Rules only (No AI); nothing leaves the PC."""
import re

MOST = 5
SOURCE = "Text"


def _same(a, b):
    return " ".join(str(a).split()).casefold() == " ".join(str(b).split()).casefold()


def note(findings, label, text):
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
        mine = d.setdefault("text_defs", [])
        for h in hits:
            if len(mine) >= MOST:
                break
            if not any(_same(x["definition"], h["definition"]) for x in mine):
                mine.append({"definition": h["definition"], "where": label})
        if not mine:
            d.pop("text_defs", None)


def place(label):
    t = str(label or "")
    m = re.search(r"\(\s*(?:p\.|page)\s*(\d+)", t, re.I)
    if m:
        return f"p. {m.group(1)}"
    m = re.search(r"\(\s*(slide|sheet)\s*(\d+)", t, re.I)
    if m:
        return f"{m.group(1).lower()} {m.group(2)}"
    m = re.search(r"\(section '(.+?)'[,)]", t)
    if m:
        return f"under {m.group(1)}"
    return t.split(" (", 1)[0]


def why(label):
    return f"From the text, {place(label)}" if label else "From the text"
