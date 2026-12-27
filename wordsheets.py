"""The lists behind Words and Terms that are workbooks in the Global Standards folder (4.336.0, GM-2): the Exclusion Lists,
Ordinary Words and the Global Wall of Truth. What a list is, and every change to one, is wordlists.WordList; here is how a
row of a workbook is read, found again and written. Rules only (No AI); no Qt."""
import os

import diag
from wordlists import ACR, ADDED_FROM, WRITE, Col, Row, WordList, WordsError, _az, _stamp, _today


class Sheets(WordList):
    """A list kept as rows of a workbook. raw is (tab, the row's cells by the workbook's own columns). Columns and rows of
    the person's own stay; a row is found by its cells, never by its number."""
    _cache = {}

    def path(self):
        raise NotImplementedError

    def tabs(self):
        """((tab, its columns), ...) read into this table; the first column is the one a row must have."""
        raise NotImplementedError

    def files(self):
        return [self.path()]

    def _open(self, tab):
        raise NotImplementedError

    def make(self):
        import exclusionlists as XL
        p = self.path()
        if not os.path.isfile(p):
            XL._save(self._open(self.tabs()[0][0]), p)
        return p

    def _grid(self, sure=False):
        """[(tab, cells)], read again when the file changed. A file that cannot be read keeps its last good reading; sure:
        a change is about to be checked against it, so an old or empty reading will not do."""
        import exclusionlists as XL
        p = self.path()
        st, key = _stamp(p), (p, tuple(t for t, _c in self.tabs()))
        if st is None:
            return []
        hit = self._cache.get(key)
        if hit and hit[0] == st:
            return hit[1]
        try:
            import openpyxl
            wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
            try:
                got = []
                for tab, cols in self.tabs():
                    if tab not in wb.sheetnames:
                        continue
                    hd = XL._heads(wb[tab])
                    at = [hd.get(c.casefold()) for c in cols]
                    if at[0] is None:
                        continue
                    for v in wb[tab].iter_rows(min_row=2, values_only=True):
                        cells = tuple(XL._cell(v[i]) if i is not None and i < len(v) else "" for i in at)
                        if cells[0]:
                            got.append((tab, cells))
            finally:
                wb.close()
        except Exception:  # noqa: BLE001  half written, or not a workbook: the last reading stays
            diag.swallowed()
            if sure:
                raise WordsError(f"{os.path.basename(p)} could not be read just now, so nothing was changed. Try again in a moment.") from None
            return hit[1] if hit else []
        self._cache[key] = (st, got)
        return got

    def rows(self):
        return _az(Row(self._show(tab, cells), (tab, cells)) for tab, cells in self._grid())

    def _edit(self, tab, fn):
        """fn(workbook) on the workbook as it is now, then one save; again on the new file when another PC saved between."""
        import exclusionlists as XL
        p = self.path()
        for _ in range(3):
            was = XL._stamp(p) or XL.NONE
            try:
                wb = self._open(tab)
            except OSError:
                raise
            except Exception:  # noqa: BLE001
                diag.swallowed()
                raise WordsError(f"{os.path.basename(p)} could not be read, so nothing was written to it. Open it in Excel to see why.") from None
            got = fn(wb)
            try:
                XL._save(wb, p, was)
            except XL.Changed:
                continue
            self.forget()
            return got
        raise WordsError(f"{os.path.basename(p)} is being changed by someone else. Try again in a moment.")

    def forget(self):
        import exclusionlists as XL
        import teamsheet as TSH
        p = self.path()
        XL._forget(p)
        TSH._cache.pop(p, None)
        for k in [k for k in self._cache if k[0] == p]:
            self._cache.pop(k, None)

    def _find(self, ws, cols, cells):
        import exclusionlists as XL
        hd = XL._ensure_cols(ws, cols)
        at = [hd[c.casefold()] + 1 for c in cols]
        for n in range(2, ws.max_row + 1):
            if tuple(XL._cell(ws.cell(row=n, column=i).value) for i in at) == tuple(cells):
                return n, at
        raise self._gone()

    @staticmethod
    def _append(ws, cols, cells):
        import exclusionlists as XL
        hd = XL._ensure_cols(ws, cols)
        n = ws.max_row + 1
        for c, v in zip(cols, cells):
            ws.cell(row=n, column=hd[c.casefold()] + 1, value=v)
        return n

    def _cols_of(self, tab):
        return dict(self.tabs())[tab]

    def _add(self, vals):
        tab, cells = self._store(vals, None)
        self._check(tab, cells, None)
        self._edit(tab, lambda wb: self._append(wb[tab], self._cols_of(tab), cells))
        return Row(self._show(tab, cells), (tab, tuple(cells)))

    def _change(self, row, vals, col):
        was, old = row.raw
        if row.raw not in self._grid(sure=True):
            raise self._gone()
        tab, cells = self._store(vals, row)
        self._check(tab, cells, row)

        def go(wb):
            n, at = self._find(wb[was], self._cols_of(was), old)
            if tab == was:
                for i, a, b in zip(at, old, cells):
                    if a != b:
                        wb[was].cell(row=n, column=i, value=b)
                return
            self._append(wb[tab], self._cols_of(tab), cells)
            wb[was].delete_rows(n)
        self._edit(tab, go)
        return Row(self._show(tab, cells), (tab, tuple(cells)))

    def _remove(self, rows):
        def go(wb):
            n = 0
            for r in rows:
                tab, cells = r.raw
                if tab in wb.sheetnames:
                    try:
                        wb[tab].delete_rows(self._find(wb[tab], self._cols_of(tab), cells)[0])
                        n += 1
                    except WordsError:
                        continue                          # taken off somewhere else already
            if not n:
                raise self._gone()
            return n
        return self._edit(rows[0].raw[0], go)

    def _others(self, row):
        """The grid without the row being changed (one of them, when two say the same)."""
        got = list(self._grid(sure=True))
        if row is not None and row.raw in got:
            got.remove(row.raw)
        return got


class Exclusions(Sheets):
    key, title, group = "exclusion", "Exclusion Lists", ACR
    readers = "Acronyms, Acronym Finder"
    unit = ("term", "terms")
    ALWAYS, MEANING = "Always", "Only as this meaning"
    cols = (Col("Term", need=True, width=130, tip="Matched as written, with or without a final period"),
            Col("Other forms", width=140, tip="Several, with commas between"),
            Col("Left out", "choice", (ALWAYS, MEANING), width=160, tip="Always: never offered to decide. Only as this meaning: left out "
                "where it means what its Meaning says; its other uses still come to decide."),
            Col("Meaning", width=220), Col("Note", width=200), Col("Added from", "fixed", width=130), Col("Added", "fixed", width=100))

    def path(self):
        import exclusionlists as XL
        return XL.path()

    def tabs(self):
        import exclusionlists as XL
        return (XL.ACRONYMS, XL.COLS), (XL.ONLY, XL.COLS)

    def where(self):
        return f"Kept in {os.path.basename(self.path())}, in the Global Standards folder. A term taken off comes back to decide."

    def _open(self, tab):
        import exclusionlists as XL
        wb = XL._open_for_write(self.path(), None, tab)
        return wb

    def _show(self, tab, c):
        import exclusionlists as XL
        return [c[0], c[1], self.MEANING if tab == XL.ONLY else self.ALWAYS, c[2], c[3], c[4], c[5]]

    def _store(self, v, row):
        import exclusionlists as XL
        tab = XL.ONLY if v[2] == self.MEANING else XL.ACRONYMS
        if tab == XL.ONLY and not v[3]:
            raise WordsError("Only as this meaning needs the Meaning: write it first.")
        return tab, (v[0], ", ".join(f for f in XL.split_forms(v[1]) if f != v[0]), v[3], v[4],
                     v[5] or (ADDED_FROM if row is None else ""), v[6] or (_today() if row is None else ""))

    def _check(self, tab, cells, row):
        import exclusionlists as XL
        for t, c in self._others(row):
            if t != tab or (tab == XL.ONLY and c[2].casefold() != cells[2].casefold()):
                continue
            r = {"term": c[0], "forms": XL.split_forms(c[1])}
            hit = next((w for w in [cells[0]] + XL.split_forms(cells[1]) if XL._matches(tab, r, w)), None)
            if hit:
                raise WordsError(f"{hit} is already on this list" + (f", with {c[0]}." if c[0] != hit else "."))


class Ordinary(Sheets):
    key, title, group = "ordinary", "Ordinary Words", ACR
    readers = "Acronyms, Acronym Finder"
    unit = ("word", "words")
    cols = (Col("Word", need=True, width=180, tip="Matched in any capitals"), Col("Other forms", width=180), Col("Note", width=300),
            Col("Added from", "fixed", width=160), Col("Added", "fixed", width=100))

    def path(self):
        import exclusionlists as XL
        return XL.path(tab=XL.TERMINOLOGY)

    def tabs(self):
        import exclusionlists as XL
        return ((XL.ORDINARY, XL.COLS),)

    def where(self):
        return f"Kept in {os.path.basename(self.path())}, in the Global Standards folder. A word here is never offered to decide."

    def rows(self):
        import exclusionlists as XL
        XL.carry_ordinary()                                # rows still on the old Terminology tab come over first
        return super().rows()

    def _open(self, tab):
        import exclusionlists as XL
        return XL._open_for_write(self.path(), None, XL.TERMINOLOGY)

    def _show(self, tab, c):
        return [c[0], c[1], c[3], c[4], c[5]]

    def _store(self, v, row):
        import exclusionlists as XL
        return XL.ORDINARY, (v[0], ", ".join(XL.split_forms(v[1])), row.raw[1][2] if row else "", v[2],
                             v[3] or (ADDED_FROM if row is None else ""), v[4] or (_today() if row is None else ""))

    def _check(self, tab, cells, row):
        import exclusionlists as XL
        mine = {w.upper() for w in [cells[0]] + XL.split_forms(cells[1])}
        for _t, c in self._others(row):
            if mine & {w.upper() for w in [c[0]] + XL.split_forms(c[1])}:
                raise self._already(cells[0])


class Wall(Sheets):
    key, title, group = "wall", "Wall of Truth", WRITE
    readers = "Wall of Truth in each effort"
    unit = ("row", "rows")
    pick = "terms"

    def __init__(self, config_dir):
        import teamsheet as TSH
        super().__init__(config_dir)
        fixed = (Col("Added from", "fixed", width=130), Col("Added", "fixed", width=100))
        self._terms = (Col("Write it as", need=True, width=180), Col("Never write", width=220, tip="Several, with semicolons between. A form that "
                       "differs only by capitals is matched as written."), Col("Kind", "choice", TSH.KINDS, width=100), Col("Note", width=220)) + fixed
        self._facts = (Col("What", need=True, width=180), Col("Kind", "choice", TSH.FACT_KINDS, width=90), Col("Write it as", need=True, width=130),
                       Col("Beside these words", width=180, tip="Several, with commas between"),
                       Col("Never write", width=150, tip="Several, with semicolons between"), Col("Source", width=130), Col("Notes", width=160),
                       Col("Confirmed", "fixed", width=100, tip="The day the row last changed"), Col("Added from", "fixed", width=130))

    @property
    def cols(self):
        return self._facts if self.pick == "facts" else self._terms

    def picks(self):
        return [("terms", "Terms"), ("facts", "Facts")]

    def path(self):
        import teamsheet as TSH
        return TSH.path()

    def tabs(self):
        import teamsheet as TSH
        return ((TSH.FACTS, TSH.FACT_COLS),) if self.pick == "facts" else ((TSH.TAB, TSH.COLS),)

    def count(self):
        import teamsheet as TSH
        TSH.move_pc_facts(self.config_dir)
        return len(TSH.rows()) + len(TSH.facts())

    def where(self):
        import teamsheet as TSH
        return f"Kept in {TSH.BOOK}, on its {TSH.FACTS if self.pick == 'facts' else TSH.TAB} tab. An effort's own is at Technical Editing > Facts and Numbers."

    def rows(self):
        import teamsheet as TSH
        TSH.move_pc_facts(self.config_dir)
        return super().rows()

    def _open(self, tab):
        import teamsheet as TSH
        return TSH._open(self.path())

    def _show(self, tab, c):
        return [v or (k.choices[1] if k.kind == "choice" else "") for k, v in zip(self.cols, c)]     # a blank kind is Term, or Fact

    def _store(self, v, row):
        import teamsheet as TSH
        import walloftruth as WT
        v = list(v)
        wrong, right = self.at("Never write"), v[self.at("Write it as")]
        forms = TSH.split(v[wrong])
        if right in forms:
            raise WordsError(f"{right} cannot also be a form never to write.")
        v[wrong] = "; ".join(dict.fromkeys(forms))
        if self.pick == "facts":
            v[3] = ", ".join(WT._list(v[3]))
            v[7] = _today()
        elif row is None:
            v[5] = _today()
        if row is None:
            v[self.at("Added from")] = ADDED_FROM
        return self.tabs()[0][0], tuple(v)

    def _check(self, tab, cells, row):
        same = (lambda a, b: a.casefold() == b.casefold()) if self.pick == "facts" else (lambda a, b: a == b)
        if any(same(c[0], cells[0]) for _t, c in self._others(row)):
            raise self._already(cells[0])
