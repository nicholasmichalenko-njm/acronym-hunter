"""4.183.0 (ER3): the effort's acronyms in the effort's workbook
(claude/stationkeeper-the-record-and-the-app-direction.md, "The effort workbook"; Nicholas's card answer of 2026-12-11
11:48 MT: "An Acronyms tab, old file retired"; his words of 12:07 MT: the customer's lists "should probably be tabs in
the same Excel file that's holding the acronyms for the effort").

Three kinds of tab, beside the ones effortbooktabs writes:
- Acronyms: one row a term, the effort's list. The app keeps its own copy (effort.store) and the tick merges the two a
  row at a time, as it does the other tabs. A term typed under the table is in the list; a row taken out leaves it.
  The last four columns (where it was found and when) are the app's: it fills them and does not read them.
- Decisions: one row for each decision made on one place: a flag (acrflags) or a place left out of the finds
  (workspace.instance_excludes). A flag can be typed with a term and a note; a place left out needs its place.
- Customer list ...: each of the customer's own lists is a tab whose name starts "Customer list", with Term,
  Definition and Source. The app writes one once, when the list is added in the app, and after that only reads it: a
  tab added or changed in Excel is taken; a tab removed in Excel is held (the list stays in use) until someone
  removes the list in the app or puts the tab back.

source(ws, effort_path) -> what the tick needs ({"list", "ws", "dirty", "said"}), or None while the old Effort List
is open in Excel; customer(ws, st, have) -> (lists, changed, said, {"write", "drop"}).
Standard library and openpyxl. Rules only (No AI); nothing leaves the PC; no Qt."""
import datetime, hashlib, os, re

import effort as E
from effortbooktabs import LIMIT, Tab, _blank, _list, _pick, words

ACRONYMS, DECISIONS, CUSTOMER = "Acronyms", "Decisions", "Customer list"
LEFT = "Left out here"
CUST_COLS = ("Term", "Definition", "Source")
_BAD_TAB = re.compile(r"[\[\]:*?/\\']")
_TERM_HDR = ("term", "terms", "acronym", "acronyms", "abbreviation", "abbreviations")
_DEF_HDR = ("definition", "definitions", "meaning", "meanings", "description", "spelled out", "stands for")


def _by(ctx):
    return f" (last saved by {ctx['by']})" if ctx.get("by") else ""


def _v(v):
    return words(v, LIMIT)


# ------------------------------------------------------------------ Acronyms
class _Acronyms(Tab):
    name, key, table, one = ACRONYMS, "acronyms", "EffortAcronyms", "term"
    cols = ("Term", "Definition", "Type", "Alt forms", "Status", "Notes", "Source", "Customer document", "Customer wording",
            "Other definitions", "Used in volumes", "First use", "Found in", "First found", "Last found", "Scan status")
    fields = ("term", "definition", "type", "alts", "status", "notes", "source", "doc", "wording", "others", "volumes", "first_use")
    FILLED = ("Found in", "First found", "Last found", "Scan status")       # the app's own: filled, never read
    wrap = ("Definition", "Customer wording")
    COL = dict(zip(fields, cols))

    def items(self, rec, ctx):
        L = (ctx.get("acr") or {}).get("list")
        out = []
        for t in (L.order if L is not None else ()):
            r = L.rows.get(t)
            if r is None:
                continue
            x = {f: _v(r.get(c)) for f, c in self.COL.items()}
            x.update(id=t, term=t, status=r.get("Status") if r.get("Status") in E.STATUSES else E.IN,
                     filled=[_v(r.get(c)) for c in self.FILLED])
            out.append(x)
        return out

    def parse(self, raw, ctx):
        import alt_forms as AF
        term = _v(raw.get("Term"))[:200]
        if not term:
            return None, [("Term", None, "the term as it is written, such as TT&C")]
        status = E.IN
        if not _blank(raw.get("Status")):
            status = _pick(raw.get("Status"), E.STATUSES) or E.OLD_STATUS.get(words(raw.get("Status")).casefold())
            if status is None:
                return None, [("Status", raw.get("Status"), _list(E.STATUSES))]
        x = {f: _v(raw.get(c)) for f, c in self.COL.items()}
        primary, alts = AF.split_term(term)              # "TT&C (TTC)" typed as the term: the term with an alt form
        if alts and primary:
            term, x["alts"] = primary, AF.merge_alts(x["alts"], alts)
        x.update(term=term, status=status, filled=[_v(raw.get(c)) for c in self.FILLED])
        return x, []

    def cells(self, x, ctx):
        L = (ctx.get("acr") or {}).get("list")
        r = L.rows.get(x["term"]) if L is not None else None
        filled = [_v(r.get(c)) for c in self.FILLED] if r is not None else (x.get("filled") or ["", "", "", ""])
        return [x.get(f) or None for f in self.fields] + [v or None for v in filled]

    def order(self, x):
        import acrtypelists as AL                        # 4.227.0: the same A to Z as the Lists tab and the export
        return (AL.sort_key(x["term"], x.get("definition", "")), x["term"])

    def match(self, x):
        return x["term"]

    def label(self, x):
        return x["term"]

    def rules(self, ctx):
        return [("Status", "list", _list(E.STATUSES), tuple(E.STATUSES), True)]

    def _set(self, L, term, x, fields, note):
        import alt_forms as AF
        row = L.rows[term]
        done = [self.COL[f] for f in fields if f not in ("term", "alts") and _v(row.get(self.COL[f])) != x[f]]
        for c, f in ((self.COL[f], f) for f in fields if f not in ("term", "alts")):
            if c in done:
                row[c] = x[f]
        if done:
            L._hist(term, f"changed {', '.join(done)} {note}")
        if "alts" in fields and AF.parse_alts(x["alts"]) != AF.parse_alts(row.get("Alt forms", "")):
            L.set_alts(term, AF.parse_alts(x["alts"]), note=f"alt forms {note}: " + (x["alts"] or "none"))
            done.append("Alt forms")
        return bool(done)

    def add(self, rec, x, who, ctx):
        acr = ctx["acr"]
        L, note = acr["list"], "in the effort's workbook" + _by(ctx)
        if x["term"] in L.rows:                          # typed a second time: the row it has takes what was typed
            got = self._set(L, x["term"], x, [f for f in self.fields if x[f]], note)
        else:
            L.add_or_update(x["term"], change_note=f"added {note}", **{self.COL[f]: x[f] for f in self.fields if f != "alts"})
            if x["alts"]:
                self._set(L, x["term"], x, ["alts"], note)
            got = True
        acr["dirty"] = acr["dirty"] or got
        return got

    def change(self, rec, x, fields, who, ctx):
        acr = ctx["acr"]
        L, note, old = acr["list"], "in the effort's workbook" + _by(ctx), x["id"]
        if old not in L.rows:
            return False
        term, got = old, False
        if "term" in fields and x["term"] != old:
            term = x["term"]
            if term in L.rows:                           # renamed to a term the list has: the two rows become that one
                L.remove(old)
                fields = [f for f in self.fields if x[f]]
            else:
                row = L.rows.pop(old)
                row["Term"] = term
                L.rows[term] = row
                L.order[L.order.index(old)] = term
                L._hist(term, f"was {old}; renamed {note}")
            got = True
        got = self._set(L, term, x, fields, note) or got
        acr["dirty"] = acr["dirty"] or got
        return got

    def remove(self, rec, i):
        return False                                     # needs the list: remove_from does it

    def into(self, rec, old, new, who, ctx):
        acr = ctx["acr"]
        now = {x["id"] for x in new}
        gone = [x["id"] for x in old if x["id"] not in now and x["id"] in acr["list"].rows]
        said = self._count(rec, [x for x in old if x["id"] not in gone], new, who, ctx)
        for t in gone:
            acr["list"].remove(t)
            acr["list"].history[-1][3] = "removed from the list in the effort's workbook" + _by(ctx)
        if gone:
            acr["dirty"] = True
            said = (said or [f"{self.name.lower()}: "]) [:1]
            said[0] += (", " if not said[0].endswith(": ") else "") + f"{len(gone)} removed"
        return said


# ------------------------------------------------------------------ Decisions
def _xid(term, where):
    return "x" + hashlib.sha1(f"{term}\n{where}".encode("utf-8")).hexdigest()[:9]


class _Decisions(Tab):
    name, key, table, one = DECISIONS, "decisions", "EffortDecisions", "decision"
    cols = ("Term", "Decision", "Note", "Where", "The words around it", "Volume", "Section", "Page", "When")
    fields = ("term", "kind", "note", "where", "words")
    FILLED = ("Volume", "Section", "Page", "When")
    wrap = ("Note", "The words around it")

    @staticmethod
    def kinds():
        import acrflags as FL
        return tuple(FL.KINDS) + (LEFT,)

    def items(self, rec, ctx):
        import acrflags as FL
        ws = (ctx.get("acr") or {}).get("ws")
        out = []
        if ws is None:
            return out
        for f in FL.flags(ws):
            if not f.get("id") or not f.get("term"):
                continue
            out.append({"id": f["id"], "term": _v(f["term"]), "kind": f.get("kind") if f.get("kind") in FL.KINDS else "Other",
                        "note": _v(f.get("note")), "where": _v(f.get("place")), "words": _v(f.get("words")),
                        "filled": [_v(f.get("volume")), _v(f.get("section")), _v(f.get("page")), _v(f.get("when")).replace("T", " ")]})
        for term, locs in sorted(ws.instance_excludes().items()):
            for loc in locs:
                out.append({"id": _xid(term, loc), "term": _v(term), "kind": LEFT, "note": "", "where": _v(loc), "words": "",
                            "filled": ["", "", "", ""]})
        return out

    def parse(self, raw, ctx):
        term = _v(raw.get("Term"))[:200]
        if not term:
            return None, [("Term", None, "the term the decision is about")]
        kind = "Other"
        if not _blank(raw.get("Decision")):
            kind = _pick(raw.get("Decision"), self.kinds())
            if kind is None:
                return None, [("Decision", raw.get("Decision"), _list(self.kinds()))]
        where = _v(raw.get("Where"))
        if kind == LEFT and not where:
            return None, [("Where", None, "the place the term is left out of, as the Acronyms page names it")]
        return {"term": term, "kind": kind, "note": "" if kind == LEFT else _v(raw.get("Note")), "where": where,
                "words": "" if kind == LEFT else _v(raw.get("The words around it"))[:400],
                "filled": [_v(raw.get(c)) for c in self.FILLED]}, []

    def cells(self, x, ctx):
        return [x.get(f) or None for f in self.fields] + [v or None for v in (x.get("filled") or ["", "", "", ""])]

    def order(self, x):
        return (x["term"].casefold(), x.get("kind") == LEFT, x.get("where", ""))

    def match(self, x):
        return (x["term"], x["kind"], x["where"], x["note"])

    def label(self, x):
        return f"{x['term']}, {x['kind']}"

    def rules(self, ctx):
        return [("Decision", "list", _list(self.kinds()), self.kinds(), True)]

    def add(self, rec, x, who, ctx):
        import acrflags as FL
        ws = ctx["acr"]["ws"]
        if x["kind"] == LEFT:
            ex = ws.instance_excludes()
            if x["where"] in ex.setdefault(x["term"], []):
                return False
            ex[x["term"]].append(x["where"])
            ws.save_instance_excludes(ex)
            return True
        return FL.add(ws, x["term"], x["where"], x["kind"], x["note"], words=x["words"]) is not None

    def change(self, rec, x, fields, who, ctx):
        import acrflags as FL
        ws = ctx["acr"]["ws"]
        if x["id"].startswith("x") or x["kind"] == LEFT:  # a place left out has no file of its own: out, then in as typed
            return bool(self._drop(ws, x["id"])) | bool(self.add(rec, x, who, ctx))
        d = FL._load(ws)
        f = next((f for f in d["flags"] if f.get("id") == x["id"]), None)
        if f is None:
            return False
        f.update(term=x["term"], kind=x["kind"], note=x["note"], place=x["where"], words=x["words"])
        return FL._save(ws, d)

    @staticmethod
    def _drop(ws, i):
        import acrflags as FL
        if not i.startswith("x"):
            return FL.remove(ws, i)
        ex = ws.instance_excludes()
        n = 0
        for term in list(ex):
            keep = [loc for loc in ex[term] if _xid(term, loc) != i]
            n += len(ex[term]) - len(keep)
            ex[term] = keep
        if n:
            ws.save_instance_excludes(ex)
        return n

    def remove(self, rec, i):
        return False

    def into(self, rec, old, new, who, ctx):
        ws = ctx["acr"]["ws"]
        now = {x["id"] for x in new}
        gone = sum(1 for x in old if x["id"] not in now and self._drop(ws, x["id"]))
        said = self._count(rec, [x for x in old if x["id"] in now], new, who, ctx)
        if gone:
            said = (said or [f"{self.name.lower()}: "])[:1]
            said[0] += (", " if not said[0].endswith(": ") else "") + f"{gone} removed"
        return said


TABS = (_Acronyms(), _Decisions())
KEYS = tuple(t.key for t in TABS)
README = (
    "Acronyms tab: one row a term, the effort's acronym list. To add one, type the term in the first empty row under the "
    "table (a blank Status reads as In the list). The last four columns say where the app found it; the app fills them.",
    "Decisions tab: one row for each decision made on one place: a flag for the authors, or a place a term is left out of. "
    "A term and a note are enough for a flag.",
    "Customer list tabs: each of the customer's own acronym lists is a tab whose name starts Customer list, with a Term "
    "and a Definition column. To add one, add a tab with that start to its name and paste the two columns in. The app "
    "reads these tabs and does not change them.",
)


# ------------------------------------------------------------------ the list the tabs read and write
_LIST = {}                                           # {(the list's file, its time and size): the list as read}; emptied
#                                                      before anything is put into the list (effortbook.apply)


def source(ws, effort_path, st):
    """What the Acronyms and Decisions tabs read and write, after carrying an older Effort List over. st: the
    workbook's settings (told_list_open and told_stray are kept there). None while the old Effort List is open in
    Excel: the tabs wait. "said": lines for the person."""
    said = []
    try:
        got = E.retire(effort_path)
    except OSError:
        got = {"open": True}
    if got.get("open"):
        if not st.get("told_list_open"):
            said.append("The Effort List is open in Excel. Close it there: the effort's acronyms move to the Acronyms tab of "
                        "the effort's workbook, and the Effort List is kept as a copy.")
            st["told_list_open"] = True
        return {"list": None, "ws": ws, "dirty": False, "said": said}
    st.pop("told_list_open", None)
    if got.get("moved"):
        kept = f" The Effort List as it was is kept as {os.path.basename(got['kept'])} in the effort's app data folder." if got.get("kept") else ""
        said.append("The effort's acronym list is now the Acronyms tab of the effort's workbook." + kept)
    if got.get("stray") and not st.get("told_stray"):
        said.append("An Effort List was saved beside the effort's workbook by a PC on an older Stationkeeper. It is not read: "
                    "the effort's acronyms are on the Acronyms tab. Update Stationkeeper on that PC.")
        st["told_stray"] = True
    at = E.store(effort_path)
    try:
        st_ = os.stat(at)
        key = (at, st_.st_mtime_ns, st_.st_size)
    except OSError:
        key = None
    L = _LIST.get(key) if key is not None else None      # the list as last read, while its file is as it was
    if L is None:
        try:
            L = E.EffortList(effort_path).load()
        except Exception:  # noqa: BLE001  a list that cannot be read: its tabs wait (Check this effort says what is wrong)
            return {"list": None, "ws": ws, "dirty": False, "said": said}
        _LIST.clear()
        if key is not None:
            _LIST[key] = L
    return {"list": L, "ws": ws, "dirty": False, "said": said}


def stamps(ws, effort_path):
    """What changes when the tabs' rows may have: the list, the flags, the places left out, the customer's lists."""
    def at(p):
        try:
            s = os.stat(p)
            return (s.st_mtime_ns, s.st_size)
        except OSError:
            return None
    return repr([at(E.store(effort_path)), os.path.isfile(effort_path) if effort_path else False, at(ws.p("acronym_flags.json")),
                 at(ws.p("excluded_instances.json")), _lists_sig(ws.get("client_lists", []) or [])])


def _lists_sig(lists):
    return hashlib.sha1(repr([(x.get("name"), x.get("tab"), x.get("held"), x.get("rows")) for x in lists]).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ the customer's lists
def is_customer(title):
    return str(title or "").strip().casefold().startswith(CUSTOMER.casefold())


def read_customer(wb):
    """{tab name: [[term, definition], ...]} for every tab whose name starts "Customer list"."""
    out = {}
    for ws in wb.worksheets:
        if not is_customer(ws.title):
            continue
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        ti, di, start = 0, 1, 0
        for n, r in enumerate(rows[:6]):
            low = [words(c).casefold() for c in r]
            t = next((i for i, c in enumerate(low) if c in _TERM_HDR), None)
            d = next((i for i, c in enumerate(low) if c in _DEF_HDR), None)
            if t is not None and d is not None:
                ti, di, start = t, d, n + 1
                break
        got = []
        for r in rows[start:]:
            t = words(r[ti] if ti < len(r) else None, 200)
            d = words(r[di] if di < len(r) else None, 2000)
            if t and d:
                got.append([t, d])
        out[ws.title] = got
    return out


def tab_name(name, taken):
    """A tab name for a list: "Customer list " and the list's name without its ending, in Excel's 31 characters."""
    stem = _BAD_TAB.sub(" ", os.path.splitext(str(name or ""))[0])
    stem = " ".join(stem.split())
    if is_customer(stem):
        stem = stem[len(CUSTOMER):].strip()
    low = {str(t).casefold() for t in taken}
    n = 1
    while True:
        tail = "" if n == 1 and stem else f" {n}"
        got = (f"{CUSTOMER} {stem}"[:31 - len(tail)].rstrip() + tail) if stem else f"{CUSTOMER}{tail}"
        if got.casefold() not in low:
            return got
        n += 1


def write_customer(wb, lst, index=None):
    """One of the customer's lists as its tab, written once."""
    import effortbookfile as F
    ws = wb.create_sheet(lst["tab"]) if index is None else wb.create_sheet(lst["tab"], index)
    ws.append(list(CUST_COLS))
    for t, d in lst.get("rows") or ():
        ws.append([t, d, lst.get("name") or None])
    for row in ws.iter_rows(min_row=2):
        for c in row:
            if isinstance(c.value, str) and c.value.startswith("="):
                c.data_type = "s"
    F._dress(ws, list(CUST_COLS), wrap=("Definition",))
    F._table(ws, "CustomerList" + hashlib.sha1(lst["tab"].casefold().encode("utf-8")).hexdigest()[:8], list(CUST_COLS))
    return ws


def customer(ws, st, have):
    """Bring the customer's lists (the effort's settings) and the workbook's Customer list tabs together. have: what
    read_customer gave, or None with no workbook yet. Returns (the lists, True when they changed, lines for the
    person, {"write": [lists whose tab is to be written], "drop": [tabs to take out]})."""
    lists = [dict(x) for x in (ws.get("client_lists", []) or []) if isinstance(x, dict)]
    seen = {str(t).casefold() for t in st.get("cust_seen") or ()}
    drop = [t for t in st.get("cust_drop") or ()]
    have = dict(have or {})
    low = {t.casefold(): t for t in have}
    taken = set(low) | {str(x.get("tab") or "").casefold() for x in lists}
    changed, said, write, used = False, [], [], set()
    for x in lists:
        tab = str(x.get("tab") or "")
        if tab and tab.casefold() in low:
            real = low[tab.casefold()]
            used.add(real)
            rows = have[real]
            if x.pop("held", None):
                changed = True
                said.append(f"{real} is back in the effort's workbook.")
            if rows != [list(r) for r in x.get("rows") or ()]:
                x["rows"] = rows
                changed = True
                said.append(f"{real} was changed in the effort's workbook: {len(rows)} term{'s' if len(rows) != 1 else ''} now.")
            x["tab"] = real
        elif tab and tab.casefold() in seen:
            if not x.get("held"):
                x["held"] = True
                changed = True
                said.append(f"The tab {tab} was taken out of the effort's workbook. The list is still used: Customer's lists... "
                            "removes it, or puts its tab back.")
        else:
            if not tab:
                x["tab"] = tab_name(x.get("name"), taken)
                taken.add(x["tab"].casefold())
                changed = True
            write.append(x)
    gone = {t.casefold() for t in drop}
    for real, rows in have.items():
        if real in used or real.casefold() in gone or not rows:
            continue
        lists.append({"name": real, "tab": real, "rows": rows, "added": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")})
        changed = True
        said.append(f"{real} was added in the effort's workbook: {len(rows)} term{'s' if len(rows) != 1 else ''}.")
    return lists, changed, said, {"write": write, "drop": [low[t.casefold()] for t in drop if t.casefold() in low]}


BOOK = "effort_record_book"                          # effortbook.KEY: the workbook's settings


def removed(ws, lst, key=BOOK):
    """A list removed in the app: its tab goes with it at the next writing of the workbook."""
    tab = (lst or {}).get("tab")
    if tab and ws is not None:
        st = dict(ws.get(key) or {})
        st["cust_drop"] = sorted(set(st.get("cust_drop") or []) | {tab})
        st["rewrite"] = True
        ws.set(key, st)


def put_back(ws, lst, key=BOOK):
    """A held list's tab is written again at the next tick. Returns the list as it is to be kept."""
    out = dict(lst)
    out.pop("held", None)
    st = dict(ws.get(key) or {})
    st["cust_seen"] = [t for t in st.get("cust_seen") or () if str(t).casefold() != str(out.get("tab") or "").casefold()]
    st["rewrite"] = True
    ws.set(key, st)
    return out
