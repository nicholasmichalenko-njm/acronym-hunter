"""The versions of a document's redlines (4.354.0, RL-B, open item 275; section 5 of claude/stationkeeper-redlining-in-the-
app-direction-2026-11-25.md; Nicholas 2026-11-25: "If another copy comes in with different redlines, the app asks if it is
an update (version) or a replacement. In either circumstance, the versions are saved").

versions / current   each version kept: its number, how it came, what it updates or replaces, who brought it in, its file
read_back            a returned copy read against the customer's own words: a Word file's tracked changes and comments, an
                     Excel file's red and struck words. Nothing is kept yet
compare              two versions' redlines: New, Changed, No longer there, Unchanged
take                 keeps the copy as a version

Every version is made on the same customer's words, so an edit made with Track Changes off is listed and never becomes
theirs. Numbers are never used twice: a replacement is the next number and says which one it replaces. A redline that did
not change keeps its state; one that did goes back to Answered and its Team note says why. Rules only (No AI); nothing
leaves the PC; no Qt."""
import difflib, os, shutil

import diag
import redlinedoc as RD
import redlinesbook as RB
import redlinesheet as RS
import redlinework as RK
import workspace as W

NEW, CHANGED, GONE, SAME = "New", "Changed", "No longer there", "Unchanged"
ORDER = (NEW, CHANGED, GONE, SAME)
KEEPS = (RB.FROM, RB.WHO, RB.ANSWER, RB.REASON, RB.NOTE, RB.STATE, RB.AGREED_BY, RB.AGREED_ON, RB.AFTER, RB.LOOKED, RB.OUTCOME, RB.BY, RB.ON)
LIKE = 0.3                                       # the least share of the customer's words a returned copy holds


# ------------------------------------------------------------------ the versions kept
def versions(keeper, name):
    """[{"n", "how": first, update, replacement or "", "of", "file", "by", "on", "replaced"}], oldest first. The workbook
    says which there are; how each came is remembered beside it."""
    known = {v["n"]: v for v in ((keeper.ws.get(RK.STATE) or {}).get(name) or {}).get("versions") or []}
    rows, there, gone = keeper.rows(), {1}, set()
    for r in rows:
        if str(r[RB.DOC]).strip() == name:
            n = RK.number(r)
            there.add(n)
            if RK.is_gone(r):
                gone.add(n)
    out = []
    for n in sorted(there | set(known)):
        v = {"n": n, "how": "first" if n == 1 else "", "of": 0, "file": "", "by": "", "on": "", "replaced": n in gone}
        out.append(dict(v, **known.get(n, {})))
    return out


def current(keeper, name):
    return versions(keeper, name)[-1]["n"]


def said(v):
    how = {"update": f", Update to Version {v['of']}", "replacement": f", Replaces Version {v['of']}"}.get(v["how"], "")
    return f"Version {v['n']}{how}"


# ------------------------------------------------------------------ a copy that came back
def read_back(work, path):
    """{"marks": as Work's own, "lost": redlines whose place is not in the customer's words, "edits": [{"place", "was",
    "now"}] made without marking them, "same": the version it is the same as, or None}. ValueError in words when it
    cannot be one of this document's."""
    if path.lower().endswith(RS.EXCEL) != work.excel or not path.lower().endswith((*RS.EXCEL, ".docx", ".docm")):
        raise ValueError(f"This document is redlined in {'Excel' if work.excel else 'Word'}: bring in {'an Excel' if work.excel else 'a Word'} file.")
    got = _from_excel(work, path) if work.excel else _from_word(work, path)
    got["same"] = None
    if not got["lost"]:
        for v in reversed(versions(work.keeper, work.name)):
            kept = work if v["n"] == work.version else RK.Work(work.keeper, work.name, work.base, work.folder, work.source, v["n"])
            if kept.marks and not kept.unplaced and all(x["what"] == SAME for x in compare(kept.marks, got["marks"], work.order)):
                got["same"] = v["n"]
                break
    return got


def _from_word(work, path):
    theirs = RD.Doc(path)
    was, now = [q.text() for q in work.doc.paras], [q.text() for q in theirs.paras]
    pairs, edits = _lines(was, now)
    held = sum(len(was[b]) for a, b in pairs.items() if was[b] == now[a])
    held += sum(len(was[b]) for a, b in pairs.items() if was[b] != now[a]) * 0.8
    if held < LIKE * sum(map(len, was)):
        raise ValueError(f"This does not look like a copy of {work.name}: most of its words are not there.")
    if not theirs.found:
        ours = {(work.text(x["para"]), x["words"]) for x in work.doc.own_red()}
        if any((now[x["para"]], x["words"]) not in ours for x in theirs.own_red()):
            raise ValueError("This copy has red text and no tracked changes to read. Bring in the copy with tracked changes.")
        raise ValueError("This copy has no tracked changes or comments in it, so there is nothing to bring in.")
    marks, lost = [], []
    for m in theirs.found:
        n = pairs.get(m["para"])
        at = _span(now[m["para"]], was[n], m["s"], m["e"]) if n is not None else None
        if at is None:
            lost.append(dict(m, place=theirs.place(m["para"])))
        else:
            marks.append(dict(m, para=n, s=at[0], e=at[1], words=was[n][at[0]:at[1]]))
    return {"marks": marks, "lost": lost, "edits": [{"place": work.place(b) if b is not None else theirs.place(a), "was": x, "now": y} for a, b, x, y in edits]}


def _lines(was, now):
    """({their paragraph: the customer's}, [(their paragraph, the customer's, was, now)] where the words are not the same)"""
    pairs, edits = {}, []
    for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, was, now, autojunk=False).get_opcodes():
        if op == "equal":
            pairs.update(zip(range(b1, b2), range(a1, a2)))
            continue
        left = list(range(a1, a2))
        for b in range(b1, b2):
            best = max(((_alike(was[a], now[b]), -a) for a in left[:40] if was[a].strip()), default=(0, 0)) if now[b].strip() else (0, 0)
            if now[b].strip() and best[0] >= 0.5:
                a = -best[1]
                pairs[b] = a
                left = [x for x in left if x > a] if len(left) > 40 else [x for x in left if x != a]
                edits.append((b, a, was[a], now[b]))
            elif now[b].strip():
                edits.append((b, None, "", now[b]))
        met = {pairs.get(b) for b in range(b1, b2)}
        edits += [(None, a, was[a], "") for a in range(a1, a2) if a not in met and was[a].strip()]
    return pairs, edits


def _alike(x, y):
    """How alike two paragraphs are, 0 to 1: by their words, or by their letters when they are short."""
    if min(len(x), len(y)) >= 60:
        x, y = x.split(), y.split()
    return difflib.SequenceMatcher(None, x, y, autojunk=False).ratio()


def _span(theirs, ours, s, e):
    """A place in their words as a place in the customer's, or None."""
    if theirs == ours:
        return s, e
    for i, j, n in difflib.SequenceMatcher(None, theirs, ours, autojunk=False).get_matching_blocks():
        if n and i <= s and e <= i + n:
            return s - i + j, e - i + j
    return None


def _from_excel(work, path):
    book, base = RS.Book(path), work.doc
    names = [s["name"] for s in base.sheets]
    shared = [s["name"] for s in book.sheets if s["name"] in names]
    if not shared:
        raise ValueError(f"This does not look like a copy of {work.name}: none of its sheets is in it.")
    color = (work.state().get("color") or "").upper()
    own = {(x["sheet"], x["cell"], x["kind"], x["words"], x["new"]) for x in RS.found(work.base, color)}
    marks, lost, clean = [], [], {}
    for m in RS.found(path, color):
        if (m["sheet"], m["cell"], m["kind"], m["words"], m["new"]) in own:
            continue                                      # the customer's own red
        w = (m["sheet"], m["cell"])
        if w[0] not in shared:
            lost.append(dict(m, place=", ".join(w))); continue
        clean.setdefault(w, []).append(m)
    edits, cells, alike = [], 0, 0
    for name in shared:
        base.root(name); book.root(name)
        for ref in dict.fromkeys([*base._cells[name], *book._cells[name]]):
            a, b, ms = base.cell(name, ref), book.cell(name, ref), clean.get((name, ref)) or []
            now = "".join(_kept(b["text"], ms)) if ms else b["text"]
            was = a["text"]
            same = a["formula"] == b["formula"] if a["kind"] == b["kind"] == "formula" else now.rstrip() == was.rstrip()
            if was or now:
                cells += 1; alike += same
            if not same:
                edits.append({"place": f"{name}, {ref}", "was": a["formula"] or was, "now": b["formula"] or now})
            for m in ms:
                at = _span(now, was, m["s"], min(m["e"], len(now)))
                if at is None or at[1] > len(was) or a["kind"] in ("number", "formula") and at != (0, len(was)):
                    lost.append(dict(m, place=f"{name}, {ref}"))
                else:
                    marks.append(dict(m, s=at[0], e=at[1], words=was[at[0]:at[1]]))
    if alike < LIKE * cells:
        raise ValueError(f"This does not look like a copy of {work.name}: most of its cells are not the same.")
    if not marks and not lost:
        raise ValueError("This copy has no red or struck words of ours in it, so there is nothing to bring in.")
    notes = [m for m in work.marks if m["kind"] == "Comment"]
    marks = sorted(marks + [dict(m, held=True) for m in notes], key=lambda m: (work.order(work.where(m)), m["s"]))
    return {"marks": marks, "lost": lost, "edits": edits}


def _kept(text, marks):
    """A returned cell's words without the ones added. The marks count their places without them."""
    at, out, i = 0, [], 0                                  # at: in the file's words; i: in the words without what was added
    for m in sorted(marks, key=lambda m: (m["e"], m["s"])):
        n = m["e"] - i
        out.append(text[at:at + n]); at += n; i = m["e"]
        if m["new"]:
            while text[at:at + 1] == " " and not m["new"].startswith(" ") and text[at:at + len(m["new"])] != m["new"]:
                at += 1
            at += len(m["new"])
    return out + [text[at:]]


# ------------------------------------------------------------------ comparing
def _norm(t):
    return " ".join((t or "").split())


def _where(m):
    return (m["sheet"], m["cell"]) if "cell" in m else m["para"]


def compare(a, b, order=None):
    """[{"what", "a", "b"}] in page order; a: the version before, b: the one that came."""
    left, right, out = list(a), list(b), []

    def pair(what, x, y):
        left.remove(x); right.remove(y); out.append({"what": what, "a": x, "b": y})

    key = lambda m: (_where(m), m["kind"], _norm(m["words"]), _norm(m["new"]), _norm(m["note"]))   # noqa: E731
    by = {}
    for x in left:
        by.setdefault(key(x), []).append(x)
    for y in list(right):
        near = by.get(key(y)) or []
        x = min(near, key=lambda x: abs(x["s"] - y["s"]), default=None)
        if x is not None and abs(x["s"] - y["s"]) <= 1:
            near.remove(x); pair(SAME, x, y)
    for xs, ys in _touching(left, right):                  # ours side by side come back as one, or the other way about
        for y in ys:
            right.remove(y); out.append({"what": SAME, "a": xs[0], "b": y})
        for x in xs:
            left.remove(x)
    spots = {}
    for x in left:
        spots.setdefault(_where(x), []).append(x)
    for y in list(right):
        near = [x for x in spots.get(_where(y), []) if (x["kind"] == "Comment") == (y["kind"] == "Comment") and x["s"] <= y["e"] and y["s"] <= x["e"]]
        if near:
            x = max(near, key=lambda x: (min(x["e"], y["e"]) - max(x["s"], y["s"]), -abs(x["s"] - y["s"])))
            spots[_where(y)].remove(x); pair(CHANGED, x, y)
    out += [{"what": GONE, "a": x, "b": None} for x in left] + [{"what": NEW, "a": None, "b": y} for y in right]
    at = lambda x: ((order or (lambda w: w))(_where(x["b"] or x["a"])), (x["b"] or x["a"])["s"])   # noqa: E731
    return sorted(out, key=at)


def _touching(left, right):
    """[(marks before, marks after)] that differ only in how the same change is cut up."""
    def runs(ms):
        out = {}
        for m in sorted((m for m in ms if m["kind"] != "Comment"), key=lambda m: (str(_where(m)), m["s"], m["e"])):
            got = out.setdefault(_where(m), [])
            if got and got[-1][-1]["e"] == m["s"]:
                got[-1].append(m)
            else:
                got.append([m])
        return {(w, g[0]["s"], g[-1]["e"], _norm("".join(m["new"] for m in g))): g for w, gs in out.items() for g in gs}
    a, b = runs(left), runs(right)
    return [(a[k], b[k]) for k in a if k in b]


def counts(rows):
    return {k: sum(1 for x in rows if x["what"] == k) for k in ORDER}


# ------------------------------------------------------------------ keeping it
def _file(work, path, n):
    """A version's own file, dated, in the Redlines folder."""
    import datetime
    import redlineprep as RP
    stem = os.path.splitext(os.path.basename(work.source))[0]
    W.make_folder(work.folder)
    out = RP._unused(os.path.join(work.folder, f"{stem} - redlines, Version {n} - {datetime.date.today().isoformat()}{os.path.splitext(path)[1].lower()}"))
    shutil.copyfile(path, out)
    return os.path.basename(out)


def _freeze(work):
    """The current version's file, made from its redlines as they are now. "" when it cannot be."""
    import redlinewrite as RW
    if not work.marks:
        return ""
    ext = os.path.splitext(work.base)[1].lower() if work.excel else RK._word_kind(work.base)
    fd, tmp = W.temp_file(work.folder, ".sk_", ext)
    os.close(fd)
    try:
        if work.excel:
            RS.plain(work.base, work.marks, tmp, work.state().get("color") or RS.RED)
        else:
            RW.tracked(work.base, work.marks, tmp)
        return _file(work, tmp, work.version)
    except (OSError, ValueError, KeyError):
        diag.swallowed()                                   # its rows are kept either way
        return ""
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def take(work, path, back, how, of=None):
    """Keeps what read_back read as a version: "first" (the document had none), "update" or "replacement". of: the version
    it updates or replaces; None: the current one. Returns its number. Nothing earlier is changed but the Replaced mark."""
    k = work.keeper
    have = versions(k, work.name)
    of = of or have[-1]["n"]
    n = 1 if how == "first" else have[-1]["n"] + 1
    if how != "first" and not have[-1]["file"] and work.version == have[-1]["n"]:
        have[-1]["file"] = _freeze(work)
    file = _file(work, path, n)
    before = {str(r[RB.ID]): r for r in k.rows()}
    same = {id(x["b"]): x for x in compare(work.marks, back["marks"], work.order) if x["a"] and x["b"]} if how != "first" else {}
    put, groups = [], {}
    for m in back["marks"]:
        g = groups.setdefault(m["group"], RK._new_group()) if m["group"] else RK._new_group()
        i = sum(1 for r in put if f"-{g}-" in r[RB.ID])
        row = work._row(dict(m, id=work._id(g, i, work.where(m), m["s"], m["e"]), date=m["date"][:16].replace("T", " ")), RB.WORD)
        row[RB.VERSION] = n
        x = same.get(id(m))
        old = before.get(str(x["a"].get("id"))) if x else None
        if old is not None and x["what"] == SAME:
            row.update({c: old[c] for c in KEEPS})
        elif old is not None:
            row.update({c: old[c] for c in (RB.WHO, RB.ANSWER, RB.REASON)})
            was = x["a"]["note"] if m["kind"] == "Comment" else x["a"]["new"] or f"{x['a']['words']} struck"
            row[RB.NOTE] = "\n".join(t for t in (str(old[RB.NOTE]).strip(), f"Changed in Version {n}. It was: {_norm(was)}") if t)
        put.append(row)
    if how == "replacement":
        put += [{RB.ID: i, RB.REPLACED: "TRUE"} for i, r in before.items() if str(r[RB.DOC]).strip() == work.name and RK.number(r) == of]
        for v in have:
            v["replaced"] = v["replaced"] or v["n"] == of
    now = {"n": n, "how": how, "of": 0 if how == "first" else of, "file": file, "by": k.who, "on": RB.now(), "replaced": False}
    try:
        k.change(put)
    except OSError:                                       # the rows wait, as they do while the workbook is open in Excel
        diag.swallowed()
    finally:                                              # the version is there either way
        work.set_state(versions=[v for v in have if v["n"] != n] + [now])
    diag.activity("redline_version", how=how, n=n)
    return n
