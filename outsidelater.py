"""A customer document shredded after their matrix started ours (4.366.0, open item 293, OX-2): the rows still marked From
their matrix, matched with the customer's pieces as outsideplan.Plan matches a file's rows. A row that is found takes the
customer's exact words, page and place and keeps its section, owner, status and notes; one that is not found stays,
marked, until the person keeps it or takes it out. Rules only; nothing leaves the PC."""
import compliance as C
import setupdoc as SD
import shredtypes as ST
from counted import s as _pl
from outsideplan import KEY, WORDS, Plan, _cut, _unmark, theirs, words


class Later(Plan):
    """The rows still marked From their matrix, beside the customer's pieces."""

    def __init__(self, M):
        marks = theirs(M)
        self.mine = {it["id"]: it for it in M.items if it["id"] in marks}
        rows = [{"n": i, "text": it["text"], "ref": it.get("section") or it.get("section_title", ""), "type": it.get("lm", ""), "source": "",
                 "places": (), "owner": "", "status": "", "notes": "", "own": {}} for i, it in self.mine.items()]
        super().__init__(M, rows)

    def _offered(self, it, marks):
        import matrixlive as ML
        return it["id"] not in marks and it.get("file") != ML.TYPED

    def _once(self, rows):
        return [dict(r, words=words(r["text"]), cut=_cut(r["text"])) for r in rows]

    def _join(self, first, r, _same=False):
        """Two of their rows in one piece: the second waits to be looked at."""
        r.update(group="new", why=f"The same piece as {first['n']}.")
        self.over.append(r)

    def _match(self, P, old):
        self.over = []
        super()._match(P, old)
        self.rows += self.over
        for r in self.rows:
            r["on"] = r["group"] == "match" and not r["lock"]

    def count(self):
        return sum(1 for r in self.rows if r["on"] and r["id"])

    def _theirs(self, r):
        """What the piece already has, beside the row's: the row's stays unless it is taken."""
        it = self.by[r["id"]]
        copies = self._copies()
        out = {}
        for f in list(WORDS) + ["own:" + h for h in it.get("own") or ()]:
            v = self._ours(it, f, copies)
            if v:
                out[f] = (v, "; ".join(v) if isinstance(v, list) else v)
        return out

    def _clash(self, r, _it, copies):
        return super()._clash(r, self.mine[r["n"]], copies)

    def apply(self, R, used=()):
        """The rows ticked take the customer's words, page and place. used: the pieces' ids something outside the matrix
        names (a capture); such a piece keeps its id, else the row keeps its own."""
        return self._undoable(R, "match their rows with the customer's documents", lambda: self._absorb(set(used)))

    def _absorb(self, used):
        M = self.M
        copies = self._copies()
        ids, gone = {}, set()
        for r in self.rows:
            if not (r["on"] and r["id"]):
                continue
            row, it = self.mine[r["n"]], self.by[r["id"]]
            clash = self._clash(r, it, copies)
            take = {f for f in clash if (r["n"], f) in self._take}
            full = dict(it, decision="Keep", draft="", draft_cf="", context_for="")
            for f in ("owner", "status", "notes", "map", "lm", ST.FIELD, "response_page", "goes_with"):
                if row.get(f) and ("section" if f == "map" else f) not in take:
                    full[f] = row[f]
            own = {**(it.get("own") or {}), **{h: v for h, v in (row.get("own") or {}).items() if "own:" + h not in take}}
            if own:
                full["own"] = own
            if "section" in take:                     # the row leaves the sections it was in
                for lst in SD.setup_of(M)["copies"].values():
                    if row["id"] in lst:
                        lst.remove(row["id"])
            old, new = (row["id"], it["id"]) if it["id"] in used else (it["id"], row["id"])
            full["id"] = new
            ids[old] = new
            gone.add(id(row))
            it.clear(); it.update(full)
        M.items[:] = [it for it in M.items if id(it) not in gone]
        self._follow(ids)
        _unmark(M, [r["n"] for r in self.rows if r["on"] and r["id"]])
        M.log("matrix", f"{len(ids)} row{_pl(len(ids))} from their matrix found in the customer's documents")
        return {"rows": len(ids)}

    def _follow(self, ids):
        """Everything in the matrix that named the id that went names the one that stayed."""
        import quickcarry as QC
        M = self.M
        for it in M.items:
            for f in ("context_for", "draft_cf", "goes_with", "links"):
                if isinstance(it.get(f), str) and it[f]:
                    it[f] = C.join_ids(ids.get(i, i) for i in C.cf_ids(it[f]))
        marks = SD.setup_of(M).get(KEY)
        S = QC.remap({k: v for k, v in SD.setup_of(M).items() if k != KEY}, ids)
        for k in ("order", "copies"):
            S[k] = {lab: list(dict.fromkeys(lst)) for lab, lst in S[k].items()}
        where = {it["id"]: it.get("map") for it in M.items}
        S["copies"] = {lab: [i for i in lst if where.get(i) != lab] for lab, lst in S["copies"].items()}
        M.setup = dict(S, **({KEY: marks} if marks is not None else {}))


def found(M):
    """{"rows": how many are still marked, "found": how many of them are in the documents shredded}, or None when there
    is nothing to say: none marked, or no customer document shredded."""
    if not theirs(M):
        return None
    P = Later(M)
    return None if P.starting else {"rows": len(P.rows), "found": len(P.groups()["match"])}
