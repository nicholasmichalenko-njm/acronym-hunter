"""HP-A (4.348.0, open item 271; claude/stationkeeper-acronyms-direction.md, "Add settles the sure places and holds the
doubtful ones"). His words 2026-12-24 02:42 MT: "I really want the tool to chip away at items found if I add it and it's
term to a list. But I think the issue is knowing if all the found items for that acronym are accurate." His cards:
"Settle the sure, hold the doubtful", "Hold once per document", "Keep both meanings".

Add settles every place of a term with no warning sign, in documents scanned now and later. A place with a sign is held:
it stays to decide, though the term is on the list. Every sign is decided in _signs, one document at a time:
  spelled   the document spells out another meaning than the list's (compared loosely, acrfix.same_meaning)
  several   two or more meanings are known (or on the list) and the document spells out none of them
  phrase    the document says another phrase whose first letters are the term's, away from it, and never the list's meaning
            (acrphrase; HP-C). The list's meaning written anywhere in the document clears it of several; a meaning spelled
            out beside the term outranks any phrase
  read      the term was read there from a picture, and the reader was not sure of it (below READ_SURE; HP-B)
A place with the last is held and answered on its own. For the others a document is held once, at its first place; one that
spells out both the list's meaning and another is held at each place that spells out the other.
He assigns the term to a meaning (skqt/heldcard): one on the list settles it, a new one is added beside those there.

What is kept, by term and document, in the effort's settings under KEY (it goes with the document, acrdocpart.SETTINGS):
  "seen"               settled before 4.348.0: what the document spelled out then (None until it is scanned again)
  "set", "use", "mean" one answer for the document, good while it spells out (or says) the same meanings
  "at"                 {place id: {"use", "mean"}}, one answer for each place that spells out the other meaning, or was read
A place id is the meaning (or the line read) and which of its places in the document it is, so a new version of the document asks again only
when what it spells out has changed.

holds(s) -> {(page, term): hold}; held(s, page, term) -> hold or None; hold: {"term", "key", "doc", "why", "line", "tip",
"other" (the other meaning that is offered, "" when it is his to pick), "listed" (the list holds both already)}
answer(s, page, term, "same" or "both", meaning) -> what takes it back; added(s, terms, page) an Add is an answer too
for_doc(s, term, *names) -> the term's definition with that document's own meaning first
Rules only (No AI); nothing leaves the PC. No Qt."""
import copy

import acrfix as F
import acrpages as AG
import diag

KEY, STARTED, COUNT = "acr_held_places", "acr_held_started", "acr_held_count"
SPELLED = "Spelled out here as {}"
SEVERAL = "Several meanings known, and this document does not say which"
PHRASE = "This document also says {}"
READ = "Read from a picture with low confidence"
READ_SURE = 0.75        # a reading below this is held. tools/read_sure.py on the build PC with the shipped reader, 2026-12-24:
                        # below it 7 of 13 wrong reads and 10 of 706 right ones; 0.85 catches no more wrong ones


# ------------------------------------------------------------------ meanings
def norm(m):
    """A meaning as the loose match compares it."""
    return " ".join(F._stem(w) for w in F._words(m))


def listed(text):
    """The meanings a definition holds, however they are kept: "a; b", one per line, or "MULTIPLE: a | b"."""
    import acrsay as SAY
    out = []
    for line in SAY.meanings(text):
        out += [m for m in F.meanings(line) if m and norm(m) not in {norm(x) for x in out}]
    return out


def _definition(s, t):
    L = getattr(s, "effort", None)
    row = L.rows.get(t) if L is not None else None
    return str((row or {}).get("Definition") or "")


def _known(s, t, d):
    """The different meanings known for the term (the Acronym Database, the customer's documents and lists), without one
    typed here and without those it is left out as (Exclusion list: only as a meaning)."""
    out = {}
    typed = d.get("picked") if d.get("picked_new") else None
    for m in d.get("definitions") or []:
        if m and m != typed and not str(m).startswith("[") and norm(m):
            out.setdefault(norm(m), " ".join(str(m).split()))
    if len(out) > 1:
        for m in __import__("acronlyas").left_out_meanings(s, t):
            out.pop(norm(m), None)
    return out


# ------------------------------------------------------------------ what is kept
def _ws(s):
    return getattr(s, "ws", None)


def _store(s):
    """{term: {document: record}}, read once a session. The first time in an effort, what is on its list is settled."""
    got = s.__dict__.get("_held_store")
    if got is not None:
        return got
    ws, got, started = _ws(s), {}, False
    if ws is not None:
        got, started = ws.get(KEY, {}), ws.get(STARTED, False)
        got = copy.deepcopy(got) if isinstance(got, dict) else {}
    s._held_store = got
    if not started:
        L = getattr(s, "effort", None)
        for t, d in (s.results or {}).items():
            if L is not None and (L.rows.get(t) or {}).get("Status") == "In the list" and isinstance(d, dict):
                for doc in _places(d):
                    got.setdefault(t, {}).setdefault(doc, {}).setdefault("seen", None)
        if ws is not None:
            ws.set(STARTED, True)
        _save(s)
    return got


def _save(s):
    s._held_at = s.__dict__.get("_held_at", 0) + 1            # every hold worked out before this is worked out again
    if _ws(s) is not None:
        _ws(s).set(KEY, s._held_store)


def start(s):
    """The effort's answers are read (and, the first time, what is on its list is marked settled) before a scan or an Add."""
    _store(s)


def drop_cache(s):
    """The settings were changed on the disk (a document put back or moved in): they are read again."""
    for k in ("_held_store", "_held", "_held_family"):
        s.__dict__.pop(k, None)


def forget(s, terms):
    """A term added new to the list (it was not on it) starts with no answers."""
    st = _store(s)
    if any([st.pop(t, None) is not None for t in terms]):
        _save(s)


def scanned(s):
    """After a scan: a document settled before 4.348.0 keeps what it spells out now, so only a change is asked about."""
    s.__dict__.pop("_held", None); s.__dict__.pop("_held_family", None)
    hit = False
    for t, docs in _store(s).items():
        d = (s.results or {}).get(t)
        if not isinstance(d, dict) or not any("seen" in r and r["seen"] is None for r in docs.values()):
            continue
        by = _places(d)
        for doc, r in docs.items():
            if "seen" in r and r["seen"] is None and doc in by:
                r["seen"] = [i for i, _m, _k in _spelled(d, doc, by[doc])] + _said(d, doc) + [i for i, _l, _k in _read(d, by[doc])]
                hit = True
    if hit:
        _save(s)


# ------------------------------------------------------------------ a term in a document
def _doc(key):
    import acrplace as AP
    return AP.doc_of(key)


def _places(d):
    """{document: [its pages with the term, in reading order]}."""
    by = {}
    for k in sorted({AG.place_of(x) for x in d.get("locations") or [] if x and not str(x).startswith("Added manually")},
                    key=AG._order):
        by.setdefault(_doc(k), []).append(k)
    return by


def _spelled(d, doc, pages):
    """[(id, meaning, page)] the document spells out for the term, in reading order. A place he left out is not counted."""
    out = {AG.place_of(x) for x in d.get("excluded_instances") or []}
    rows = d.get("spelled")
    rows = d.get("text_defs") or [] if rows is None else rows
    got = []
    for r in rows:
        k = AG.place_of(r.get("where"))
        if _doc(k) == doc and norm(r.get("definition")) and (k in pages or k not in out):
            got.append((k, r["definition"]))
    n, res = {}, []
    for k, m in sorted(got, key=lambda x: AG._order(x[0])):
        n[norm(m)] = n.get(norm(m), 0) + 1
        res.append((f"{norm(m)}#{n[norm(m)]}", m, k))
    return res


def here_first(s, t, key, rows):
    """4.350.0 (D48): a term's known meanings (rows with "definition" and "source") for the card at this place: one that
    this document spells out itself comes before the rest of the text's and the database's, which may be another
    document's. The list's, the program's and the customer's stay first."""
    d = ((getattr(s, "results", None) or {}).get(t)) or {}
    doc = _doc(key) if key else ""
    here = {norm(m) for _i, m, _k in _spelled(d, doc, _places(d).get(doc, []))} if doc else set()
    if not here:
        return rows
    return sorted(rows, key=lambda x: 2 if x.get("source") in ("Text", "This PC", "Unit") and norm(x["definition"]) not in here
                  else 1 if x.get("source") in ("Text", "This PC", "Unit") else 0)


def _phrases(d, doc):
    """[(meaning, place, whether it can hold the term)] the document says away from the term (acrphrase)."""
    return [(r["definition"], AG.place_of(r.get("where")), bool(r.get("sure"))) for r in d.get("phrases") or []
            if _doc(AG.place_of(r.get("where"))) == doc and norm(r.get("definition"))]


def _said(d, doc):
    """Those that can hold the term, as they are kept with an answer."""
    return sorted({f"says:{norm(m)}" for m, _k, sure in _phrases(d, doc) if sure})


def _now(d, doc, sp):
    """What an answer for the whole document stands on: the meanings it spells out, or with none the phrases it says."""
    return sorted({norm(m) for _i, m, _k in sp}) or _said(d, doc)


def _read(d, pages):
    """[(id, line, page)] the document's pages that have the term only as a reading the reader was not sure of."""
    conf = d.get("read_conf")
    if not conf:
        return []
    best = {}
    for x in d.get("locations") or []:
        k = AG.place_of(x)
        if k in pages:
            c = conf.get(x) or (1.0, "")                    # typed there, or read without a confidence: nothing to doubt
            best[k] = max(best.get(k, (0.0, "")), (float(c[0]), str(c[1])))
    n, res = {}, []
    for k in pages:
        c, line = best.get(k, (1.0, ""))
        if c < READ_SURE:
            n[line] = n.get(line, 0) + 1
            res.append((f"read:{line}#{n[line]}", line, k))
    return res


def _sureness(d, key):
    """How sure the reader was of the term on a page read there only in pictures: its best reading."""
    conf = d.get("read_conf") or {}
    return max((float(conf[x][0]) for x in d.get("locations") or [] if x in conf and AG.place_of(x) == key), default=1.0)


def _family(s, doc):
    """The other versions of a document, by file name, the newest first (their answers stand for this one)."""
    fam = s.__dict__.get("_held_family")
    if fam is None:
        fam = {}
        try:
            import draftvols as DV
            lib = DV._library(_ws(s)) if _ws(s) is not None else None
            for x in (lib.all if lib is not None else ()):
                names = [v["file"] for v in x.get("versions") or [] if v.get("file")]
                for nm in names:
                    fam.setdefault(nm, [m for m in reversed(names) if m != nm])
        except Exception:  # noqa: BLE001  no Documents to read: each file stands alone
            diag.swallowed()
        s._held_family = fam
    return fam.get(doc, [])


def _records(s, t, doc):
    docs = _store(s).get(t)
    if not docs:
        return []
    return [docs[x] for x in [doc] + _family(s, doc) if x in docs]


def _stands(r, mine):
    """An answer holds, unless it added a meaning and that meaning has left the list since."""
    return r.get("use") == "same" or r.get("use") == "both" and norm(r.get("mean")) in mine


def _whole(s, t, d, doc, sp, mine):
    """The document's one answer, while it spells out (or says) the same meanings; else None."""
    now = _now(d, doc, sp)
    return next((r for r in _records(s, t, doc) if "set" in r and r["set"] == now and _stands(r, mine)), None)


def _signs(s, t, d, doc, pages, means):
    """The doubt in one document: {page: hold}. Every sign is decided here. Where a page has two, its meaning is asked."""
    return {**_unsure(s, t, d, doc, pages, means), **_meant(s, t, d, doc, pages, means)}


def _unsure(s, t, d, doc, pages, means):
    """Its places read from a picture with low confidence, each on its own."""
    got = _read(d, pages)
    if not got:
        return {}
    recs, mine = _records(s, t, doc), {norm(m) for m in means}
    if any("seen" in r and r["seen"] is None for r in recs):
        return {}
    done = {i for r in recs for i in r.get("seen") or []} | {i for r in recs for i, a in (r.get("at") or {}).items() if _stands(a, mine)}
    return {k: {"term": t, "key": k, "doc": doc, "why": "read", "other": "", "line": READ, "tip": f"{READ}: {line}",
                "listed": len(means) > 1, "id": i, "sure": _sureness(d, k)} for i, line, k in got if i not in done}


def _meant(s, t, d, doc, pages, means):
    """Its places where the meaning is in doubt."""
    mine = {norm(m) for m in means}
    sp = _spelled(d, doc, pages)
    ids = {i for i, _m, _k in sp} or set(_said(d, doc))
    recs = _records(s, t, doc)
    if any("seen" in r and (r["seen"] is None or ids <= set(r["seen"])) for r in recs) or _whole(s, t, d, doc, sp, mine):
        return {}

    def hold(key, why, other, **more):
        import acrtextdef as TX
        line = {"spelled": SPELLED, "phrase": PHRASE}.get(why, SEVERAL).format(other)
        where = more.pop("where", "")
        line += f" ({TX.place(where)})" if why == "phrase" else ""
        return dict({"term": t, "key": key, "doc": doc, "why": why, "other": other, "line": line,
                     "tip": f"{TX.why(where)}: {other}" if where else line, "listed": why == "several" and len(means) > 1,
                     "id": None, "at": TX.place(where)}, **more)

    others = [(i, m, k) for i, m, k in sp if norm(m) not in mine]
    if others:
        here = [x for x in others if x[2] in pages]
        if here and (len(others) < len(sp) or len({norm(m) for _i, m, _k in others}) > 1):
            done = {i for r in recs for i, a in (r.get("at") or {}).items() if _stands(a, mine)}
            out = {}
            for i, m, k in here:
                if i not in done:
                    out.setdefault(k, hold(k, "spelled", m, id=i, where=k))
            return out
        if len(others) == len(sp):
            return {pages[0]: hold(pages[0], "spelled", others[0][1], where=others[0][2])}
        return {}
    if sp:
        return {}
    says = _phrases(d, doc)
    if any(norm(m) in mine for m, _k, _sure in says):
        return {}                                               # the list's own meaning is written in the document
    says = [(m, k) for m, k, sure in says if sure]
    if says:
        out = {norm(m) for m in __import__("acronlyas").left_out_meanings(s, t)}
        says = [(m, k) for m, k in says if norm(m) not in out]
    if says:
        return {pages[0]: hold(pages[0], "phrase", says[0][0], where=says[0][1])}
    known = _known(s, t, d)
    if len(known) < 2 and len(means) < 2:
        return {}
    more = [m for n, m in known.items() if n not in mine]
    if len(means) > 1:
        return {pages[0]: hold(pages[0], "several", "")}
    return {pages[0]: hold(pages[0], "several", more[0] if len(more) == 1 else "")} if more else {}


# ------------------------------------------------------------------ what is held
def _of(s, t):
    """{page: hold} for one term, worked out again only when something about it changed."""
    d = (s.results or {}).get(t)
    if not isinstance(d, dict) or d.get("effort") != "In the list" or AG.state_of(d) != "list" or not d.get("locations"):
        return {}
    text = _definition(s, t)
    if not text.strip():
        return {}
    _store(s)
    memo = s.__dict__.setdefault("_held", {})
    sig = (id(d), text, s.__dict__.get("_held_at", 0), hash(tuple(d["locations"])), len(d.get("spelled") or ()),
           id(d.get("phrases")), len(d.get("phrases") or ()), len(d.get("definitions") or ()), len(d.get("excluded_instances") or ()), str(d.get("read_conf") or ""))
    got = memo.get(t)
    if got is None or got[0] != sig:
        out, means = {}, listed(text)
        for doc, pages in _places(d).items():
            out.update(_signs(s, t, d, doc, pages, means))
        got = memo[t] = (sig, out)
    return got[1]


def holds(s):
    if s is None or getattr(s, "effort", None) is None:
        return {}
    return {(k, t): h for t in list(s.results or {}) if not str(t).startswith("[") for k, h in _of(s, t).items()}


def held(s, key, term):
    if s is None or getattr(s, "effort", None) is None or not key:
        return None
    return _of(s, term).get(AG.place_of(key))


def terms(s):
    """{term: how many of its places are held}."""
    out = {}
    for _k, t in holds(s):
        out[t] = out.get(t, 0) + 1
    return out


ORDER = ("read", "spelled", "phrase", "several")            # 4.350.0 (HP-D): the hardest first


def hardest(s):
    """{term: (its reason's place in ORDER, how sure the reading was, the reason in words)} for each term held; one with several
    places held goes by its hardest."""
    out = {}
    for (_k, t), h in holds(s).items():
        got = (ORDER.index(h["why"]), h.get("sure", 1.0), h["line"])
        out[t] = min(out.get(t, got), got)
    return out


def keep_count(s):
    """How many terms are held in the program's document open now, kept with it for when another one is open."""
    n, ws = len(terms(s)), _ws(s)
    if ws is not None and ws.get(COUNT, 0) != n:
        ws.set(COUNT, n)
    return n


def open_at(s, key, term):
    """Whether the term is to decide at this place: its term is, or this place of a term on the list is held."""
    return AG.state_of((s.results or {}).get(term) or {}) == "decide" or held(s, key, term) is not None


def by_name(s):
    """{a document's file name: the terms held in it}."""
    out = {}
    for (_k, t), h in holds(s).items():
        out.setdefault(h["doc"], set()).add(t)
    return out


def adjust_pages(s, pgs):
    """The pages with each held place to decide, in its color and in the count, though its term is on the list."""
    hs = holds(s)
    if hs:
        for p in pgs:
            for t, st in list(p["terms"].items()):
                if st == "list" and (p["key"], t) in hs:
                    p["terms"][t] = "decide"; p["to_decide"] += 1
    return pgs


def states(s):
    """{a document's name: {term: its state there}}, to decide when any of its places is (the Documents pages)."""
    out = {}
    for p in adjust_pages(s, AG.pages(s.results)):
        mine = out.setdefault(p["name"], {})
        for t, st in p["terms"].items():
            if mine.get(t) != "decide":
                mine[t] = st
    return out


# ------------------------------------------------------------------ the answers
def _set_definition(s, t, text):
    s.effort.add_or_update(t, change_note=f"definition: {text[:80]}", Definition=text)
    s._save_effort_list()
    s.apply_effort()
    s.save()


def _with(old, mean):
    """The definition with another meaning kept, as + Also keeps it (one per line when the row is kept that way)."""
    return old + ("\n" if "\n" in old.strip() else "; ") + mean


def answer(s, key, term, use, mean="", looked=True):
    """The answer "same" (a meaning on the list) or "both" (another, added beside them) at a held place. mean: the other meaning, when it is not the one
    filled in; with "same", which of the list's meanings it is (not said: none is kept as
    the document's). The answer covers a doubtful reading at that place too, unless
    he has not looked at it (looked). Returns the function that takes it back, or None."""
    h = held(s, key, term)
    if h is None or use not in ("same", "both"):
        return None
    old = _definition(s, term)
    means = listed(old)
    mean = " ".join(str(mean or (h["other"] if use == "both" else means[0] if len(means) == 1 else "")).split())
    if not mean and use == "both":
        return None
    st = _store(s)
    was = copy.deepcopy(st.get(term))
    rec = st.setdefault(term, {}).setdefault(h["doc"], {})
    if h["id"]:
        rec.setdefault("at", {})[h["id"]] = {"use": use, "mean": mean}
    else:
        d = s.results[term]
        rec.update({"set": _now(d, h["doc"], _spelled(d, h["doc"], _places(d).get(h["doc"], []))), "use": use, "mean": mean})
    if looked and not str(h["id"]).startswith("read:"):
        d = s.results[term]
        for i, _line, k in _read(d, _places(d).get(h["doc"], [])):
            if k == h["key"]:
                rec.setdefault("at", {})[i] = {"use": use, "mean": mean}
    _save(s)
    grew = use == "both" and norm(mean) not in {norm(m) for m in means}
    if grew:
        _set_definition(s, term, _with(old, mean))

    def back():
        if was is None:
            st.pop(term, None)
        else:
            st[term] = was
        _save(s)
        if grew and term in s.effort.rows:
            _set_definition(s, term, old)
    return back


def added(s, terms_, key):
    """The terms were added from this place, with its document in view: that Add answers for the document, unless it
    spells out another meaning, or says another phrase, somewhere he has not looked. Returns how many documents it settled."""
    n = 0
    for t in terms_:
        d = (s.results or {}).get(t)
        if not key or not isinstance(d, dict):
            continue
        doc, page = _doc(AG.place_of(key)), AG.place_of(key)
        for k, h in list(_of(s, t).items()):
            if h["doc"] != doc:
                continue
            pages = _places(d).get(doc, [])
            if h["why"] == "read":
                n += k == page and answer(s, k, t, "same") is not None
            elif h["why"] == "phrase":
                n += any(p == page for _m, p, sure in _phrases(d, doc) if sure) and answer(s, k, t, "same", looked=k == page) is not None
            elif h["why"] == "several" or any(p == page for _i, _m, p in _spelled(d, doc, pages)) and (h["id"] is None or k == page):
                n += answer(s, k, t, "same", looked=k == page) is not None
    return n


# ------------------------------------------------------------------ the meaning a document uses
def meaning_of(s, term, *docs):
    """The one of the list's meanings a document uses: the only one it spells out, or the one answered; "" when the list
    has one meaning or nothing says."""
    means = listed(_definition(s, term))
    d = (s.results or {}).get(term)
    if len(means) < 2 or not isinstance(d, dict):
        return ""
    by = {norm(m): m for m in means}
    for doc in docs:
        sp = _spelled(d, doc, _places(d).get(doc, []))
        got = {norm(m) for _i, m, _k in sp} & set(by)
        if len(got) == 1:
            return by[got.pop()]
        r = _whole(s, term, d, doc, sp, set(by)) if not got else None
        if r is not None and norm(r.get("mean")) in by:
            return by[norm(r["mean"])]
    return ""


def for_doc(s, term, *docs):
    """The term's definition with that document's own meaning first; as it is when nothing says which."""
    text = _definition(s, term)
    m = meaning_of(s, term, *docs)
    if not m or norm(listed(text)[0]) == norm(m):
        return text
    return "; ".join([m] + [x for x in listed(text) if norm(x) != norm(m)])


class Entries(list):
    """The list's (term, definition) rows, with .by_doc {document: {term: its definition, that document's meaning first}}
    for the terms with more than one meaning, so a check run off the window's thread needs no session."""
    by_doc = {}


def entries(s, rows):
    out = Entries(rows)
    out.by_doc = {}
    for t, text in rows:
        d = (s.results or {}).get(t)
        if len(listed(text)) > 1 and isinstance(d, dict):
            for doc in _places(d):
                mine = for_doc(s, t, doc)
                if mine != _definition(s, t):
                    out.by_doc.setdefault(doc, {})[t] = mine
    return out


def entries_for(rows, path, volume=""):
    """The rows with the meaning that the draft at path (volume: its name) uses first."""
    import os
    by = getattr(rows, "by_doc", None) or {}
    mine = dict(by.get(os.path.basename(path or ""), {}), **by.get(f"From our drafts: {volume}", {}))
    return [(t, mine.get(t, text)) for t, text in rows] if mine else rows
