"""Every reviewer's comments on one of our drafts, in one list, with a decision on each (4.359.0, RL-C, open item 275;
claude/stationkeeper-redlining-in-the-app-direction-2026-11-25.md, "RL-C"; his picks 2026-12-27: "Accepted edits go into
one Word copy", "Keep it as To Do until marked done").

Reviews(rec, doc, name, versions, at)   the comments on a draft as one of its versions shows them. versions: Documents'
                    own, oldest first, each {"id", "label", "path"}; at: a version's id, None: the newest
  .add_copy(path)   a reviewer's marked-up copy, read and added: {"added", "had", "same", "who", "found", "lost", "edits"}
  .rows()           in page order, those whose words are gone last. Beside what the record holds: "at" [(paragraph, start,
                    end)] or None, "copy" the copy it came in, "from" the draft it was made on when that is another one
  .groups()         the rows, those on the same words together
  .decide(id, what) Accept, Reject, Done or "" (open again); .undo()
  .state(row)       To Decide, Accepted, To Do, Done or Rejected

The comments are in the reviewer comment record the app already has (dispositions, "review_comments"); the copies they came
in are listed beside it (COPIES). A place is never kept: it is found by its words each time, so a comment goes along to the
next draft. A comment is on the draft it was added or decided on, and, while it is not decided or is To Do, on the newest.
Rules only (No AI); nothing leaves the PC; no Qt."""
import copy as _copy, datetime, getpass, hashlib, os, uuid

import dispositions as DP
import redlinedoc as RD
import redlinemarks as RM
import reviewplace as PL
import reviewread as RR

COPIES = "review_copies"
OPEN, YES, TODO, DONE, NO = "To Decide", "Accepted", "To Do", "Done", "Rejected"
LIKE = 0.3                                       # the least share of a copy's words that are in the draft it is a copy of
SAYS = {"Strike": "Take out: {words}", "Replace": "Replace: {words} | With: {new}", "Insert": "Insert: {new}", "Comment": ""}


def _sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def said(x):
    """A comment in one line, as the older list and its log show it."""
    t = SAYS[x["kind"]].format(words=" ".join(x["words"].split()), new=" ".join(x["new"].split()))
    return ". ".join(y for y in (t, x["note"]) if y)


def _key(x):
    """What makes two comments one: the same reviewer's same mark on the same words, in two of their copies."""
    return "|".join((x["author"], x["kind"], x["date"], PL.norm(x["words"]), " ".join(x["new"].split()), " ".join(x["note"].split()),
                     PL.norm(x["before"])[-20:], PL.norm(x["after"])[:20]))


class _Text:
    def __init__(self, t):
        self.t = t

    def text(self):
        return self.t


class Reviews:
    def __init__(self, rec, doc, name, versions, at=None, who=None, copies=""):
        self.rec, self.doc_id, self.name, self.versions = rec, doc, name, list(versions)
        self.who, self.pages = who, copies                      # pages: where the page copies of scanned PDFs are kept
        ids = [v["id"] for v in self.versions]
        self.i = ids.index(at) if at in ids else len(ids) - 1
        self.look_only = self.i < len(ids) - 1
        self.version = self.versions[self.i]
        self._docs, self._undo, self._places = {}, [], {}
        self.doc = self._doc(self.version)
        self.texts = [q.text() for q in self.doc.paras]
        self.finder = PL.Finder(self.texts)
        self._rows = None

    def _doc(self, v):
        """A version's words (redlinedoc.Doc), read once; None when its file is not a Word file on this PC."""
        if v["id"] not in self._docs:
            path = v.get("path") or ""
            self._docs[v["id"]] = RD.Doc(path) if path.lower().endswith(RR.WORD) and os.path.isfile(path) else None
        return self._docs[v["id"]]

    # -------------------------------------------------------------- the record
    def _mine(self):
        return [c for c in DP.items(self.rec) if c.get("source") == DP.MARKUP and c.get("doc") == self.doc_id]

    def copies(self):
        return [c for c in self.rec.data.get(COPIES) or [] if c.get("doc") == self.doc_id]

    def _nth(self, vid):
        return next((i for i, v in enumerate(self.versions) if v["id"] == vid), -1)

    def _here(self, c):
        on = [self._nth(x) for x in c.get("on") or []]
        return self.i in on or (max(on, default=-1) < self.i and self.state(c) in (OPEN, TODO))

    def rows(self):
        if self._rows is None:
            by, out = {c["id"]: c for c in self.copies()}, []
            for c in self._mine():
                if self._here(c):
                    came = by.get((c.get("copies") or [""])[0]) or {}
                    out.append(dict(c, at=self._place(c), copy=came, **{"from": came.get("made_on", "") if came.get("ver") != self.version["id"] else ""}))
            self._rows = sorted(out, key=lambda x: (x["at"] is None, x["at"][0] if x["at"] else (0, 0, 0)))
        return self._rows

    def get(self, cid):
        return next((x for x in self.rows() if x["id"] == cid), None)

    def _place(self, c):
        """Where a comment's words are in this draft, looked for once: neither changes while the draft is open."""
        if c["id"] not in self._places:
            self._places[c["id"]] = self._find(c)
        return self._places[c["id"]]

    def _find(self, c):
        at = self.finder.place(c)
        if at and c["kind"] == "Strike" and c.get("pdf") and len(at) == 1:      # a word crossed out on a PDF takes its space along
            n, s, e = at[0]
            q = _Text(self.texts[n])
            if s < e and RM._whole((q, s), (q, e)):
                (_q, s), (_q, e) = RM._with_space((q, s), (q, e))
                at = [(n, s, e)]
        return at

    @staticmethod
    def state(c):
        d = c.get("disposition") or ""
        if d == "Accept":
            return TODO if c.get("kind") == "Comment" else YES
        return {"Done": DONE, "Reject": NO}.get(d, OPEN)

    def new_words(self, x):
        """An edit's new words as they go in: an insert made on a PDF is spaced where it meets a word."""
        if x["kind"] == "Insert" and x.get("pdf") and x["at"]:
            n, s, _e = x["at"][0]
            return RM._spaced((_Text(self.texts[n]), s), x["new"].strip())
        return x["new"]

    # -------------------------------------------------------------- the same words
    @staticmethod
    def _touch(a, b):
        """Whether two comments are on the same words."""
        if not a["at"] or not b["at"] or a.get("near") or b.get("near"):
            return False
        for n, s, e in a["at"]:
            for m, t, f in b["at"]:
                if n != m:
                    continue
                if s < e and t < f and s < f and t < e:
                    return True
                if s == e and t == f and s == t:
                    return True
                if (s == e and t < s < f) or (t == f and s < t < e):
                    return True
        return False

    def groups(self):
        out = []
        for x in self.rows():
            g = next((g for g in out if x["at"] and any(self._touch(x, y) for y in g)), None)
            if g:
                g.append(x)
            else:
                out.append([x])
        return out

    def counts(self):
        st = [self.state(x) for x in self.rows()]
        return {"all": len(st), "open": st.count(OPEN), "todo": st.count(TODO), "lost": sum(1 for x in self.rows() if x["at"] is None),
                "same": sum(1 for g in self.groups() if len(g) > 1)}

    def people(self):
        return list(dict.fromkeys(x["author"] for x in self.rows()))

    # -------------------------------------------------------------- deciding
    def _keep(self, ids, copies=False):
        """What Undo puts back: these comments as they are now, and the copies when one is being added."""
        self._undo.append(({i: _copy.deepcopy(DP.get(self.rec, i)) for i in ids}, _copy.deepcopy(self.rec.data.get(COPIES) or []) if copies else None))

    def can_undo(self):
        return bool(self._undo)

    def undo(self):
        if not self._undo:
            return False
        self._fresh()
        was, copies = self._undo[-1]
        kept = []
        for c in self.rec.data.get(DP.KEY, []):
            if c.get("id") not in was:
                kept.append(c)
            elif was[c["id"]] is not None:
                kept.append(was[c["id"]])
        self.rec.data[DP.KEY] = kept
        if copies is not None:
            self.rec.data[COPIES] = copies
        self._save()
        self._undo.pop()                                      # only now: one that could not be saved can be tried again
        return True

    def _fresh(self):
        """The record as it is on disk now: another page may have saved to it since."""
        self.rec.load(); self._rows = None

    def _save(self, kept=False):
        """kept: this is a change _keep noted for Undo. A save that is refused leaves the list and Undo as they were."""
        try:
            self.rec.save()
        except OSError:
            if kept:
                self._undo.pop()
            self._fresh()
            raise
        self._rows = None

    def clashes(self, x):
        """The comments that cannot stay as they are when an edit is accepted: another edit on its words, and another
        reviewer's undecided note that is on nothing but its words."""
        out = []
        for y in self.rows():
            if y["id"] == x["id"] or not self._touch(x, y):
                continue
            if y["kind"] != "Comment":
                if self.state(y) in (OPEN, YES):
                    out.append(y)
            elif self.state(y) == OPEN and y["author"] != x["author"] and self._mostly(y, x):
                out.append(y)
        return out

    @staticmethod
    def _mostly(note, edit):
        """Whether at least half of what a note is on goes with the edit."""
        size = sum(e - s for _n, s, e in note["at"])
        on = sum(max(0, min(e, f) - max(s, t)) for n, s, e in note["at"] for m, t, f in edit["at"] if n == m)
        return size > 0 and on * 2 >= size

    def decide(self, cid, what="", reason=None, owner=None):
        """Accept, Reject, Done, or "" to open it again. '' when saved, else why not."""
        self._fresh()
        x = self.get(cid)
        if x is None:
            return "This comment is not on the list any more."
        if what == "Done" and x["kind"] != "Comment":
            what = "Accept"
        also = self.clashes(x) if what == "Accept" and x["kind"] != "Comment" and x["disposition"] != "Accept" else []
        back = [y for y in self.rows() if y.get("for") == cid] if what not in ("Accept", "Done") else []
        self._keep([cid] + [y["id"] for y in also + back])
        if reason is None and (what != x["disposition"]):
            reason = ""                                       # a reason belongs to the decision it was given for
        why = self._set(cid, what, reason, owner)
        for y in also:
            self._set(y["id"], "Reject", f"{x['author']}'s edit accepted instead", None, cid)
        for y in back:
            self._set(y["id"], "", "", None)
        self._save(kept=True)
        return why

    def _set(self, cid, what, reason, owner, instead=""):
        why = DP.set_disposition(self.rec, cid, what, reason=reason, owner=owner, who=self.who, save=False)
        c = DP.get(self.rec, cid)
        if instead:
            c["for"] = instead
        else:
            c.pop("for", None)
        if self.version["id"] not in c["on"]:
            c["on"].append(self.version["id"])
        return why

    def give(self, cid, owner):
        """Who does it, on a note that is To Do."""
        self._fresh()
        self._keep([cid])
        DP.get(self.rec, cid)["owner"] = " ".join((owner or "").split())[:80]
        self._save(kept=True)

    # -------------------------------------------------------------- a marked-up copy
    def best(self, texts):
        """(the version a copy was made on, how much of the copy is in it)"""
        got = [(round(PL.alike([q.text() for q in d.paras], texts), 3), i) for i, d in ((i, self._doc(v)) for i, v in enumerate(self.versions)) if d is not None]
        return (self.versions[max(got)[1]], max(got)[0]) if got else (self.version, 0.0)

    def read(self, path):
        """A reviewed copy read and fitted to its draft; nothing is kept yet. ValueError in words when it cannot be one."""
        ours = [m for v in self.versions if self._doc(v) is not None for m in self._doc(v).found]
        got = RR.read(path, ours=ours, copies=self.pages)
        if not got["items"]:
            raise ValueError(f"{os.path.basename(path)} has no comments" + (" or tracked changes" if got["kind"] != "PDF" else "") + " in it, so there is nothing to add.")
        got["ver"], got["like"] = self.best(got["texts"])
        if got["like"] < LIKE:
            raise ValueError(f"{os.path.basename(path)} does not look like a copy of {self.name}: most of its words are not in it.")
        got["edits"] = self._edits(got) if got["kind"] != "PDF" else []
        return got

    def _edits(self, got):
        """[{"place", "was", "now"}] where the copy's own words are not the draft's: typed with Track Changes off."""
        import redlineversions as RV
        d = self._doc(got["ver"])
        _pairs, edits = RV._lines([q.text() for q in d.paras], got["texts"])
        return [{"place": d.place(b) if b is not None else "", "was": was, "now": now} for _a, b, was, now in edits]

    def had(self, path):
        """The copy already added that is this very file, or None."""
        sha = _sha(path)
        return next((c for c in self.copies() if c.get("sha") == sha), None)

    def add_copy(self, path, got=None, kept="", name=""):
        """got: what read gave; kept: the file kept in the effort (a name in its folder); name: the file's own name."""
        self._fresh()
        name = name or os.path.basename(path)
        if self.had(path) is not None:
            return {"added": 0, "had": 0, "same": True, "who": [], "found": 0, "lost": 0, "edits": 0, "from": "", "copy": self.had(path)["id"]}
        got = got or self.read(path)
        ver, cid = got["ver"], uuid.uuid4().hex[:10]
        info = {"id": cid, "doc": self.doc_id, "name": self.name, "file": name, "kept": kept, "kind": got["kind"], "sha": _sha(path), "ver": ver["id"],
                "made_on": ver["label"], "edits": got["edits"][:200], "added": datetime.datetime.now().isoformat(timespec="minutes"),
                "by": self.who or getpass.getuser(), "who": list(dict.fromkeys(x["author"] for x in got["items"]))}
        have = {}
        for c in self._mine():
            have.setdefault(_key(c), []).append(c["id"])
        stage = (self.rec.stage() or {}).get("name") or ""
        new, old = [], []
        for x in got["items"]:
            k = _key(x)
            if have.get(k):
                old.append(have[k].pop(0))
            else:
                new.append(x)
        self._keep(old, copies=True)
        self.rec.data.setdefault(COPIES, []).append(info)
        for i in old:
            DP.get(self.rec, i)["copies"].append(cid)
        newest, ids = self.versions[-1]["id"], []
        for n, x in enumerate(new):
            at = self.finder.place(x)
            ids.append(DP.add(self.rec, stage, said(x) or "Comment", author=x["author"], where=self.doc.place(at[0][0]) if at else "", source=DP.MARKUP, file=name,
                              save=False, sig=f"{cid}|{n}", doc=self.doc_id, copies=[cid], on=[newest], pdf=got["kind"] == "PDF",
                              **{k: x[k] for k in ("kind", "words", "new", "note", "date", "page", "near", "before", "after", "rel")}))
        self._undo[-1][0].update(dict.fromkeys(ids))
        self._save(kept=True)
        at = [self.get(i)["at"] for i in ids if self.get(i)]
        return {"added": len(ids), "had": len(old), "same": False, "who": info["who"], "found": sum(1 for a in at if a), "lost": sum(1 for a in at if a is None),
                "edits": len(info["edits"]), "from": ver["label"] if ver["id"] != newest else "", "copy": cid}
