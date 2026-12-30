"""A draft's volume, Draft of (4.193.0, step DV2 of the Documents hub; Nicholas's card answers V1 to V3 of 2026-12-14
22:50 to 22:51 MT, written on claude/stationkeeper-documents-hub-direction.md, "A draft's volume: the three gaps left";
his "Proceed with DV2." of 2026-12-15 8:03 MT).

Draft of is asked in one way wherever a file becomes a draft: Add documents, the Acronym Finder's Add to an effort
(which hands the file to Add documents), and the Type tick on Documents; a draft's right-click changes it (Draft of...).

What is saved on the document, its "volume":
  WHOLE ("*whole")   the whole response, its own answer (4.193.0), read as "The whole response"
  a volume's name    a volume of the response structure, or one typed with New volume... (kept with the draft only)
  "" or missing      never asked (before 4.193.0 this was also the whole response): the draft is named by its first
                     Word file, as it always was
Where Draft of starts (V3, "Follow the structure"): with no structure or one volume, on the whole response; with
several volumes, on nothing, and the draft waits for a pick. Two drafts never share one volume (taken()).
Rules only (No AI); nothing leaves the PC. No Qt."""

WHOLE = "*whole"
WHOLE_WORDS = "The whole response"
PICK = "Pick a volume"


def structure(M):
    """The response structure's volumes, by name: [] with no structure (draftvols.LOOSE is not a volume)."""
    import draftvols as DVL
    if M is None or not getattr(M, "outline", None):
        return []
    return [n for n in DVL.volumes(M) if n and n != DVL.LOOSE]


def several(M):
    return len(structure(M)) > 1


def start(M):
    """Where Draft of starts: the whole response, or None (several volumes: the row waits for a pick)."""
    return None if several(M) else WHOLE


def label(value):
    """The name a saved volume gives its draft ("" when it was never asked)."""
    return WHOLE_WORDS if value == WHOLE else (value or "")


def words(value):
    """Draft of in words, for a window or a row."""
    return "The whole response" if value == WHOLE else (value or "Not asked")


def options(M, lib=None):
    """The volumes Draft of offers (the whole response and New volume... are the window's own): the structure's, then
    any other a draft of this effort already names."""
    out = structure(M)
    for d in (lib.all if lib is not None else []):
        v = d.get("volume")
        if v and v != WHOLE and v not in out:
            out.append(v)
    return out


def name_of(lib, d, fallback=""):
    """The name a draft goes by: its volume (the whole response in words), else its first Word file's name. 4.375.0
    (E38): of two that share one, each has its own (draftnames), so a change of name moves its own checks."""
    import draftvols as DVL
    if lib is not None and d.get("draft") and any(x is d for x in lib.all):
        return __import__("draftnames").names(lib)[d["id"]]
    return label(d.get("volume")) or DVL._first_name(lib, d, fallback or d.get("name") or "")


def taken(lib, value, but=None):
    """The other draft that is already the draft of this volume, or None. Never asked ("") is never taken."""
    want = label(value)
    if not want:
        return None
    for d in (lib.all if lib is not None else []):
        if d.get("draft") and d.get("id") != but and label(d.get("volume")) == want:
            return d
    return None


def set_volume(lib, d, value, save=True):
    """The draft's volume as picked (WHOLE, a name). Returns the name the draft went by before, and goes by now."""
    was = name_of(lib, d)
    value = " ".join(str(value or "").split()) if value != WHOLE else WHOLE
    if value:
        d["volume"] = value
    else:
        d.pop("volume", None)
    if save:
        lib.save()
    return was, name_of(lib, d)
