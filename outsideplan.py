"""A matrix made outside the app, matched with ours and brought in (4.366.0, open item 293, OX-1 and OX-2;
claude/stationkeeper-matrix-direction.md, "A matrix made outside the app"). outsidematrix.py reads the file.

Plan   their rows beside the effort's pieces, in three groups: "match" (the same words, or a shortened row whose words
       sit inside just one piece), "differ" (close, but not the same; the person says) and "new" (not in the RFP as
       read, or every row when nothing is shredded). A repeated row is one row. Their sections and status words that
       we do not have are asked once each. Where both have a value ours stays unless theirs is taken.
outsidelater.py matches the rows that started a matrix ("From their matrix") when a customer document is shredded.

The customer's words always win. Each apply is one Undo step. Rules only; nothing leaves the PC."""
import collections
import datetime
import difflib
import os
import re
import shutil
import unicodedata

import compliance as C
import setupdoc as SD
import shredtypes as ST
from counted import s as _pl
from outsidematrix import norm

ADD = "\x00add"                                       # a section's pick: add theirs
KEY = "their_rows"                                    # setup: {id: {"file", "row"}}, the rows marked From their matrix
BOOKS = "their_files"                                 # setup: their workbooks' names, which are not customer documents (assign_ops.files)
WORDS = {"section": "Section", "owner": "Owner", "status": "Status", "notes": "Notes"}
GROUPS = (("match", "Matches"), ("differ", "Words Differ"), ("clash", "We Already Have a Value"), ("new", "Not in the RFP as Read"),
          ("twice", "Same Row Twice"))
GRAM, NEAR = 4, 0.6                                   # words in a row that must agree to look further; how alike "close" is
_LM = {"instruction": "L", "evaluation": "M", "requirement": "C"}
_MARKS = {"": "", "not started": "", "drafted": "Drafted", "addressed": "Addressed"}
_NOWHERE = ("", "all", "any", "n/a", "na", "none", "-", "tbd")


# ------------------------------------------------------------------ the rows marked From their matrix
def theirs(M):
    """{id: {"file", "row"}} of the rows that came from their matrix and are still marked."""
    marks = SD.setup_of(M).get(KEY) or {}
    return {it["id"]: marks[it["id"]] for it in M.items if it.get("id") in marks} if marks else {}


def is_theirs(M, iid):
    return iid in (SD.setup_of(M).get(KEY) or {})


def _unmark(M, ids):
    marks = SD.setup_of(M).get(KEY) or {}
    n = sum(1 for i in ids if marks.pop(i, None) is not None)
    if not marks:
        SD.setup_of(M).pop(KEY, None)
    return n


def keep(M, ids):
    """Their rows stay as ours: the mark goes."""
    n = _unmark(M, ids)
    if n:
        M.log("matrix", f"{n} row{_pl(n)} from their matrix kept")
    return n


def take_out(M, ids):
    """Their rows leave the matrix, with what was linked to them unlinked."""
    ids = set(ids)
    rows = [it for it in M.items if it["id"] in ids]
    C.clear_assignment(M.items, rows)
    M.items[:] = [it for it in M.items if it["id"] not in ids]
    S = SD.setup_of(M)
    for k in ("order", "copies"):
        for lab, lst in S[k].items():
            S[k][lab] = [i for i in lst if i not in ids]
    n = _unmark(M, ids)
    M.log("matrix", f"{len(rows)} row{_pl(len(rows))} from their matrix taken out")
    return n


# ------------------------------------------------------------------ words
def words(t):
    """The words to compare: no capitals, no punctuation, no trailing dots."""
    return re.sub(r"[\W_]+", " ", unicodedata.normalize("NFKC", str(t or "")).casefold()).strip()


def _same(a, b):
    return [norm(x) for p in a for x in p] == [norm(x) for p in b or () for x in p] if isinstance(a, tuple) else norm(a) == norm(b)


def _cut(t):
    return bool(re.search(r"(\.\.\.|\u2026)\W*$", str(t or "")))


def _refs(t):
    return re.sub(r"[^a-z0-9.]+", "", str(t or "").casefold()).strip(".")


def same_ref(a, b):
    """L.5.1 and L.5.1; C.4.3.1 and 4.3.1."""
    a, b = _refs(a), _refs(b)
    return bool(a and b) and (a == b or a.endswith("." + b) or b.endswith("." + a))


class _Pieces:
    """The pieces by their words, so 25,000 rows are not each read against 25,000 pieces."""

    def __init__(self, items):
        import assignlinks as AL
        import qaanswers as QA
        self.items = items
        self.text = [words(QA.own_words(it.get("text"))) for it in items]
        self.ref = [AL.ref_of(it) for it in items]
        self.exact, self.grams, self.word = {}, {}, {}
        for k, t in enumerate(self.text):
            if not t:
                continue
            self.exact.setdefault(t, []).append(k)
            w = t.split()
            for g in {hash(tuple(w[j:j + GRAM])) for j in range(len(w) - GRAM + 1)}:
                self.grams.setdefault(g, []).append(k)
            for x in set(w):
                self.word.setdefault(x, []).append(k)

    def same(self, t, cut=False):
        """The pieces with these words: exactly, else inside them (a shortened row; cut: it ends in dots, maybe in the
        middle of a word)."""
        got = self.exact.get(t)
        w = t.split()
        if cut and len(w) > GRAM:
            w = w[:-1]
        if got or len(w) < GRAM:
            return got or []
        best = None
        for j in range(len(w) - GRAM + 1):
            hit = self.grams.get(hash(tuple(w[j:j + GRAM])))
            if not hit:
                return []
            if best is None or len(hit) < len(best):
                best = hit
        inside = f" {t}" + ("" if cut else " ")
        return [k for k in best if inside in f" {self.text[k]} "]

    def near(self, t, ref, taken=()):
        """(piece, True when it sits whole inside their row) for the closest one, or (None, False)."""
        w = t.split()
        lists = sorted((self.word[x] for x in set(w) if x in self.word), key=len)[:10]
        hits = collections.Counter(k for j, lst in enumerate(lists) if j < 2 or len(lst) <= max(200, len(self.items) // 20) for k in lst if k not in taken)
        mine, best = collections.Counter(w), (0, None, False)
        for k, _n in hits.most_common(15):
            p = self.text[k].split()
            alike = 2 * sum((mine & collections.Counter(p)).values()) / (len(w) + len(p))
            whole = len(p) >= GRAM and f" {self.text[k]} " in f" {t} "
            score = max(alike, NEAR if whole else 0) + (0.05 if same_ref(ref, self.ref[k]) else 0)
            if (alike >= NEAR or whole) and score > best[0]:
                best = (score, k, whole)
        return best[1], best[2]

    def places(self, ks):
        got = [self.ref[k] or self.items[k].get("loc", "") for k in ks]
        return ", ".join(got[:4]) + (f" and {len(got) - 4} more" if len(got) > 4 else "")


def _stays(it):
    """Why a piece takes nothing from their row ("" when it can)."""
    d = it.get("decision") or ""
    if d == "Drop":
        return "Marked Not a Requirement here. It stays that way."
    if d == "Context":
        return "Supporting text here. It stays that way."
    if d == "Customer":
        return "Marked as the customer's own here. It stays that way."
    return f"Left out of the matrix here: {it['left_out']}" if it.get("left_out") else ""


def kind_of(row, it=None):
    """Their type as one of ours: an instruction (L), an evaluation criterion (M) or a work requirement."""
    t = norm(row.get("type"))
    for text in (t, norm(row.get("source"))):
        if re.search(r"^l\b|\bsection l\b|instruction", text):
            return "instruction"
        if re.search(r"^m\b|\bsection m\b|evaluat|criteri", text):
            return "evaluation"
        if text is t and re.search(r"^c\b|sow|pws|work|perform|technical|spec", text):
            return "requirement"
    m = re.match(r"^([lm])[.\-]?\d", _refs(row.get("ref")))
    if m:
        return {"l": "instruction", "m": "evaluation"}[m.group(1)]
    return {"Instruction": "instruction", "Evaluation": "evaluation"}.get((it or {}).get("type"), "requirement")


# ------------------------------------------------------------------ volumes and sections
def _volume(v):
    """I, 1, Volume I, Vol 1 Technical: the same volume. "" for All or none."""
    t = norm(v)
    if t in _NOWHERE:
        return ""
    t = re.sub(r"^vol(ume)?\.?\s*", "", t)
    first = re.split(r"[\s:,.\-]+", t.strip(), maxsplit=1)[0]
    import outline_ops as OO
    if first.isdigit():
        return OO.roman(int(first)) if int(first) < 40 else first
    return first.upper() if re.fullmatch(r"[ivxl]+|[a-z]", first) else t


def _split(sec):
    """(number, title) of a section as they wrote it."""
    m = re.match(r"^((?:[A-Za-z]\.?)?\d+(?:\.\d+)*[a-z]?|Appendix [A-Z0-9]+)[.:]?(?:\s+[\-\u2013]?\s*(.*))?$", sec.strip())
    return (m.group(1), (m.group(2) or "").strip()) if m else ("", sec.strip())


def _several(sec):
    """1.1; 1.2 or 1.1, 1.2 is two sections. A comma inside a title is not a split."""
    parts = [p.strip() for p in sec.split(";") if p.strip()]
    out = []
    for p in parts:
        bits = [b.strip() for b in p.split(",") if b.strip()]
        out += bits if len(bits) > 1 and all(re.fullmatch(r"[A-Za-z]?\d+(\.\d+)*", b) for b in bits) else [p]
    return [p for p in out if norm(p) not in _NOWHERE]


class _Outline:
    """Our sections, each with the volume heading it is under."""

    def __init__(self, M):
        self.heads = SD.volumes_of(M)[2]
        self.rows, head = [], ""
        for o in M.outline:
            lab = C.outline_label(o)
            if lab in self.heads:
                head = lab
                continue
            self.rows.append((lab, o.get("num", ""), o.get("title", ""), head))
        self.vol = {}
        for h in self.heads:
            o = next(x for x in M.outline if C.outline_label(x) == h)
            self.vol[h] = {_volume(o.get("num")) or _volume(h), _volume(h), norm(o.get("title")), norm(h)}

    def head_for(self, vol):
        return next((h for h in self.heads if vol and (vol in self.vol[h] or norm(vol) in self.vol[h])), "")

    def find(self, vol, sec):
        """(our section, or "" when none is surely the same; the one most like it, or "")."""
        s = norm(re.sub(r"^(section|sect\.?|§)\s+", "", sec, flags=re.I))
        rows = self.rows
        if vol and self.heads:
            h = self.head_for(vol)
            rows = [r for r in rows if r[3] == h] if h else []
        got = [r for r in rows if s and s in (norm(r[0]), norm(r[1]), norm(r[2]))]
        if len(got) == 1:
            return got[0][0], ""
        if got:
            return "", got[0][0]
        num, title = _split(sec)
        best = (0, "")
        for lab, n, t, _h in rows:
            alike = difflib.SequenceMatcher(None, norm(title), norm(t)).ratio() if title and t else 0
            if num and norm(num) == norm(n):
                alike += 0.35
            if alike > best[0]:
                best = (alike, lab)
        return "", best[1] if best[0] >= 0.6 else ""


def _order(num):
    return [(0, 0, p) if not p.isdigit() else (1, int(p), "") for p in re.split(r"[.\s]", num)] if num else [(2, 0, "")]


def add_section(M, vol, sec):
    """Their section put in our outline, by its number, under its volume when ours has volumes. Returns its label."""
    O = _Outline(M)
    num, title = _split(sec)
    head = ""
    if O.heads or (vol and not O.rows):
        head = O.head_for(vol)
        if vol and not head:
            named = re.fullmatch(r"[IVXL]+|[A-Z]|\d+", vol)
            o = {"num": f"Volume {vol}" if named else "", "title": "" if named else vol.title(), "level": 1}
            M.outline.append(o)
            head = C.outline_label(o)
            SD.set_volumes(M, "several", "", O.heads + [head])
        head = head or O.heads[-1]
    labs = [C.outline_label(o) for o in M.outline]
    a, top = 0, 1
    b = len(M.outline)
    if head:
        a = labs.index(head) + 1
        top = M.outline[a - 1].get("level", 1) + 1
        b = next((k for k in range(a, b) if M.outline[k].get("level", 1) < top), b)
    deep = num.count(".")
    like = [o.get("level", 1) for o in M.outline[a:b] if o.get("num") and o["num"].count(".") == deep] if num else []
    level = like[-1] if like else top + deep
    at = b
    if num:
        after = [k for k in range(a, b) if M.outline[k].get("num") and _order(M.outline[k]["num"]) < _order(num)]
        if after:
            at = after[-1] + 1
            while at < b and M.outline[at].get("level", 1) > level:
                at += 1
        elif b > a and M.outline[a].get("num"):
            at = a
    level = min(level, (M.outline[at - 1].get("level", 1) if at else 0) + 1)
    o = {"num": num, "title": title, "level": level}
    if C.outline_label(o) in labs:                    # no two sections share a name
        tail = f"({'Volume ' + vol if vol else 'theirs'})"
        o["title"] = f"{title} {tail}".strip()
        k = 2
        while C.outline_label(o) in labs:
            o["title"] = f"{title} {tail[:-1]} {k})".strip(); k += 1
    M.outline.insert(at, o)
    M.log("outline", f"section added from their matrix: {C.outline_label(o)}")
    return C.outline_label(o)


# ------------------------------------------------------------------ their matrix beside ours
class Plan:
    """rows: each of their rows as read, with "group", "id" (the piece), "on" (ticked), "lock" (cannot be ticked) and
    "why". sections and statuses: what is asked once, each with its "pick"."""

    def __init__(self, M, rows, file=""):
        self.M, self.file = M, file
        marks = SD.setup_of(M).get(KEY) or {}
        old = set(SD.setup_of(M).get("superseded") or [])
        live, before = [], []
        for it in M.items:
            if it.get("header") == "Yes" or it.get("held") or not self._offered(it, marks):
                continue
            (before if it.get("file") in old else live).append(it)
        self.starting = not live and not before
        self.by = {it["id"]: it for it in live}
        self._take = set()
        self.repeats = []
        self.rows = self._once(rows)
        self._match(_Pieces(live), _Pieces(before) if before else None)
        self._ask()

    def _offered(self, it, marks):
        return True

    # -------------------------------------------------------- a row there twice
    def _once(self, rows):
        out, seen = [], {}
        for r in rows:
            r = dict(r, own=dict(r.get("own") or {}))
            r.update(words=words(r["text"]), cut=_cut(r["text"]), places=((r.get("volume", ""), r["section"]),) if r.get("section") else ())
            first = seen.get((r["words"], _refs(r.get("ref"))))
            if first is None:
                seen[(r["words"], _refs(r.get("ref")))] = r
                out.append(r)
            else:
                self._join(first, r)
        return out

    def _values(self, r):
        d = {"section": r["places"], "owner": r.get("owner", ""),
             "status": r.get("status", ""), "notes": r.get("notes", "")}
        d.update({"own:" + h: v for h, v in r["own"].items()})
        return d

    def _join(self, first, r, same=True):
        """The second copy fills the first one's blanks; a value that disagrees is there to pick from. same=False: two
        different rows of theirs that are one piece here, which goes in both their sections, with both owners and notes."""
        rep = next((x for x in self.repeats if x["row"] is first), None)
        if rep is None:
            rep = {"row": first, "n": [first["n"]], "fields": []}
            self.repeats.append(rep)
        rep["n"].append(r["n"])
        mine = self._values(first)
        for f, v in self._values(r).items():
            if not v or _same(v, mine.get(f)):
                continue
            if not mine.get(f):
                self._put(first, f, v)
                continue
            if not same and f in ("section", "owner", "notes"):
                have = mine[f]
                self._put(first, f, have + tuple(x for x in v if x not in have) if f == "section" else
                          have if norm(v) in norm(have) else have + (", " if f == "owner" else "\n") + v)
                continue
            got = next((x for x in rep["fields"] if x["field"] == f), None)
            if got is None:
                got = {"field": f, "values": [mine[f]], "pick": 0}
                rep["fields"].append(got)
            if not any(_same(v, x) for x in got["values"]):
                got["values"].append(v)

    @staticmethod
    def _put(r, field, v):
        if field == "section":
            r["places"] = v
        elif field.startswith("own:"):
            r["own"][field[4:]] = v
        else:
            r[field] = v

    def twice(self):
        """[{"row", "n": their rows in the file, "fields": [{"field", "values", "pick"}]}]: rows that are there more than once."""
        return self.repeats

    def _now(self, r):
        """The row's values, with the copy picked where two disagree."""
        v = self._values(r)
        for rep in self.repeats:
            if rep["row"] is r:
                v.update({x["field"]: x["values"][x["pick"]] for x in rep["fields"]})
        return v

    # -------------------------------------------------------- matching
    def _match(self, P, old):
        used, kept, near = {}, [], []
        for r in self.rows:
            r.update(group="new", id="", on=self.starting, lock=False, why="")
            ks = P.same(r["words"], r["cut"])
            if len(ks) > 1:
                tie = [k for k in ks if same_ref(r.get("ref"), P.ref[k])]
                if len(tie) != 1:
                    self._set(r, "differ", P.items[ks[0]], f"The same words are in {len(ks)} places: {P.places(ks)}. This is the first.")
                    kept.append(r)
                    continue
                ks = tie
            if not ks:
                near.append(r)
                kept.append(r)
                continue
            if ks[0] in used:                         # two of their rows are the same piece: one row
                self._join(used[ks[0]], r, False)
                continue
            used[ks[0]] = r
            self._set(r, "match", P.items[ks[0]], "")
            kept.append(r)
        taken = set(used)
        for r in near:
            was = old.same(r["words"], r["cut"]) if old is not None else []
            if was:                                   # word for word in an older version: not a piece that is only close to it
                r["why"] = f"Only in an earlier version: {old.items[was[0]].get('file', '')}"
                continue
            k, whole = P.near(r["words"], r.get("ref"), taken) if not self.starting else (None, False)
            if k is not None:
                taken.add(k)
                self._set(r, "differ", P.items[k], "Their row holds more than this piece." if whole else "")
        self.rows = kept

    def _set(self, r, group, it, why):
        stays = _stays(it)
        r.update(group=group, id=it["id"], lock=bool(stays), on=group == "match" and not stays)
        if not stays and not it.get("decision"):
            import compmark
            why = " ".join(x for x in (why, f"Not marked yet: comes in as {compmark.NAME[kind_of(r, it)]}.") if x)
        r["why"] = " ".join(x for x in (stays, "" if stays else why) if x)

    def groups(self):
        out = {"match": [], "differ": [], "new": []}
        for r in self.rows:
            out[r["group"]].append(r)
        return out

    def count(self):
        return sum(1 for r in self.rows if r["on"])

    # -------------------------------------------------------- what is asked once
    def _ask(self):
        O = _Outline(self.M)
        n, stat = {}, {}
        for r in self.rows:
            vals = [self._values(r)] + [{x["field"]: v} for rep in self.repeats if rep["row"] is r for x in rep["fields"] for v in x["values"][1:]]
            for v in vals:
                for vol, sec in v.get("section") or ():
                    for s in _several(sec):
                        n.setdefault((_volume(vol), norm(s)), [s, 0])[1] += 1
                w = " ".join(str(v.get("status") or "").split())
                if norm(w) not in _MARKS:
                    stat.setdefault(norm(w), [w, 0])[1] += 1
        several = self.several = len({k[0] for k in n if k[0]}) > 1
        self.place, likely, claimed = {}, {}, {}
        for k, (s, _c) in n.items():
            self.place[k], likely[k] = O.find(k[0], s)
            if self.place[k]:
                claimed.setdefault(self.place[k], set()).add(k[0])
        if not O.heads:                               # 1.1 in two of their volumes is not one section of ours
            for k, lab in self.place.items():
                if lab and len(claimed[lab]) > 1:
                    self.place[k], likely[k] = "", lab
        self.sections = [{"key": k, "shown": (f"Volume {k[0]}, " if several and k[0] else "") + s, "n": c, "likely": likely[k],
                          "pick": likely[k] or (ADD if not self.M.outline else "")} for k, (s, c) in n.items() if not self.place[k]]
        self.sections.sort(key=lambda a: (a["key"][0], _order(_split(n[a["key"]][0])[0])))
        self._asis = {k: s for k, (s, _c) in n.items()}
        self.statuses = [{"word": w, "n": c, "pick": self._like(k)} for k, (w, c) in stat.items()]

    @staticmethod
    def _like(word):
        if re.search(r"\b(not|non|no|in ?complete)\b|incomplete|noncompliant", word):
            return ""
        if re.search(r"complete|done|closed|final|compliant|approved", word):
            return "Addressed"
        return "Drafted" if re.search(r"draft|progress|started|wip|writing|review", word) else ""

    def _labels(self, places):
        """Our sections for [(their volume, their section)]: labels, or one to add as ("add", key)."""
        picks = {a["key"]: a["pick"] for a in self.sections}
        out = []
        for k in [(_volume(vol), norm(s)) for vol, sec in places for s in _several(sec)]:
            lab = self.place.get(k) or picks.get(k, "")
            if lab:
                out.append(("add", k) if lab == ADD else lab)
        return list(dict.fromkeys(out))

    def _mark(self, word):
        w = norm(word)
        return _MARKS[w] if w in _MARKS else next((s["pick"] for s in self.statuses if norm(s["word"]) == w), "")

    # -------------------------------------------------------- where both have a value
    def _theirs(self, r):
        """{field: (what comes in, how it is shown)} of a row, blanks left out."""
        v = self._now(r)
        out = {}
        labs = self._labels(v.pop("section", ()) or ())
        if labs:
            out["section"] = (labs, "; ".join(self._asis[x[1]] if isinstance(x, tuple) else x for x in labs))
        mark = self._mark(v.pop("status", ""))
        if mark:
            out["status"] = (mark, mark)
        out.update({f: (x, x) for f, x in v.items() if x})
        return out

    def _ours(self, it, f, copies):
        if f == "section":
            return [x for x in dict.fromkeys([it.get("map") or ""] + copies.get(it["id"], [])) if x]
        if f.startswith("own:"):
            return (it.get("own") or {}).get(f[4:], "")
        return it.get(f) or ""

    def _copies(self):
        out = {}
        for lab, ids in SD.setup_of(self.M)["copies"].items():
            for i in ids:
                out.setdefault(i, []).append(lab)
        return out

    def _clash(self, r, it, copies):
        """{field: (ours, theirs as shown)} where both have one and they are not the same."""
        out = {}
        for f, (x, shown) in self._theirs(r).items():
            o = self._ours(it, f, copies)
            if not o:
                continue
            if f == "section":
                if any(y not in o for y in x):
                    out[f] = ("; ".join(o), shown)
            elif norm(x) != norm(o) and not (f == "notes" and norm(x) in norm(o)):
                out[f] = (o, shown)
        return out

    def clashes(self):
        """[{"row", "n", "field", "name", "ours", "theirs", "take"}] of the rows ticked."""
        out, copies = [], self._copies()
        for r in self.rows:
            if r["on"] and r["id"]:
                for f, (o, t) in self._clash(r, self.by[r["id"]], copies).items():
                    out.append({"row": r, "n": r["n"], "field": f, "name": WORDS.get(f, f[4:]), "ours": o, "theirs": t, "take": (r["n"], f) in self._take})
        return out

    def take(self, c, on=True):
        """Take theirs (or keep ours) on one clash."""
        (self._take.add if on else self._take.discard)((c["n"], c["field"]))

    # -------------------------------------------------------- bringing it in
    def _undoable(self, R, label, fn):
        """One Undo step; a step that fails puts everything back."""
        R.snap(label)
        try:
            out = fn()
        except BaseException:
            R.undo_last()
            raise
        R.changed()
        return out

    def apply(self, R, path="", effort_path=""):
        """The rows ticked, into the matrix. {"rows", "added", "sections", "kept": the copy of their file}."""
        out = self._undoable(R, "bring in their matrix", self._apply)
        out["kept"] = keep_copy(path, effort_path) if path and effort_path else ""
        return out

    def _apply(self):
        M = self.M
        S = SD.setup_of(M)
        on = [r for r in self.rows if r["on"]]
        copies, vals = self._copies(), {}
        held = {}
        for r in on:                                  # what each row brings, before anything changes
            it = self.by.get(r["id"])
            vals[r["n"]] = self._theirs(r)
            held[r["n"]] = {f for f in (self._clash(r, it, copies) if it else ()) if (r["n"], f) not in self._take}
        new = {}
        heads = SD.volumes_of(M)[2]
        want = {x[1] for n, v in vals.items() if "section" not in held[n] for x in v.get("section", ([],))[0] if isinstance(x, tuple)}
        for a in self.sections:
            if a["key"] in want:
                new[a["key"]] = add_section(M, a["key"][0] if self.several or heads else "", self._asis[a["key"]])
        with_ = self._followers()
        added = []
        for r in on:
            it = self.by.get(r["id"])
            if it is None:
                it = self._row(r)
                added.append((it, r))
            elif not it.get("decision"):
                k = kind_of(r, it)
                ST.set_types([it], list(dict.fromkeys(ST.types_of(it) + [k])))
                it.update(decision="Keep", lm=_LM[k], draft="", draft_cf="")
            for f, (x, _shown) in vals[r["n"]].items():
                if f in held[r["n"]]:
                    continue
                if f == "section":
                    self._into(it, [new[y[1]] if isinstance(y, tuple) else y for y in x], copies, with_)
                elif f.startswith("own:"):
                    it.setdefault("own", {})[_heading(f[4:])] = x
                else:
                    it[f] = x
        if added:
            M.items += [it for it, _r in added]
            C.assign_ids(M.items)
            if self.file not in S.setdefault(BOOKS, []):
                S[BOOKS].append(self.file)
            S.setdefault(KEY, {}).update({it["id"]: {"file": self.file, "row": r["n"]} for it, r in added})
        M.log("matrix", f"their matrix brought in from {self.file}: {len(on)} row{_pl(len(on))}, {len(added)} added")
        return {"rows": len(on), "added": len(added), "sections": len(new)}

    def _row(self, r):
        """Their row as a requirement of ours, until the customer's own words are found."""
        k = kind_of(r)
        it = {f: "" for f in C.FIELD.values() if f not in ("hlevel", "base", "cl")}
        ref = r.get("ref", "")
        it.update(text=r["text"], file=self.file, loc=f"From their matrix, row {r['n']}", page=None, compound=False, key=C.text_key(r["text"]),
                  decision="Keep", lm=_LM[k], type={"instruction": "Instruction", "evaluation": "Evaluation"}.get(k, "Requirement"),
                  section=ref if re.fullmatch(r"(?=.*\d)[\w.\-()]{1,24}", ref) else "")
        it["section_title"] = "" if it["section"] else ref
        it[ST.FIELD] = k
        return it

    def _followers(self):
        """{lead's id: what goes with it}: supporting text and an M that goes with it."""
        out = {}
        for x in self.M.items:
            ids = C.cf_ids(x.get("context_for", "")) if x.get("decision") == "Context" else [x["goes_with"]] if x.get("goes_with") else []
            for i in ids:
                out.setdefault(i, []).append(x)
        return out

    def _into(self, it, labs, copies, with_):
        """The piece into its section (the first), and copies in any others; what goes with it follows, as in Shred."""
        S = SD.setup_of(self.M)
        was = [x for x in dict.fromkeys([it.get("map") or ""] + copies.get(it.get("id"), [])) if x]
        for lab in was:
            for k in ("order", "copies"):
                if lab in S[k]:
                    S[k][lab] = [i for i in S[k][lab] if i != it["id"]]
        it["map"] = labs[0]
        for lab in labs[1:]:
            if not it.get("id"):
                it["id"] = self._id(it)
            S["copies"].setdefault(lab, []).append(it["id"])
        for x in with_.get(it.get("id"), ()):
            if not x.get("map") or x["map"] in was:
                x["map"] = labs[0]

    def _id(self, it):
        """An ID now, for a new row that goes in two sections."""
        C.assign_ids(self.M.items + self.__dict__.setdefault("_early", []) + [it])
        self._early.append(it)
        return it["id"]


def _heading(h):
    """Their heading as a column of ours: never the name of one the app writes."""
    import matrixlive as ML
    return f"{h} (theirs)" if h in C.FIELD or h in ML.HELD_COLS else h


def keep_copy(path, effort_path):
    """A dated copy of their file with the effort, beside the matrix versions. Returns its path ("" when it could not be kept)."""
    import diag
    import effortfolders as EF
    try:
        folder = os.path.join(EF.root(effort_path), "Matrix Versions")
        os.makedirs(folder, exist_ok=True)
        stem, ext = os.path.splitext(os.path.basename(path))
        base = f"{stem} (theirs, {datetime.date.today():%Y-%m-%d})"
        dst, k = os.path.join(folder, base + ext), 2
        while os.path.exists(dst):
            dst = os.path.join(folder, f"{base} {k}{ext}"); k += 1
        shutil.copyfile(path, dst)
        return dst
    except OSError:
        diag.swallowed()
        return ""
