"""The parts he decides from a find, looked for everywhere (4.297.0, FP-A; claude/stationkeeper-acronyms-direction.md,
"Several decisions on one find: a tab for each part"). His words, 2026-12-22 15:21 MT: "If there is an acronym find and I
only want part of it, I want to be able to pick what I want to add it to the list but I want to assign the full find as
not a term or something. [...] if what I decided upon is found later in the document, I want those to be boxed as found.
Does this require a rescan of the document". It does not: the scan's text is still here.

A part (Jov of JovMon), or a term typed on the Decision Card, is looked for in the text already read, documents and
pictures, as a whole word with its capitals: every place becomes a place of the term, at once. Every later scan looks for
it too. Inside a longer term that is In the list it counts for that term (acrheld); inside a find that is Not a term, or
only tied to a part, it stays the part's.

Kept with the effort beside the other reading rules: rules_extra["sought"] = {"terms": {term: [the finds it is a part of]},
"loose": [finds tied to their first added part because he left them unanswered]}.

note(path, chunks)       the reader's text of a file, kept in memory only (analyze_batch)
seek(s, term, finds)     looks for the term now and from now on; returns the undo
apply(s)                 after every scan, before the effort's decisions are applied
missing(s) / load(paths) after a restart the text is not in memory: the files to read, and reading them again (typed text,
                         and the pictures' words kept with the effort; no picture is read by the reader again)
place_all(s)             every sought term's places worked out again
Rules only (No AI); nothing leaves the PC."""
import copy
import os
import re

KEY = "sought"
TEXTS = {}                       # path -> [size, modified, [(label, text)], folded already]
NEW = set()                      # terms whose places changed since the page in view was drawn (skqt.parttabs.fresh)


# ------------------------------------------------------------------ the text already read
def _norm(path):
    return os.path.normcase(os.path.abspath(path))


def _stamp(path):
    try:
        st = os.stat(path)
        return [st.st_size, st.st_mtime]
    except OSError:
        return None


def note(path, chunks):
    st = _stamp(path)
    if st is not None:
        TEXTS[_norm(path)] = st + [[(l, t) for l, t in chunks if t and t.strip()], False]


def _paths(s):
    got = list(getattr(s, "queued_files", None) or []) or list((getattr(s, "last_scan", None) or {}).get("paths") or [])
    return list(dict.fromkeys(got))


def _have(path):
    row = TEXTS.get(_norm(path))
    return row if row is not None and row[:2] == _stamp(path) else None


def missing(s):
    """The files of the last scan whose text is not in memory (the app was started after it, or the file changed)."""
    return [p for p in _paths(s) if _stamp(p) is not None and _have(p) is None]


def load(paths, ours=(), lock=None):
    """Read the files' text again, on any thread: typed text, and each picture's words as kept with the effort. lock: the
    page reader's lock, given up between two pages so the window never waits for a whole file."""
    import app_gui as A
    import listtables as LT
    import time

    def between(_m):
        if lock is not None:
            lock.release(); time.sleep(0.005); lock.acquire()
    A._typed_only.kept = True
    if lock is not None:
        lock.acquire()
    try:
        for p in paths:
            try:
                chunks = A.extract_chunks_from_file(p, between, 1, 1)
            except Exception:                                 # noqa: BLE001  a file that cannot be read holds no place
                import diag
                diag.swallowed()
                chunks = []
            note(p, LT.split(chunks)[0] if _norm(p) in ours else chunks)
            TEXTS.setdefault(_norm(p), (_stamp(p) or [0, 0]) + [[], True])
    finally:
        A._typed_only.kept = False
        if lock is not None:
            lock.release()
    return len(paths)


def _chunks(s):
    import app_gui as A
    import acrcomments as CM
    comments = CM.reading()
    for p in _paths(s):
        row = _have(p)
        if row is None:
            continue
        if not row[3]:
            row[2], row[3] = [(l, A.fold(t)) for l, t in row[2]], True
        for label, text in row[2]:
            if comments or not CM.is_comment(label):
                yield label, text


# ------------------------------------------------------------------ what is kept
def _kept(s):
    got = (getattr(s, "rules_extra", None) or {}).get(KEY) or {}
    return dict(got.get("terms") or {}), list(got.get("loose") or [])


def _keep(s, terms, loose):
    extra = dict(getattr(s, "rules_extra", None) or {})
    if terms or loose:
        extra[KEY] = {"terms": terms, "loose": loose}
    else:
        extra.pop(KEY, None)
    s.rules_extra = extra


def terms(s):
    return _kept(s)[0]


def parts_of(s, find):
    """The parts decided from the find, in the order they were."""
    return [t for t, finds in terms(s).items() if find in finds]


def is_split(s, find):
    return any(find in finds for finds in terms(s).values())


def loose(s):
    return _kept(s)[1]


def set_loose(s, find, on):
    t, had = _kept(s)
    _keep(s, t, [x for x in had if x != find] + ([find] if on else []))


# ------------------------------------------------------------------ looking
def _rx(term, held=()):
    import acrheld as H
    import app_gui as A
    words = r"\s+".join(re.escape(w) for w in A.fold(term).split())
    return re.compile(r"(?<![^\W_])(?<!&)" + H.guard(term, held or {}) + "(" + words + r")(?:['\u2019]?s)?(?![^\W_]|&)")


def find(s, term):
    """[(place, how many)] where the term is written, outside the longer terms on the effort's list."""
    import acrheld as H
    H.use(s)
    rx = _rx(term, H.held_of(s))
    return [(label, n) for label, n in ((l, len(rx.findall(t))) for l, t in _chunks(s)) if n]


def _as_word(term, find_):
    return bool(_rx(term).search(find_))


def listed(s, t):
    """In the list as a term of its own (read from the list: right after a scan the records do not say yet)."""
    import effort as E
    row = (getattr(getattr(s, "effort", None), "rows", None) or {}).get(t) or {}
    return row.get("Status") == E.IN and t not in (getattr(s, "forms", None) or {})


def make(s, term, find_=None):
    """A record for a term the scan never found, as the scan writes one, still to decide."""
    import app_gui as A
    out, rec = {}, (s.results or {}).get(find_) or {}
    inc = A.load_database()[0]
    if term in inc:
        A.record_included(out, term, "", inc)
    else:
        kind = A.base_type(str(rec.get("category") or "Acronym")) or "Acronym"
        A.record_candidate(out, term, f"{kind} (Candidate)", "")
        out[term]["selected_definition"] = ""
    out[term].update(count=0, locations=[], sought=True, made=True)
    return out[term]


def place(s, term, finds=()):
    """The term's places now. A term only he made (no scan found it) takes exactly these; one the scan found keeps its own
    and gains the rest. Returns True when it has a place."""
    d = s.results.get(term)
    if d is None:
        return False
    import acrpages as AG
    if d.pop("from_forms", None):                             # kept from its forms: its places are worked out here now
        d["made"] = True
    finds = list(dict.fromkeys(list(finds) + [f for f, b in (getattr(s, "forms", None) or {}).items() if b == term]))
    hits = find(s, term)
    n = sum(k for _l, k in hits)
    locs = [l for l, _k in hits]
    had = {AG.place_of(l) for l in locs}
    for f in finds:
        rec = (s.results or {}).get(f) or {}
        if listed(s, f) and locs:
            continue                                          # In the list: what is inside it counts for it
        for l in rec.get("locations") or []:
            if AG.place_of(l) not in had:
                had.add(AG.place_of(l)); locs.append(l)
        if not listed(s, f) and (not hits or not _as_word(term, f)):
            n += int(rec.get("count") or 0)                   # Jov inside JovMon: a use of Jov
    order = {AG.place_of(l): i for i, l in enumerate(dict.fromkeys(l for l, _t in _chunks(s)))}
    locs.sort(key=lambda l: order.get(AG.place_of(l), len(order)))          # in reading order
    if d.get("made"):
        d["locations"], d["count"] = locs, n
    else:
        was = {AG.place_of(l) for l in d.get("locations") or []}
        d["locations"] = list(d.get("locations") or []) + [l for l in locs if AG.place_of(l) not in was]
        d["count"] = max(int(d.get("count") or 0), n)
    d["sought"] = True
    NEW.add(term)
    return bool(d["locations"])


def _stamp_splits(s):
    """Each find's record names the parts decided from it (acrpages.resolve boxes them inside it)."""
    by = {}
    for t, finds in terms(s).items():
        for f in finds:
            by.setdefault(f, []).append(t)
    for t, d in (s.results or {}).items():
        if t in by:
            d["split"] = by[t]
        else:
            d.pop("split", None)


def place_all(s):
    """Every sought term's places again (the text is here now, or a longer term went on or off the list)."""
    n = 0
    for t, finds in terms(s).items():
        n += place(s, t, finds)
    if n:
        s.apply_instance_excludes()
    _stamp_splits(s)
    return n


def seek(s, term, finds=()):
    """Look for the term now and on every later scan. Returns the undo."""
    term = " ".join(str(term or "").split())
    finds = [f for f in finds if f and f != term]
    kept, tied = _kept(s)
    was = copy.deepcopy((s.results or {}).get(term))
    was_kept = (dict(kept), list(tied))
    kept[term] = list(dict.fromkeys(list(kept.get(term) or []) + finds))
    _keep(s, kept, tied)
    if term not in s.results:
        s.results[term] = make(s, term, finds[0] if finds else None)
    place(s, term, kept[term])
    s.apply_instance_excludes()
    _stamp_splits(s)

    def back():
        _keep(s, *was_kept)
        if was is None:
            s.results.pop(term, None)
        else:
            s.results[term] = was
        _stamp_splits(s)
    return back


def apply(s):
    """After a scan: every sought term gets its places in the files just read; one written nowhere in them has no row."""
    n, mine = 0, {_norm(p) for p in _paths(s)}
    for p in [p for p in TEXTS if p not in mine]:
        TEXTS.pop(p)                                          # only the last scan's files are kept in memory
    for t, finds in terms(s).items():
        new = t not in s.results
        if new:
            s.results[t] = make(s, t, next((f for f in finds if f in s.results), None))
        if place(s, t, finds):
            n += 1
        elif new:
            s.results.pop(t)
    _stamp_splits(s)
    return n


def drop_open(s):
    """A part whose tab was open when the app went away, never answered: no find of its own."""
    for t in [t for t, d in (s.results or {}).items() if d.get("tab")]:
        s.results.pop(t)
