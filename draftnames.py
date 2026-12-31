"""The name each draft goes by when two share a volume (4.375.0, error E38: each further whole-response draft had one more
"(Documents)" on its name). The first keeps the volume's name; a further one adds its first file's name, which stays the
same whatever its later versions are called: "The whole response (Response Draft 2)". A deck beside a Word draft says
PowerPoint. Drafts (draftvols.drafts) and the kept readings (acrreadings) both name a draft here.

names(lib)      {document id: name} for every document marked Draft
carry(ws, path) once per effort, as it opens: what was kept by the names before 4.375.0 (checks, flags, finds, answers) is
                kept by the new ones (draftrename). Returns {old name: new name}
follow(ws, s, lib, path)  4.376.0 (D109): each time Documents changes: the work of a draft whose name another one changed
Rules only (No AI); nothing leaves the PC. No Qt."""
import os

KEY, NOW = "draft_names", 2                              # the effort's setting: 2 once its names are as here
KEPT = "draft_names_kept"                                # the effort's setting: {document id: the name its work is kept by}
GONE = " (taken off Documents)"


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
    if ws is None:
        return {}
    done = {}
    lib = None if PG.holds(ws) else DV._library(ws)      # a program's documents are named by their files
    if ws.get(KEY) != NOW:
        if not PG.holds(ws):
            if lib is None:                              # Documents could not be read: the next opening
                return {}
            now = names(lib)
            for i, old in _before(lib).items():
                if now[i] != old:
                    DR.rename(ws, None, old, now[i], effort_path)
                    done[old] = now[i]
        ws.set(KEY, NOW)
    follow(ws, None, lib, effort_path)
    return done


def follow(ws, s, lib, effort_path=""):
    """D109: a draft's name can change because of another one: the first draft of a volume left Documents or took another
    volume, and the next has the volume's own name now. The name each draft's work is kept by is kept with the effort
    (KEPT); where it is no longer the draft's name, the work is moved to the name it has now. s: the open acronym session,
    or None. A draft that is gone and whose name another one takes keeps its work under that name and GONE, until it is put
    back. Returns {document id: draftrename's counts} for the drafts whose work moved."""
    import draftrename as DR
    import programs as PG
    if ws is None or lib is None or PG.holds(ws):
        return {}
    had = {i: n for i, n in (ws.get(KEPT, {}) or {}).items() if isinstance(n, str) and n}
    now = names(lib)
    kept, taken = dict(had), {n: i for i, n in now.items()}
    for i, n in had.items():
        by = taken.get(n)
        if i in now:
            kept[i] = now[i]
        elif by is not None and by in had:               # another draft moves in: the one that left makes room
            name, k = n + GONE, 2
            while name in taken or name in kept.values():
                name, k = f"{n}{GONE} {k}", k + 1
            kept[i] = name
        elif by is not None:                             # a new draft takes the place of the one that left, and its work
            del kept[i]
    out, wait = {}, {i: (had[i], kept[i]) for i in had if i in kept and kept[i] != had[i]}
    if wait or any(i not in had for i in now):
        steps = []
        while wait:
            held = {a for a, _b in wait.values()}
            i = next((i for i, (_a, b) in wait.items() if b not in held), None)
            if i is None:                                # they change names with each other: one steps aside
                i = next(iter(wait))
                aside = wait[i][0] + " \u2026"
                while aside in taken or aside in had.values() or aside in kept.values():
                    aside += "\u2026"
                steps.append((i, wait[i][0], aside))
                wait[i] = (aside, wait[i][1])
                continue
            steps.append((i, *wait.pop(i)))
        for i, a, b in steps:
            got = DR.rename(ws, s, a, b, effort_path)
            out[i] = {k: max(v, out.get(i, {}).get(k, 0)) for k, v in got.items()}
            had[i] = b
            ws.set(KEPT, dict(had))                      # each move as it is made: one cut short goes on from here
        ws.set(KEPT, {**kept, **now})
    elif kept != had:
        ws.set(KEPT, kept)
    return out
