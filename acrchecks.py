"""Each check of a volume's draft kept, and the newest compared with the one before (4.123.0; AC3 of
claude/stationkeeper-acronyms-direction.md; his words of 2026-12-04 23:53 MT: "robust tooling that notcies the changes
between drafts including new acros, confliciting defintions, acros that went away since the content changed, changes to
those in the graphics").

Check the drafts keeps one snapshot per volume per reading in acronym_checks.json in the effort's working folder (app
only; the macros never read it). 4.178.0 (DC2; his card P2, 2026-12-11: "Drafts, one reading per draft"): format 2, a
reading carries the "doc" and "version" of the draft on Documents it read, reading a version again replaces its reading,
and a file of format 1 (one per check) is tied to its versions when first read (acrreadings.upgrade). A snapshot holds the draft's name, when, and for each term its uses in the running text, the figures it
is in, its first use (paragraph and heading), whether it is spelled out there, and every spelled-out form as written;
the figures and their terms, and the figures that could not be read. The last KEEP checks of each volume are kept.

snapshot(report, file) -> a snapshot; add(ws, volume, snap); history(ws, volume) -> [snapshots, oldest first]
changes(prev, cur, listed, customer) -> [{"kind", "term", "said"}]     kinds in KINDS order (4.124.0: Changed in a
figure and Could not read, whose "term" is the figure's name); newest(ws) -> {volume: its newest check}
compare(ws, listed, customer, volumes=None) -> [{"volume", "kind", "term", "said", "at", "file"}] for every volume
Nothing is marked done (Question 8): the tab counts and lists. Rules only (No AI); nothing leaves the PC."""
import datetime, os, re

FILE = "acronym_checks.json"
FORMAT = 2
KEEP = 12
NEW, GONE, DIFFER, MOVED, ONLY_FIG, FIG_CHANGED, UNREAD = ("New", "Gone", "Meanings differ", "First use moved",
                                                           "Only in a figure now", "Changed in a figure", "Could not read")
KINDS = (NEW, GONE, DIFFER, MOVED, ONLY_FIG, FIG_CHANGED, UNREAD)


def _path(ws):
    root = getattr(ws, "root", None)
    return os.path.join(root, FILE) if root else None


_READ = {}      # 4.179.0 (DC3): {path: (its time and size, what it held)}; Changes and the tab names ask many times


def _stamp(p):
    try:
        st = os.stat(p)
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return None


def _load(ws):
    import workspace as W
    p = _path(ws)
    key = _stamp(p) if p else None
    if key is not None and _READ.get(p, (None,))[0] == key:
        return _READ[p][1]
    d = _read(ws, p)
    if p and len(_READ) > 8:
        _READ.clear()
    key = _stamp(p) if p else None                       # after the read: a format 1 file was just written as format 2
    if key is not None:
        _READ[p] = (key, d)
    return d


def _read(ws, p):
    import workspace as W
    d = W.read_json(p, {}) if p else {}
    if not (isinstance(d, dict) and isinstance(d.get("volumes"), dict)):
        return {"format": FORMAT, "volumes": {}}
    if d.get("format", 1) == 1 and d["volumes"]:           # 4.178.0 (DC2): kept one per check; tied to the drafts, once
        import acrreadings as AR
        try:
            up = AR.upgrade(ws, d)
        except Exception:  # noqa: BLE001  the checks stay as they are and are read as they are
            import diag
            diag.swallowed()
            up = None
        if up is not None:
            d = up
            W.write_json(p, d)
    return d


def snapshot(report, file=""):
    rep = report or {}
    figs = rep.get("figures") or {}
    before = {f["term"] for f in rep.get("findings") or [] if f.get("kind") == "before"
              or (f.get("kind") == "once" and f.get("bare"))}      # UO-A: a bare single use is not spelled out first
    where = figs.get("where") or {}
    terms = {}
    for t in set(rep.get("use") or {}) | set(figs.get("use") or {}) | {f["term"] for f in rep.get("findings") or []
                                                                        if f.get("kind") == "unlisted"}:
        first = (rep.get("first_at") or {}).get(t) or {}
        terms[t] = {"text": int((rep.get("use") or {}).get(t, 0) or 0) or (1 if first else 0),   # first_at is running text only
                    "figures": list(where.get(t) or []), "para": first.get("para", 0), "head": first.get("head", ""),
                    "spelled_first": t not in before, "spelled_as": list((rep.get("spelled_as") or {}).get(t) or [])}
    for u in figs.get("unlisted") or []:                          # a term not in the list, found in a figure
        lab = re.sub(r"^In |\s*\(read from the picture\)$", "", str(u.get("where") or ""))
        e = terms.setdefault(u["term"], {"text": 0, "figures": [], "para": 0, "head": "", "spelled_first": True, "spelled_as": []})
        if lab and lab not in e["figures"]:
            e["figures"].append(lab)
    figures = {}
    for t, e in terms.items():
        for lab in e["figures"]:
            figures.setdefault(lab, []).append(t)
    return {"at": datetime.datetime.now().isoformat(timespec="seconds"), "file": os.path.basename(file or ""),
            "terms": terms, "figures": {k: sorted(v) for k, v in figures.items()},
            "unread": list(figs.get("unread") or []), "figure_info": dict(figs.get("info") or {})}   # 4.124.0


def add(ws, volume, snap, doc="", version=""):
    """A reading kept. With the draft's document and version (4.178.0, DC2) it takes the place of that version's
    reading, or of the last reading when that one read the same file before its version was known (a first check the
    Acronym Finder brought); else it is added after the others."""
    import workspace as W
    p = _path(ws)
    if not p or snap is None:
        return False
    d = dict(_load(ws)); d["volumes"] = dict(d["volumes"])      # a copy: what is kept in memory changes only once written
    d["format"] = FORMAT
    h = list(d["volumes"].get(volume) or [])
    at = None
    if version:
        snap = dict(snap, doc=doc, version=version)
        at = next((i for i, c in enumerate(h) if c.get("version") == version), None)
        if at is None and h and not h[-1].get("version") and h[-1].get("file") == snap.get("file"):
            at = len(h) - 1
    if at is None:
        h.append(snap)
    else:
        h[at] = snap
    d["volumes"][volume] = h[-KEEP:]
    W.write_json(p, d)
    _READ.pop(p, None)
    return True


def replace(ws, volume, i, snap):
    """4.169.2: the check at place i of a volume's history, made again (acrfirstcheck). False when there is none."""
    import workspace as W
    p = _path(ws)
    d = dict(_load(ws)); d["volumes"] = dict(d["volumes"])      # a copy: what is kept in memory changes only once written
    h = list(d["volumes"].get(volume) or [])
    if not p or snap is None or not (0 <= i < len(h)):
        return False
    h[i] = dict(snap, **{k: h[i][k] for k in ("doc", "version") if h[i].get(k)})      # 4.178.0: it stays that draft's reading
    d["volumes"][volume] = h
    W.write_json(p, d)
    _READ.pop(p, None)
    return True


def history(ws, volume):
    return list(_load(ws)["volumes"].get(volume) or [])


def set_history(ws, volume, h):
    """4.181.0 (DC5): a volume's readings as given (a document's readings leave with it and come back); none: the
    volume leaves."""
    import workspace as W
    p = _path(ws)
    if not p:
        return False
    d = dict(_load(ws)); d["volumes"] = dict(d["volumes"])
    d["format"] = FORMAT
    if h:
        d["volumes"][volume] = list(h)[-KEEP:]
    else:
        d["volumes"].pop(volume, None)
    W.write_json(p, d)
    _READ.pop(p, None)
    return True


def volumes(ws):
    return sorted(_load(ws)["volumes"])


def _norm(x):
    return re.sub(r"[^a-z0-9]+", " ", str(x or "").casefold()).strip()


def changes(prev, cur, listed=None, customer=None, custlist=None, was="the last draft"):
    """What changed from prev to cur (two snapshots of one volume). listed {term: definition}; customer {term: [meanings]}.
    custlist (4.151.0, CL1) {term: [(meaning, "Customer's list: name")]}: the customer's lists, said first.
    Meanings differ is said for the newest check whenever it holds (not only when it is new), as it needs a decision."""
    listed, customer, custlist = listed or {}, customer or {}, custlist or {}
    out = []
    P, C = (prev or {}).get("terms") or {}, (cur or {}).get("terms") or {}

    def say(kind, term, text):
        out.append({"kind": kind, "term": term, "said": text})

    if prev is not None:
        for t in sorted(set(C) - set(P), key=str.casefold):
            e = C[t]
            where = ("in the text" if e["text"] else "") + (" and " if e["text"] and e["figures"] else "") + \
                    (("in " + ", ".join(e["figures"])) if e["figures"] else "")
            known = "" if t in listed else " Not in the list yet."
            if t not in listed and custlist.get(t):                    # 4.151.0 (CL1): the customer's list first
                known += " " + "; ".join(f"{says} gives {m}." for m, says in custlist[t][:2])
            say(NEW, t, f"New in this draft, {where}." + known)
        for t in sorted(set(P) - set(C), key=str.casefold):
            say(GONE, t, f"In {was}, nowhere in this one. It comes off this volume's list; it stays on the effort's "
                         "list while another volume or the customer's documents use it.")
    for t in sorted(C, key=str.casefold):
        e = C[t]
        forms = e.get("spelled_as") or []
        mine = _norm(listed.get(t, ""))
        why = []
        if len({_norm(f) for f in forms}) > 1:
            why.append("spelled out two ways in this draft: " + "; ".join(forms))
        elif forms and mine and not mine.startswith("multiple") and _norm(forms[0]) != mine:
            why.append(f"this draft writes {forms[0]}; the list says {listed[t]}")
        cl = [(m, says) for m, says in custlist.get(t) or [] if m]
        if mine and cl and not mine.startswith("multiple") and all(_norm(m) != mine for m, _s in cl):
            why.append(f"{cl[0][1]} gives {cl[0][0]}; the list says {listed[t]}")
        cust = [c for c in customer.get(t) or [] if c]
        if mine and not cl and cust and not mine.startswith("multiple") and all(_norm(c) != mine for c in cust):
            why.append(f"the customer's documents say {cust[0]}; the list says {listed[t]}")
        if why:
            say(DIFFER, t, "Meanings differ: " + "; ".join(why) + ". Pick one, or carry both.")
    for lab in (cur or {}).get("unread") or []:                   # 4.124.0 (AC4): said at every check, first too
        say(UNREAD, lab, f"Could not read the words in {lab}: check it by eye for acronyms.")
    if prev is None:
        return out
    for t in sorted(set(C) & set(P), key=str.casefold):
        a, b = P[t], C[t]
        if a.get("text") and b.get("text") and a.get("head") and b.get("head") and a["head"] != b["head"]:
            say(MOVED, t, f"First use moved: now under {b['head']} (was {a['head']})."
                + ("" if b.get("spelled_first", True) or t not in listed else " Not spelled out at first use."))
        elif a.get("text") and b.get("text") and a.get("spelled_first", True) and not b.get("spelled_first", True):
            say(MOVED, t, f"First use moved: the spelled-out use was cut, and the first use under {b.get('head') or 'the draft'} "
                          "is not spelled out.")
    _figures(prev, cur, say)                                      # 4.124.0 (AC4)
    for t in sorted(C, key=str.casefold):
        b, a = C[t], P.get(t)
        if b.get("figures") and not b.get("text") and (a is None or a.get("text")):
            say(ONLY_FIG, t, "Only in a figure now (" + ", ".join(b["figures"]) + "): it still needs a row in the list and a "
                             "spelled-out first use in the text.")
    return out


def _figures(prev, cur, say):
    """4.124.0 (AC4): a figure whose terms changed since the last check (a new version of it, or its picture changed), a
    new figure with terms, a figure gone that had terms. By the figure's name (its caption and Graphic ID)."""
    pf, cf = (prev or {}).get("figures") or {}, (cur or {}).get("figures") or {}
    pi, ci = (prev or {}).get("figure_info") or {}, (cur or {}).get("figure_info") or {}
    before, now = set(pf) | set(pi), set(cf) | set(ci)
    for lab in sorted(now | before, key=str.casefold):
        a, b = set(pf.get(lab) or []), set(cf.get(lab) or [])
        if lab in now and lab in before:
            if a == b:
                continue
            bits = ([f"added {', '.join(sorted(b - a))}"] if b - a else []) + ([f"gone {', '.join(sorted(a - b))}"] if a - b else [])
            say(FIG_CHANGED, lab, f"Changed in {lab}: " + "; ".join(bits) + ".")
        elif lab in now and b:
            say(FIG_CHANGED, lab, f"A new figure, {lab}, uses {', '.join(sorted(b))}.")
        elif lab in before and a and lab not in now:
            say(FIG_CHANGED, lab, f"{lab} is no longer in the draft (it used {', '.join(sorted(a))}).")


def newest(ws):
    """4.124.0: {volume: its newest check} (the Graphics register and the Submission Check read it)."""
    return {v: h[-1] for v in volumes(ws) for h in [history(ws, v)] if h}


BEFORE, FIRST = "before", "first"


def _when(c):
    return str(c.get("at", ""))[:19].replace("T", " ")


def kept(ws):
    """Every reading the newest can be compared with, as (at, words) for Compare with. 4.178.0 (DC2): a draft's reading
    is named as Documents names the draft ("Draft 2 of Technical Volume"), newest first; a reading tied to no draft on
    Documents comes after them as "An earlier reading, <time to the second>: volume (file)"."""
    import acrreadings as AR
    nums = AR.numbers(ws)
    drafts, earlier = [], []
    for v in volumes(ws):
        for c in history(ws, v)[:-1]:
            if c.get("at"):
                (drafts if AR.draft(c, nums) else earlier).append((c["at"], AR.label(c, v, nums)))
    return sorted(set(drafts), reverse=True) + sorted(set(earlier), reverse=True)


def base_name(h, base=BEFORE, ws=None, volume=""):
    """The words for the reading the newest is compared with: "the draft before", "the first draft", "Draft 2", or
    "the reading of <time>" for one tied to no draft on Documents."""
    import acrreadings as AR
    prev = base_of(h, base)
    if prev is None or base == BEFORE or prev is h[-2] and base != FIRST:
        return "the draft before"
    if prev is h[0] and base == FIRST:
        return "the first draft"
    return AR.draft(prev, AR.numbers(ws) if ws is not None else {}) or f"the reading of {_when(prev)}"


def base_of(h, base=BEFORE):
    """The check the newest is compared with: the one before (default), the first, or the last kept at or before a
    time (a kept check picked in Compare with; a volume first checked after it is compared with its first check)."""
    if len(h) < 2:
        return None
    if base == FIRST:
        return h[0]
    if base and base != BEFORE:
        same = [c for c in h[:-1] if str(c.get("at", "")) == str(base)]      # 4.178.0: the very reading picked
        if same:
            return same[-1]
        older = [c for c in h[:-1] if str(c.get("at", "")) <= str(base)]
        return older[-1] if older else h[0]
    return h[-2]


def compare(ws, listed=None, customer=None, only=None, custlist=None, base=BEFORE):
    """Every volume's newest check against the one before. [{"volume", "kind", "term", "said", "at", "file", "first"}];
    "first" is True for a volume checked only once (nothing to compare yet). base (WF3, 4.167.2): BEFORE, FIRST or the
    time of a kept check (base_of)."""
    out = []
    for v in volumes(ws):
        if only is not None and v not in only:
            continue
        h = history(ws, v)
        if not h:
            continue
        cur, prev = h[-1], base_of(h, base)
        name = base_name(h, base, ws, v)
        was = {"the draft before": "the last draft"}.get(name, name)   # WF8 (4.167.3)
        for c in changes(prev, cur, listed, customer, custlist, was=was):
            out.append(dict(c, volume=v, at=cur.get("at", ""), file=cur.get("file", ""), first=prev is None))
    return out
