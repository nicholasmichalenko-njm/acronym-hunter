"""The redlines of one document while they are made (4.354.0, RL-A, open item 275; claude/stationkeeper-redlining-in-the-
app-direction-2026-11-25.md, "The first release").

Keeper   the effort's redlines as the workbook holds them (redlinesbook). Each change is written at once. While the
         workbook is open in Excel the change waits in the effort's working folder and is written when the file is free.
Work     one document: its words (redlinedoc, or redlinesheet for Excel), its redlines in page order, add, edit, remove,
         undo, export, and whether the last copy to send is out of date.

A row's hidden ID says where its words are, so the app needs no copy of its own: "RL1-<group>-<n>-<start>-<end>-<check>-
<paragraph>", or "RX1-...-<cell>-<sheet>" for Excel. The check is of the words with a few letters around them: when the
Word copy was made again the redline is found by it, or by its words when they are there once, else it is listed as not
placed. Rules only (No AI); nothing leaves the PC; no Qt."""
import json, os, re, zipfile, zlib

import diag
import redlinedoc as RD
import redlineexcept as EX
import redlinemarks as RM
import redlinesbook as RB
import redlinesheet as RS
import redlinewrite as RW
import workspace as W

WAIT = "redlines_waiting.json"                   # formats.py "redlines waiting"
NAMES = "redline_names"                          # {document id: the name its rows carry}
STATE = "redline_documents"                      # the effort's setting: each document's last exports and what was read in
AROUND = 12
PICTURE = "(a picture)"
TAKES_COMMENT = "A picture takes a comment only."
TWICE = "Those words already have a redline. Edit it, or take it off first."


class Keeper:
    def __init__(self, path, owner, ws, who, made_by=""):
        self.path, self.owner, self.ws, self.who, self.made_by = path, owner, ws, who, made_by
        got = W.read_json(ws.p(WAIT), {}) or {}
        self.why = ""                                      # why the last save waits: "open" or "newer"
        self.puts, self.drops = dict(got.get("put") or {}), list(got.get("drop") or [])

    @property
    def waiting(self):
        return len(self.puts) + len(self.drops)

    def rows(self):
        """Every row, with the changes that still wait."""
        gone, out, seen = set(self.drops), [], set()
        for r in RB.read(self.path):
            i = str(r[RB.ID])
            seen.add(i)
            if i not in gone:
                out.append(dict(r, **self.puts.get(i, {})))
        return out + [dict({c: "" for c in RB.COLS}, **r) for i, r in self.puts.items() if i not in seen and i not in gone]

    def change(self, put=(), drop=()):
        for r in put:
            self.puts[r[RB.ID]] = dict(self.puts.get(r[RB.ID], {}), **r)
            self.drops = [i for i in self.drops if i != r[RB.ID]]
        for i in drop:
            self.puts.pop(i, None)
            self.drops.append(i)
        self.flush()

    def flush(self):
        """Writes what waits. True when nothing waits any more."""
        if not self.waiting:
            return True
        try:
            RB.write(self.path, self.owner, list(self.puts.values()), self.drops, self.made_by, self.who)
        except (RB.Locked, RB.Newer) as e:
            self.why = "newer" if isinstance(e, RB.Newer) else "open"
            self._hold()
            return False
        except OSError:
            self._hold()
            raise
        self.puts, self.drops = {}, []
        self._hold()
        return True

    def _hold(self):
        p = self.ws.p(WAIT)
        if self.waiting:
            self.ws._put(p, {"format": 1, "put": self.puts, "drop": self.drops})
        elif os.path.isfile(p):
            os.remove(p)


def _rows_sum(rows):
    """The redlines of a document as the workbook has them, comments left out, in one short sum. The ID's own place in
    the words counts, its group does not (each version's are new)."""
    return _sum(repr(sorted((re.sub(r"^R[LX]1-[^-]*-\d+-", "", str(r[RB.ID])), r[RB.MARK], str(r[RB.THEIRS]), str(r[RB.OURS])) for r in rows if r[RB.MARK] != "Comment")))


def number(r):
    """The version a row belongs to."""
    try:
        return max(1, int(float(r[RB.VERSION] or 1)))
    except (TypeError, ValueError):
        return 1


def is_gone(r):
    return str(r[RB.REPLACED]).strip().upper() == "TRUE"


def _rows_of(rows, name, version=1):
    return [r for r in rows if str(r[RB.DOC]).strip() == name and number(r) == version and r[RB.MARK] in RB.CHOICES[RB.MARK]]


def sent(keeper):
    """Without opening a document: name -> {"last": its last copy to send or None, "stale": redlines changed since, "rows":
    how many redlines it has, comments left out}."""
    rows, states = keeper.rows(), keeper.ws.get(STATE) or {}

    def of(name):
        every = [number(r) for r in rows if str(r[RB.DOC]).strip() == name] + [v["n"] for v in (states.get(name) or {}).get("versions") or []]
        mine = _rows_of(rows, name, max(every, default=1))
        last = next((x for x in reversed((states.get(name) or {}).get("exports") or []) if x["kind"] == "plain"), None)
        return {"last": last, "stale": last is not None and last.get("rows") != _rows_sum(mine),
                "rows": sum(1 for r in mine if r[RB.MARK] != "Comment")}
    return of


def named(keeper, doc_id, name):
    """A document renamed in Documents keeps its redlines and what is remembered beside them."""
    known = dict(keeper.ws.get(NAMES) or {})
    was = known.get(doc_id)
    if was == name:
        return
    if was and not any(n == was for i, n in known.items() if i != doc_id):
        put = [{RB.ID: r[RB.ID], RB.DOC: name} for r in keeper.rows() if str(r[RB.DOC]).strip() == was]
        if put:
            keeper.change(put)
        with W.saving(keeper.ws.p("settings.json")):
            every = dict(keeper.ws.get(STATE) or {})
            if was in every:
                every[name] = every.pop(was)
                keeper.ws.set(STATE, every)
    known[doc_id] = name
    keeper.ws.set(NAMES, known)


def _sum(t):
    return f"{zlib.crc32(t.encode('utf-8', 'surrogatepass')):08x}"


def _check(text, s, e):
    return _sum(text[max(0, s - AROUND):s] + "\x01" + text[s:e] + "\x02" + text[e:e + AROUND])


def _word_kind(path):
    """The ending a copy of this Word file needs: a file with macros stays one."""
    with zipfile.ZipFile(path) as z:
        return ".docm" if b"macroEnabled" in z.read("[Content_Types].xml") else ".docx"


class _Text:
    def __init__(self, t):
        self.t = t

    def text(self):
        return self.t


class Work:
    def __init__(self, keeper, name, base, folder, source="", version=1, pages=None):
        """name: the document as Documents names it. base: its prepared Word copy, or the Excel file itself. pages: {paragraph
        number: page} for a document that came from a PDF."""
        self.keeper, self.name, self.base, self.folder = keeper, name, base, folder
        self.source, self.version, self.pages = source or os.path.basename(base), version, pages or {}
        self.excel = base.lower().endswith(RS.EXCEL)
        self.doc = RS.Book(base) if self.excel else RD.Doc(base)
        self._undo, self.marks, self.unplaced, self._seen = [], [], [], None
        if not self.excel:
            self._take_found()
        self.refresh()

    # -------------------------------------------------------------- the words
    def text(self, where):
        return self.doc.cell(*where)["text"] if self.excel else self.doc.paras[where].text()

    def place(self, where):
        if self.excel:
            return f"{where[0]}, {where[1]}"
        pg = self.pages.get(where)
        got = self.doc.place(where)
        return f"Page {pg}, {got}" if pg else got

    def order(self, where):
        if self.excel:
            names = [s["name"] for s in self.doc.sheets]
            return (names.index(where[0]) if where[0] in names else len(names), *RS.spot(where[1]))
        return (where,)

    @staticmethod
    def where(m):
        return (m["sheet"], m["cell"]) if "cell" in m else m["para"]

    def after(self, where):
        """A place's words with every redline taken."""
        t = self.text(where)
        return RW.taken([t], [dict(m, para=0) for m in self.marks if self.where(m) == where])[0]

    # -------------------------------------------------------------- the workbook's rows as marks
    def _id(self, group, n, where, s, e):
        c = _check(self.text(where), s, e)
        return f"RX1-{group}-{n}-{s}-{e}-{c}-{where[1]}-{where[0]}" if self.excel else f"RL1-{group}-{n}-{s}-{e}-{c}-{where}"

    def _parse(self, rid):
        m = re.fullmatch(r"R(L|X)1-([0-9a-z]+)-(\d+)-(\d+)-(\d+)-([0-9a-f]{8})-(.+)", str(rid), re.S)
        if not m or (m.group(1) == "X") != self.excel:
            return None
        tail = m.group(7)
        if self.excel:
            cell, _d, sheet = tail.partition("-")
            where = (sheet, cell)
        elif tail.isdigit():
            where = int(tail)
        else:
            return None
        return {"group": m.group(2), "n": int(m.group(3)), "s": int(m.group(4)), "e": int(m.group(5)), "check": m.group(6), "where": where}

    def _has(self, where):
        if self.excel:
            return any(s["name"] == where[0] for s in self.doc.sheets)
        return 0 <= where < len(self.doc.paras)

    def _find(self, row, a):
        """(where, start, end) of a row's words now, or None."""
        words, size = str(row[RB.THEIRS] or ""), a["e"] - a["s"]
        if a["where"] is not None and self._has(a["where"]) and a["e"] <= len(self.text(a["where"])):
            t = self.text(a["where"])
            if _check(t, a["s"], a["e"]) == a["check"] or (size and t[a["s"]:a["e"]] == words):
                return a["where"], a["s"], a["e"]
        if self.excel:
            return None                                # a cell is its own place: words moved to another are not guessed at
        same, near = [], []
        for n, P in enumerate(self.doc.paras):
            t = P.text()
            if size and words and words != PICTURE:
                spots = [x.start() for x in re.finditer(re.escape(words), t)]
            else:
                spots = range(0, len(t) - size + 1)
            for s in spots:
                e = s + (len(words) if size and words and words != PICTURE else size)
                if _check(t, s, e) == a["check"]:
                    same.append((n, s, e))
                elif size and words and words != PICTURE:
                    near.append((n, s, e))
        got = same or (near if len(near) == 1 else [])
        return min(got, key=lambda x: abs(x[0] - (a["where"] or 0))) if got else None

    def _mark(self, row):
        a = self._parse(row[RB.ID])
        spot = self._find(row, a) if a else None
        if spot is None:
            return None
        where, s, e = spot
        m = {"id": str(row[RB.ID]), "kind": row[RB.MARK], "s": s, "e": e, "words": self.text(where)[s:e],
             "new": str(row[RB.OURS] or "") if row[RB.MARK] in ("Insert", "Replace") else "", "note": str(row[RB.ASKED] or ""),
             "author": str(row[RB.BY] or ""), "date": str(row[RB.ON] or ""), "group": a["group"], "state": row[RB.STATE] or "", "from": row[RB.FROM] or ""}
        m.update({"sheet": where[0], "cell": where[1]} if self.excel else {"para": where})
        return m

    def _mine(self):
        return _rows_of(self.keeper.rows(), self.name, self.version)

    def refresh(self):
        """Reads the rows again. True when the page changed."""
        rows = self._mine()
        seen = json.dumps(rows, default=str, sort_keys=True)
        if seen == self._seen:
            return False
        self._seen = seen
        self.marks, self.unplaced = [], []
        for r in rows:
            m = self._mark(r)
            if m is None:
                self.unplaced.append(r)
            else:
                self.marks.append(m)
        self.marks.sort(key=lambda m: (self.order(self.where(m)), m["s"], m["e"]))
        return True

    def _row(self, m, came):
        words = m["words"] if RD.OBJ not in m["words"] else m["words"].replace(RD.OBJ, PICTURE)
        return {RB.ID: m["id"], RB.DOC: self.name, RB.VERSION: self.version, RB.PLACE: self.place(self.where(m)), RB.MARK: m["kind"], RB.FROM: came,
                RB.THEIRS: words, RB.OURS: m["new"], RB.ASKED: m["note"], RB.STATE: RB.OPEN if m["kind"] == "Comment" else RB.ANSWERED,
                RB.BY: m["author"] or self.keeper.who, RB.ON: m["date"] or RB.now()}

    def _take_found(self):
        """Redlines the file came with (a PDF's comments Prepare placed, a Word file already redlined, work done in the
        copy in Word) become rows, once for each file as it stands."""
        sha = _sum_file(self.base)
        st = self.state()
        if st.get("read") == sha or not self.doc.found:
            if st.get("read") != sha:
                self.set_state(read=sha)
            return
        key = lambda r: (r[RB.MARK], str(r[RB.THEIRS]), str(r[RB.OURS]), str(r[RB.ASKED]))   # noqa: E731
        have = [key(r) for r in self._mine()]
        put, groups = [], {}
        for m in self.doc.found:
            g = groups.setdefault(m["group"], _new_group()) if m["group"] else _new_group()
            n = sum(1 for r in put if f"-{g}-" in r[RB.ID])
            row = self._row(dict(m, id=self._id(g, n, m["para"], m["s"], m["e"]), date=m["date"][:16].replace("T", " ")), RB.WORD)
            if key(row) in have:
                have.remove(key(row)); continue
            put.append(row)
        if put:
            self.keeper.change(put)
        self.set_state(read=sha)

    # -------------------------------------------------------------- what is remembered beside the workbook
    def state(self):
        return dict((self.keeper.ws.get(STATE) or {}).get(self.name) or {})

    def set_state(self, **more):
        ws = self.keeper.ws
        with W.saving(ws.p("settings.json")):
            every = dict(ws.get(STATE) or {})
            every[self.name] = dict(every.get(self.name) or {}, **more)
            ws.set(STATE, every)

    # -------------------------------------------------------------- making redlines
    def takes(self, where):
        return self.doc.takes(*where) if self.excel else RS.ALL

    def _span(self, kind, where, s, e):
        """The letters a selection stands for: a number whole, no edge spaces, and a struck word with one space."""
        t = self.text(where)
        if self.excel and self.doc.cell(*where)["kind"] in ("number", "formula"):
            return 0, len(t)
        s, e = max(0, min(s, e)), min(len(t), max(s, e))
        if kind == "Insert":
            return e, e
        while s < e and t[s].isspace():
            s += 1
        while e > s and t[e - 1].isspace():
            e -= 1
        if kind == "Strike" and s < e:
            before, after = t[s - 1:s], t[e:e + 1]         # whole words take one space with them, so two are not left
            if not (before.isalnum() and t[s].isalnum()) and not (after.isalnum() and t[e - 1].isalnum()):
                if after == " " and not self._taken(where, s, e + 1):
                    e += 1
                elif before == " " and not after.isalnum() and not self._taken(where, s - 1, e):
                    s -= 1
        return s, e

    def _taken(self, where, s, e, but=()):
        for m in self.marks:
            if m["kind"] == "Comment" or m["id"] in but or self.where(m) != where:
                continue
            if m["s"] < e and s < m["e"] or s == e and m["s"] < s < m["e"] or m["s"] == m["e"] and s < m["s"] < e:
                return True
        return False

    def add(self, kind, spans, new="", note=""):
        """One redline in each place of a selection. spans: [(where, start, end)]. ValueError in words when one of them
        cannot take it; nothing is made then."""
        picks = []
        for where, s, e in spans:
            if kind not in self.takes(where):
                raise ValueError(self._why(where))
            s, e = self._span(kind, where, s, e)
            if s == e and kind not in ("Insert",) and not (kind == "Comment" and self.excel):
                continue
            if kind in ("Strike", "Replace") and RD.OBJ in self.text(where)[s:e]:
                raise ValueError(TAKES_COMMENT)
            if kind != "Comment" and self._taken(where, s, e):
                raise ValueError(TWICE)
            picks.append((where, s, e))
        new, note = RB.clean(new).strip("\r\n"), RB.clean(note).strip()
        if not picks or kind in ("Insert", "Replace") and not new.strip() or kind == "Comment" and not note:
            return []
        g, out = _new_group(), []
        for n, (where, s, e) in enumerate(picks):
            t = self.text(where)
            k = "Strike" if kind == "Replace" and n else kind       # over two paragraphs: the new words go in once
            mine = new.strip() if k == "Replace" else RM._spaced((_Text(t), e), new.strip()) if k == "Insert" and t else new.strip()
            m = {"id": self._id(g, n, where, s, e), "kind": k, "s": s, "e": e, "words": t[s:e], "new": mine if k in ("Insert", "Replace") else "",
                 "note": note if k == "Comment" else "", "author": self.keeper.who, "date": RB.now(), "group": g}
            m.update({"sheet": where[0], "cell": where[1]} if self.excel else {"para": where})
            out.append(m)
        self._do([self._row(m, RB.PAGE) for m in out], [])
        ids = [m["id"] for m in out]
        return [m for m in self.marks if m["id"] in ids]

    def _why(self, where):
        can = self.takes(where)
        k = self.doc.cell(*where)["kind"] if self.excel else ""
        if can == RS.NOTE:
            return "This cell takes a comment only: Excel keeps its words in another place too."
        return "An empty cell takes Insert or Comment." if k == "blank" else "A number or a formula is redlined whole: Replace, Strike or Comment."

    def group(self, mid):
        """The ids that go together with one: a selection over two paragraphs is one redline in each."""
        g = next((m["group"] for m in self.marks if m["id"] == mid), None)
        return [m["id"] for m in self.marks if m["group"] == g] if g else []

    def _do(self, put, drop):
        now = {str(r[RB.ID]): r for r in self.keeper.rows()}
        back = [now[r[RB.ID]] for r in put if r[RB.ID] in now] + [now[i] for i in drop if i in now]
        self._undo.append((back, [r[RB.ID] for r in put if r[RB.ID] not in now]))
        try:
            self.keeper.change(put, drop)
        finally:
            self.refresh()

    def edit(self, mid, words):
        """New words for a redline: ours, or a comment's own."""
        m = next((m for m in self.marks if m["id"] == mid), None)
        words = RB.clean(words).strip()
        if m is None or not words or m["kind"] == "Strike":
            return False
        if m["kind"] == "Comment":
            put = [{RB.ID: i, RB.ASKED: words} for i in self.group(mid)]
        else:
            t = self.text(self.where(m))
            new = words if m["kind"] == "Replace" else RM._spaced((_Text(t), m["e"]), words) if t else words
            put = [{RB.ID: mid, RB.OURS: new, RB.STATE: RB.ANSWERED}]
        self._do(put, [])
        return True

    def remove(self, mid):
        ids = self.group(mid)
        if ids:
            self._do([], ids)
        return ids

    def remove_row(self, rid):
        """Takes off a redline whose words are gone from the copy."""
        self._do([], [str(rid)])

    def can_undo(self):
        return bool(self._undo)

    def undo(self):
        if not self._undo:
            return False
        put, drop = self._undo.pop()
        try:
            self.keeper.change(put, drop)
        finally:
            self.refresh()
        return True

    # -------------------------------------------------------------- the copies
    def signature(self, comments=False):
        ms = [(m["kind"], self.order(self.where(m)), m["s"], m["words"], m["new"], m["note"] if comments else "")
              for m in self.marks if comments or m["kind"] != "Comment"]
        return _sum(repr(ms) + repr(len(self.unplaced)))

    def stale(self):
        """Whether the redlines changed after the last copy to send. None when there is no such copy."""
        last = self.last()
        return None if last is None else last.get("signature") != self.signature()

    def last(self, kind="plain"):
        return next((x for x in reversed(self.state().get("exports") or []) if x["kind"] == kind), None)

    def export(self, kind="plain", color=None):
        import redlineprep as RP
        W.make_folder(self.folder)
        ext = os.path.splitext(self.base)[1].lower() if self.excel else _word_kind(self.base)
        out = RP._unused(os.path.join(self.folder, RW.out_name(self.source, kind, ext=ext)))
        color = color or self.state().get("color") or RW.RED
        if self.excel:
            res = RS.plain(self.base, self.marks, out, color)
        else:
            res = RW.plain(self.base, self.marks, out, color) if kind == "plain" else RW.tracked(self.base, self.marks, out)
        res["not_placed"] = list(res["not_placed"]) + self.unplaced
        rec = {"path": os.path.basename(out), "kind": kind, "at": RB.now(), "signature": self.signature(kind == "tracked"), "rows": _rows_sum(self._mine()), "color": color,
               "errors": len(res.get("errors") or ()), "leaves_out": len(res.get("leaves_out") or ()), "differences": len(res["differences"]),
               "not_placed": len(res["not_placed"])}
        self.set_state(exports=(self.state().get("exports") or [])[-49:] + [rec])
        diag.activity("redline_exported", kind=kind, n=res["made"])
        return res

    def exceptions(self):
        """The exceptions table's rows (redlineexcept.COLS), from the redlines."""
        out = []
        for m in self.marks:
            where = self.where(m)
            if self.excel:
                num, head = where[1], where[0]
            else:
                b, head = self.doc.blocks[where], self.doc.heading(where)
                num = b["label"] if b["label"] not in ("", "\u2022") else RD.typed(b["text"]) or EX.number_of(head)
            out.append({"Number": num, "Original text": m["words"].replace(RD.OBJ, PICTURE), "Our text": m["new"],
                        "Kind": {"Strike": "Deleted", "Insert": "Inserted", "Replace": "Replaced"}.get(m["kind"], m["kind"]), "Author": m["author"],
                        "Date": m["date"][:10], "Comment": m["note"], "Heading": head})
        return out


def _new_group():
    return os.urandom(5).hex()


def _sum_file(p):
    import redlinecopy as RC
    return RC._sha(p)


def pages_of(doc, side):
    """{paragraph number: page} of a prepared copy, from what Prepare kept about its paragraphs."""
    norm = lambda t: "".join((t or "").split()).casefold()   # noqa: E731
    src = [(norm(p.get("text")), p.get("page") or 0) for p in (side or {}).get("paragraphs") or []]
    if not any(pg for _t, pg in src):
        return {}
    out, at, page = {}, 0, 0
    for b in doc.blocks:
        t = norm(b["text"].replace(RD.OBJ, ""))
        if t:
            k = next((k for k in range(at, min(len(src), at + 60)) if t in src[k][0] or src[k][0] and src[k][0] in t), None)
            if k is not None:
                at, page = k, src[k][1]
        if page:
            out[b["n"]] = page
    return out
