"""The name each draft goes by when two share a volume (4.375.0, error E38: each further whole-response draft had one more
"(Documents)" on its name). The first keeps the volume's name; a further one adds its first file's name, which stays the
same whatever its later versions are called: "The whole response (Response Draft 2)". A deck beside a Word draft says
PowerPoint. Drafts (draftvols.drafts) and the kept readings (acrreadings) both name a draft here.

names(lib)      {document id: name} for every document marked Draft
carry(ws, path) once per effort, as it opens: what was kept by the names before 4.375.0 (checks, flags, finds, answers) is
                kept by the new ones (draftrename). Returns {old name: new name}
Rules only (No AI); nothing leaves the PC. No Qt."""
import os

KEY, NOW = "draft_names", 2                              # the effort's setting: 2 once its names are as here


def _file(lib, d):
    """The newest version's file, whether or not it is on this PC."""
    v = lib.latest(d)
    return str((lib.path_of(v) or v.get("file") or v.get("name") or "") if v else "")


def _order(lib):
    """The drafts as Drafts lists them: Word files, then decks, then what Drafts does not list (a PDF)."""
    import draftvols as DV
    def place(d):
        p = _file(lib, d)
        return 0 if p.lower().endswith(".docx") else 1 if DV.is_deck(p) else 2
    return sorted((d for d in lib.all if d.get("draft")), key=place)


def names(lib):
    import draftof as DO
    import draftvols as DV
    out, used, rest = {}, set(), []
    for d in _order(lib) if lib is not None else []:
        p = _file(lib, d)
        first = DV._first_name(lib, d, p)
        base = DO.label(d.get("volume")) or first
        if base in used:                                 # named once every volume's first draft has its name
            rest.append((d, p, first, base))
            continue
        used.add(base)
        out[d["id"]] = base
    for d, p, first, base in rest:
        tries = [base]
        if DV.is_deck(p):
            tries += [f"{base} (PowerPoint)", f"{base} (PowerPoint, {first})"]
        if first and first != base:
            tries.append(f"{base} ({first})")
        name = next((n for n in tries if n not in used), "")
        n = 2
        while not name or name in used:
            name, n = f"{tries[-1]} {n}", n + 1
        used.add(name)
        out[d["id"]] = name
    return out


def _before(lib):
    """The names 4.374.0 and earlier gave the drafts it listed."""
    import draftof as DO
    import draftvols as DV
    out, used = {}, set()
    for d in sorted(lib.all, key=lambda d: bool(DV.deck_draft(lib, d))):
        p = _file(lib, d) if d.get("draft") else ""
        deck = DV.is_deck(p)
        if not (p and (deck or p.lower().endswith(".docx")) and os.path.isfile(p)):
            continue
        name = DO.label(d.get("volume")) or DV._first_name(lib, d, p)
        while name in used:
            name += " (PowerPoint)" if deck else " (Documents)"
        used.add(name)
        out[d["id"]] = name
    return out


def carry(ws, effort_path=""):
    import draftrename as DR
    import draftvols as DV
    import programs as PG
    if ws is None or ws.get(KEY) == NOW:
        return {}
    done = {}
    if not PG.holds(ws):                                 # a program's documents are named by their files
        lib = DV._library(ws)
        if lib is None:                                  # Documents could not be read: the next opening
            return {}
        now = names(lib)
        for i, old in _before(lib).items():
            if now[i] != old:
                DR.rename(ws, None, old, now[i], effort_path)
                done[old] = now[i]
    ws.set(KEY, NOW)
    return done
