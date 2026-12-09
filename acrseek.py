"""Search for what is typed: the found results, and the documents themselves (4.168.3, SR1).

His words, 2026-12-09 12:48 MT: "I also want a place to type in and search for a candidate found. It should search the
results and have a separate option to search the doc for that specific thing typed. Case sensitive"

match(typed, term, definition) -> bool   the results' search: the term holds exactly what is typed, capitals counting;
                                         a definition holds it either way
results(s, typed) -> [terms]             the finds that match, A to Z
places(s, typed) -> [{"file", "loc", "n", "around"}]   every passage of the files read that holds exactly what is
    typed, capitals counting, file by file in reading order: its place as the reader writes it (the preview opens it),
    how many times, and the words around the first. Typed text only: words inside pictures are not searched.
locs(hits) -> the places, for the preview; said(hits, typed) -> the line that says how many
The files are only read, each once until it changes. Rules only (No AI); nothing leaves the PC."""
import os

_KEPT = {}


def _one(x):
    return " ".join(str(x or "").split())


def match(typed, term, definition=""):
    q = _one(typed)
    return not q or q in term or q.casefold() in str(definition or "").casefold()


def results(s, typed):
    res = getattr(s, "results", None) or {}
    return sorted((t for t, d in res.items() if match(typed, t, d.get("selected_definition", ""))), key=lambda t: (t.casefold(), t))


def _chunks(path):
    try:
        st = os.stat(path)
    except OSError:
        return []
    key = (path, st.st_size, st.st_mtime)
    if key not in _KEPT:
        import app_gui as A
        for k in [k for k in _KEPT if k[0] == path]:
            del _KEPT[k]
        if len(_KEPT) > 60:                                     # many files over a long day: start again
            _KEPT.clear()
        try:
            _KEPT[key] = [(label, _one(text)) for label, text in A.typed_chunks(path)]
        except Exception:                                       # noqa: BLE001 (a file that cannot be read holds no place)
            import diag
            diag.swallowed()
            return []
    return _KEPT[key]


def places(s, typed):
    q = _one(typed)
    if not q:
        return []
    out = []
    for name, path in sorted((getattr(s, "scanned_paths", None) or {}).items(), key=lambda x: x[0].casefold()):
        for label, text in _chunks(path):
            n = text.count(q)
            if n:
                i = text.find(q)
                out.append({"file": name, "loc": label, "n": n, "around": text[max(0, i - 60): i + len(q) + 60].strip()})
    return out


def locs(hits):
    return [h["loc"] for h in hits]


def said(hits, typed):
    q = _one(typed)
    if not hits:
        return f"{q} is not written in the files read (capitals count; words inside pictures are not searched)."
    n = sum(h["n"] for h in hits)
    return f"{q} is written {n} time{'' if n == 1 else 's'} in {len(hits)} passage{'' if len(hits) == 1 else 's'} of the files read."
