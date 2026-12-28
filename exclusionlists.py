"""Exclusion Lists (4.188.0, EL1 of claude/stationkeeper-acronyms-direction.md, "Exclusion Lists: a shared library of terms
and words kept out of Decide"; Nicholas 2026-12-14 17:49 MT: "curated lists that I would build, either from an effort
or add to outside of an effort ... I wanted it to be as easy as me deleting it from that list for it to return into a
scan for a decision"; design OK'd 17:56 MT).

One workbook, Exclusion Lists.xlsx, beside Global Standards.xlsx in the Global Standards folder (the linked folder when
Settings names one, so every PC that reads it leaves out the same). Two tabs (his names, 17:52 MT):
- Acronyms, Abbreviations, Units: real terms the team never lists. Matched as written, with its Other forms and each
  with or without a final period (EX4: "terms as written"), so a wrong POP still comes to decide when PoP is listed.
- Terminology: ordinary words the scan catches (WARNING, CONTRACT). Matched in any capitals (EX4: "Words any case").
Columns: Term, Other forms, Meaning, Note, Added from, Added. A Read me tab says what the workbook is.

The app reads the workbook live (again whenever its size or time changed) and writes it only to add or take off a row;
a tab, a column or a row of the person's own is kept. Excel holds the file while it is open: a write raises
PermissionError and the caller says so. Deleting a row is all it takes for the term to come back to decide.

Carried over once (design 7): the Left out always entries of acronym_skips.json (this PC) go to Acronyms, Abbreviations,
Units; the database's Exclude rows go to Terminology. Each database term is carried once (Exclusion Lists carried.json
beside the workbook, so every PC sharing it knows) and then not read as an exclusion, so a row deleted here stays deleted. Until a carry can be written (the
workbook open in Excel), the old entries are still read, so nothing is let through meanwhile.

4.233.0 (OW1; his card 2026-12-18 19:49 MT: "Own Ordinary Words list"; his words that evening: "I don't want to add them
to our official exclusion list, because the exclusion list is for very specific things that we don't want"): the shared
ordinary words (WILL, OF, CAUTION, WARNING) live in their own workbook, Ordinary Words.xlsx, beside this one (one tab,
Ordinary Words; same columns; any capitals). For the code they are still the TERMINOLOGY list: read, add, remove and
the checks take TERMINOLOGY from that workbook when the list is the shared one. The Terminology tab rows already in
Exclusion Lists.xlsx move there once (carry_ordinary, at each load until it can write); until then they are still read.
The Exclusion Lists keep only what is put there on purpose (Acronyms, Abbreviations, Units). An effort's own Exclusion
List tab is as it was.

openpyxl only. Rules only (No AI); nothing leaves the PC; no Qt."""
import datetime, json, os

import diag

BOOK = "Exclusion Lists.xlsx"
FORMAT = 2                                       # formats.py "exclusion lists workbook"; 2 in 4.280.0 (OM1): the
#                                                  Only as one meaning tab, made when its first row is added
ACRONYMS = "Acronyms, Abbreviations, Units"
TERMINOLOGY = "Terminology"
TABS = (ACRONYMS, TERMINOLOGY)
ONLY = "Only as one meaning"                     # 4.280.0 (OM1): a term left out only where it means what its row says
README = "Read me"
COLS = ("Term", "Other forms", "Meaning", "Note", "Added from", "Added")
KIND = "Exclusion Lists"
LOCKED = "Exclusion Lists.xlsx is open in Excel, so nothing was written to it. Close it there and try again."
ORDINARY_BOOK = "Ordinary Words.xlsx"           # 4.233.0 (OW1): formats.py "ordinary words workbook"
ORDINARY = "Ordinary Words"                      # its one tab, and its name in the app
ORDINARY_FORMAT = 1                              # formats.py "ordinary words workbook" (4.280.0: no longer FORMAT)
ORDINARY_KIND = "Ordinary Words"
ORDINARY_LOCKED = "Ordinary Words.xlsx is open in Excel, so nothing was written to it. Close it there and try again."
CARRIED = "Exclusion Lists carried.json"         # formats.py "exclusion carried": the database terms carried once, beside it
_cache = {}


def _cfg():
    import app_gui as A
    return A.CONFIG_DIR


class EffortBook:
    """4.189.0 (EL2; his card EX5, 2026-12-14 18:02 MT: "One button, effort or every effort"): an effort's own exclusion
    list, the Exclusion List tab of <effort>_Effort_Record.xlsx. One tab; its List column says which of the two lists
    a row is on (Acronyms, Abbreviations, Units, the first when blank, or Terminology), matched the same way. Pass one
    where a folder is taken."""
    SHEET = "Exclusion List"
    COLS = ("Term", "List") + COLS[1:3] + ("Note", "Added")

    def __init__(self, path):
        self.path = path

    def __eq__(self, other):
        return isinstance(other, EffortBook) and os.path.normcase(other.path) == os.path.normcase(self.path)

    def __hash__(self):
        return hash(os.path.normcase(self.path))


def effort_book(session):
    """The effort's own list for an Acronyms session; None with no effort open."""
    L = getattr(session, "effort", None)
    if L is None or not getattr(L, "path", ""):
        return None
    import effortbookfile as EBF
    import programdocs as PD                                 # 4.295.0 (PB-B): a program's one list, whichever document is open
    return EffortBook(EBF.book_path(*PD.home_of(session)))


def _sheet(tab, folder):
    if isinstance(folder, EffortBook):
        return folder.SHEET
    return ORDINARY if tab == TERMINOLOGY else tab


def _ordinary(tab, folder):
    """4.233.0 (OW1): the shared list's TERMINOLOGY is Ordinary Words.xlsx."""
    return tab == TERMINOLOGY and not isinstance(folder, EffortBook)


def _cols(folder):
    return folder.COLS if isinstance(folder, EffortBook) else COLS


def _list_of(v):
    v = _cell(v).casefold()
    return TERMINOLOGY if v.startswith("term") else ONLY if v.startswith("only") else ACRONYMS


def path(folder=None, tab=None):
    """The workbook: in folder when one is given (a test's or a tool's own), else beside Global Standards.xlsx. With tab
    TERMINOLOGY on the shared list: Ordinary Words.xlsx beside it (4.233.0, OW1)."""
    if isinstance(folder, EffortBook):
        return folder.path
    if folder:
        base = folder
    else:
        import teamlib
        base = teamlib.folder(_cfg())
    return os.path.join(base, ORDINARY_BOOK if _ordinary(tab, folder) else BOOK)


def twin(term):
    """The same term with or without its final period (Inc and Inc.): one entry (LO2)."""
    return term[:-1] if term.endswith(".") else term + "."


def split_forms(text):
    import alt_forms
    return alt_forms.parse_alts(str(text or ""))


def writings(row):
    """Every writing an Acronyms, Abbreviations, Units row leaves out: the term, its forms, each with or without a period."""
    out = []
    for t in [row["term"]] + list(row.get("forms") or []):
        out += [t, twin(t)]
    return out


def _stamp(p):
    try:
        return (p, os.path.getmtime(p), os.path.getsize(p))
    except OSError:
        return None


def _cell(v):
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.date().isoformat() if isinstance(v, datetime.datetime) else v.isoformat()
    return " ".join(str(v if v is not None else "").split())


def _heads(ws):
    """{column name (case folded): column number} from the tab's first row."""
    first = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ())
    return {_cell(h).casefold(): i for i, h in enumerate(first) if _cell(h)}


def _rows_of(ws, cols=COLS):
    hd = _heads(ws)
    col = {c: hd.get(c.casefold()) for c in cols}
    if col["Term"] is None:
        return []
    out = []
    for vals in ws.iter_rows(min_row=2, values_only=True):
        get = lambda c: _cell(vals[col[c]]) if col[c] is not None and col[c] < len(vals) else ""   # noqa: E731
        term = get("Term")
        if term:
            out.append({"term": term, "forms": split_forms(get("Other forms")), "meaning": get("Meaning"), "note": get("Note"),
                        "added_from": get("Added from") if "Added from" in col else "", "added": get("Added"),
                        "list": _list_of(get("List")) if "List" in col else ""})
    return out


def _read_file(p, sheets, cols=COLS):
    """{sheet: rows} of one workbook, read again when the file changed; a file that cannot be read keeps its last good
    reading (and is said once in the log)."""
    st = _stamp(p)
    if st is None:
        return {t: [] for t in sheets}
    key = (p, sheets)
    hit = _cache.get(key)
    if hit and hit[0] == st:
        return hit[1]
    try:
        import openpyxl
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        try:
            got = {t: (_rows_of(wb[t], cols) if t in wb.sheetnames else []) for t in sheets}
        finally:
            wb.close()
    except Exception:  # noqa: BLE001  a half-written or foreign file: the last reading stays
        diag.swallowed()
        return hit[1] if hit else {t: [] for t in sheets}
    _cache[key] = (st, got)
    return got


_composed = {}


def read(folder=None):
    """{tab: [{term, forms, meaning, note, added_from, added}]}. The shared list's TERMINOLOGY is Ordinary Words.xlsx
    (4.233.0) and the Terminology rows not moved there yet. The same dict comes back while no file changed."""
    if isinstance(folder, EffortBook):
        rows = _read_file(folder.path, (folder.SHEET,), folder.COLS)[folder.SHEET]
        key = ("effort", folder.path)
        parts = (rows,)
        got = _composed.get(key)
        if got and got[0][0] is rows:
            return got[1]
        out = {t: [r for r in rows if r["list"] == t] for t in TABS + (ONLY,)}
    else:
        excl = _read_file(path(folder), TABS + (ONLY,))
        ordw = _read_file(path(folder, TERMINOLOGY), (ORDINARY,))[ORDINARY]
        key, parts = ("every", path(folder)), (excl, ordw)
        got = _composed.get(key)
        if got and all(a is b for a, b in zip(got[0], parts)):
            return got[1]
        seen = {r["term"].upper() for r in ordw}
        out = {ACRONYMS: excl[ACRONYMS], ONLY: excl[ONLY],
               TERMINOLOGY: list(ordw) + [r for r in excl[TERMINOLOGY] if r["term"].upper() not in seen]}
    _composed[key] = (parts, out)
    return out


def _forget(p):
    for k in [k for k in _cache if k[0] == p]:
        _cache.pop(k, None)


def acronym_writings(folder=None):
    """Every writing the Acronyms, Abbreviations, Units tab leaves out, as written."""
    return {w for r in read(folder)[ACRONYMS] for w in writings(r)}


def word_keys(folder=None):
    """The Terminology tab's words and forms in capitals: matched in any capitals."""
    return {w.upper() for r in read(folder)[TERMINOLOGY] for w in [r["term"]] + list(r["forms"]) if w}


def on_tab(tab, term, folder=None):
    if tab == TERMINOLOGY:
        return str(term or "").upper() in word_keys(folder)
    return term in acronym_writings(folder)


# ---------------------------------------------------------------- writing
def _readme(ws):
    ws.append(["This workbook is", KIND])
    ws.append(["Format", FORMAT])
    ws.append([])
    ws.append([ACRONYMS, "Real acronyms, abbreviations and units the team never lists. Matched as written, with its other "
               "forms and each with or without a final period."])
    ws.append([ORDINARY, "Ordinary words the acronym scan catches (WILL, OF, CAUTION) are not here: they are on their own "
               "list, Ordinary Words.xlsx, beside this workbook."])
    ws.append([ONLY, "A term left out only where it means what its row's Meaning says: where that meaning is spelled out "
               "with it, or, for a state code, in an address (Springfield, IL 62701). Its other uses still come "
               "to decide, and that meaning is not offered for them. Made when its first row is added."])
    ws.append([])
    ws.append(["How it works", "A term on a tab is still found, with where, but never comes to decide. Delete its row and it "
               "comes back to decide at the next scan. Add rows here or from Stationkeeper. Other forms: several, "
               "with a comma between."])
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 100


def _ordinary_readme(ws):
    ws.append(["This workbook is", ORDINARY_KIND])
    ws.append(["Format", ORDINARY_FORMAT])
    ws.append([])
    ws.append([ORDINARY, "Ordinary words the acronym scan catches (WILL, OF, CAUTION, WARNING): never shown to decide, in "
               "any effort. Matched in any capitals. Not the Exclusion Lists, which hold only what the team puts there "
               "on purpose."])
    ws.append([])
    ws.append(["How it works", "A word here is never offered to decide. Delete its row and it comes back to decide at the "
               "next scan. Add rows here or from Stationkeeper (Ordinary Word on the Decision Card)."])
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 100


def _new_book(ordinary=False):
    import openpyxl
    from openpyxl.styles import Font
    wb = openpyxl.Workbook()
    (_ordinary_readme if ordinary else _readme)(wb.active)
    wb.active.title = README
    for t in ((ORDINARY,) if ordinary else (ACRONYMS,)):     # 4.233.0: no Terminology tab in a new Exclusion Lists
        ws = wb.create_sheet(t)
        ws.append(list(COLS))
        for c in ws[1]:
            c.font = Font(bold=True)
        ws.freeze_panes = "A2"
        for letter, width in zip("ABCDEF", (24, 30, 40, 40, 24, 12)):
            ws.column_dimensions[letter].width = width
    return wb


def _open_for_write(p, folder=None, tab=None):
    import openpyxl
    effort = isinstance(folder, EffortBook)
    ordinary = _ordinary(tab, folder)
    if not os.path.isfile(p):
        if effort:                                     # the effort's workbook is the effort's to make (effortbookfile)
            raise FileNotFoundError(p)
        wb = _new_book(ordinary)
    else:
        wb = openpyxl.load_workbook(p)
    for t in ((folder.SHEET,) if effort else (ORDINARY,) if ordinary else (tab or ACRONYMS,)):    # a tab deleted is made again
        if t not in wb.sheetnames:
            ws = wb.create_sheet(t)
            ws.append(list(_cols(folder)))
    return wb


def _ensure_cols(ws, cols=COLS):
    hd = _heads(ws)
    for c in cols:
        if c.casefold() not in hd:
            n = ws.max_column + 1 if hd else 1
            ws.cell(row=1, column=n, value=c)
            hd[c.casefold()] = n - 1
    return hd


NONE = ("no file",)                                 # the stamp of a workbook not made yet


class Changed(Exception):
    """Another PC (or Excel) wrote the workbook while this one was changing it: the change is made again on the new file."""


def _save(wb, p, was=None):
    """Atomic: a temporary file, then one replace (raises PermissionError while Excel holds the workbook). was: the
    file's stamp when it was opened; when it changed meanwhile, Changed is raised and nothing is written."""
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    tmp = p + ".tmp.xlsx"
    wb.save(tmp)
    if was is not None and (_stamp(p) or NONE) != was:
        os.remove(tmp)
        raise Changed(p)
    try:
        os.replace(tmp, p)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    _cache.pop(p, None)


def _matches(tab, row, term):
    if tab == TERMINOLOGY:                          # 4.365.0: several terms at once, for remove
        any_of = {str(t).upper() for t in (term if isinstance(term, frozenset) else (term,))}
        return not any_of.isdisjoint(w.upper() for w in [row["term"]] + list(row["forms"]))
    return term in writings(row) or _dn().covered(term, {_dn().rule_letters(row["term"])} - {""})   # 4.275.0 (DN-A): KF#


def _dn():
    import docnumbers
    return docnumbers


def _again(fn, *a):
    """fn(*a, was=stamp) made again on the new file when another writer got there first (three tries, then as it is).
    a starts with the tab and ends with the folder."""
    p = path(a[-1], a[0])
    for _ in range(3):
        try:
            return fn(*a, was=_stamp(p) or NONE)
        except Changed:
            _forget(p)
    return fn(*a, was=None)


def add(tab, items, folder=None):
    """items: [{term, forms?, meaning?, note?, added_from?}] onto a tab, each once (a term already on it is left).
    Returns how many were added; each item that was gets "new": True. PermissionError while the workbook is open in Excel."""
    return _again(_add, tab, items, folder)


def _add(tab, items, folder=None, was=None):
    if was is not None:
        _forget(path(folder, tab))
    have = list(_read_file(path(folder, tab), (ORDINARY,))[ORDINARY] if _ordinary(tab, folder) else read(folder)[tab])
    new, its = [], []
    for it in items:
        term = " ".join(str(it.get("term") or "").split())
        same = (lambda r: _cell(r.get("meaning")).casefold() == _cell(it.get("meaning")).casefold()) if tab == ONLY \
            else (lambda r: True)                    # OM1: one term may be left out as several meanings, a row each
        if not term or any(_matches(tab, r, term) and same(r) for r in have + new):
            continue
        its.append(it)
        new.append({"term": term, "forms": [f for f in it.get("forms") or [] if f and f != term],
                    "meaning": it.get("meaning") or "", "note": it.get("note") or "", "added_from": it.get("added_from") or "",
                    "added": it.get("added") or datetime.date.today().isoformat()})
    if not new:
        return 0
    p = path(folder, tab)
    wb = _open_for_write(p, folder, tab)
    ws = wb[_sheet(tab, folder)]
    hd = _ensure_cols(ws, _cols(folder))
    for r in new:
        vals = {"Term": r["term"], "Other forms": ", ".join(r["forms"]), "Meaning": r["meaning"], "Note": r["note"],
                "Added from": r["added_from"], "Added": r["added"], "List": tab}
        n = ws.max_row + 1
        for c in _cols(folder):
            ws.cell(row=n, column=hd[c.casefold()] + 1, value=vals[c])
    _save(wb, p, was)
    for it in its:
        it["new"] = True
    return len(new)


def _edit(tab, term, change, folder=None):
    """change(values row as list, heads) -> "delete", True (changed) or False, for the first row the term matches. On the
    shared Ordinary Words, a Terminology row not moved yet from Exclusion Lists.xlsx is changed too (4.233.0)."""
    done = _again(_edit_once, tab, term, change, folder)
    if _ordinary(tab, folder) and any(_matches(tab, r, term) for r in _read_file(path(folder), (TERMINOLOGY,))[TERMINOLOGY]):
        done = _again(_edit_legacy, LEGACY, term, change, folder) or done
    return done


LEGACY = "legacy"                                   # path(folder, LEGACY): Exclusion Lists.xlsx, for its old Terminology tab


def _edit_legacy(_legacy, term, change, folder=None, was=None):
    return _edit_once(TERMINOLOGY, term, change, folder, was, legacy=True)


def _edit_once(tab, term, change, folder=None, was=None, legacy=False):
    p = path(folder) if legacy else path(folder, tab)
    if not os.path.isfile(p):
        return False
    wb = openpyxl_load(p) if legacy else _open_for_write(p, folder, tab)
    if legacy and TERMINOLOGY not in wb.sheetnames:
        return False
    ws = wb[TERMINOLOGY] if legacy else wb[_sheet(tab, folder)]
    hd = _ensure_cols(ws, _cols(folder))
    done = False
    effort = isinstance(folder, EffortBook)
    for i in range(ws.max_row, 1, -1):
        cells = [ws.cell(row=i, column=hd[c.casefold()] + 1) for c in COLS[:3]]   # Term, Other forms, Meaning
        if effort and _list_of(ws.cell(row=i, column=hd["list"] + 1).value) != tab:
            continue
        row = {"term": _cell(cells[0].value), "forms": split_forms(cells[1].value)}
        if row["term"] and _matches(tab, row, term):
            how = change(cells, row)
            if how == "delete":
                ws.delete_rows(i)
                done = True
            elif how:
                done = True
            elif tab == ONLY:                      # OM1: another meaning's row of the same term
                continue
            if not (how == "delete" and tab == TERMINOLOGY):
                break
    if done:
        _save(wb, p, was)
    return done


def remove(tab, terms, folder=None):
    """Takes rows off a tab (by the term or any of its writings). Returns how many terms were taken off. 4.365.0: several
    ordinary words come off in one write (Undo of Leave Out the Ticked Words)."""
    if tab == TERMINOLOGY and len(terms) > 1:
        off = set()

        def change(cells, row):
            off.update(t for t in terms if _matches(tab, row, t))
            return "delete"
        _edit(tab, frozenset(terms), change, folder)
        return len(off)
    return sum(1 for t in terms if _edit(tab, t, lambda cells, row: "delete", folder))


def remove_only(term, meaning, folder=None):
    """4.280.0 (OM1): the Only as one meaning row of term with this meaning off its list. True when one came off."""
    def change(cells, row):
        return "delete" if _cell(cells[2].value).casefold() == _cell(meaning).casefold() else False
    return bool(_edit(ONLY, term, change, folder))


def only_rows(session=None, book=None):
    """4.280.0 (OM1): [(where, row)] on the Only as one meaning lists: the shared one, then the effort's own."""
    if session is not None and book is None:
        book = effort_book(session)
    out = [("every", r) for r in read(None).get(ONLY, [])]
    if book is not None:
        try:
            out += [("effort", r) for r in read(book).get(ONLY, [])]
        except Exception:  # noqa: BLE001  the effort's workbook could not be read: the shared list still holds
            diag.swallowed()
    return out


def add_form(term, form, folder=None):
    """A form joins the Acronyms, Abbreviations, Units row of term; a row the form had goes, its forms with it."""
    form = " ".join(str(form or "").split())
    rows = read(folder)[ACRONYMS]
    mine = next((r for r in rows if term in writings(r)), None)
    if mine is None or not form or form in writings(mine):
        return False
    had = next((r for r in rows if r is not mine and form in writings(r)), None)
    more = [x for x in ([had["term"]] + had["forms"] if had else [form]) if x not in writings(mine)]
    if had is not None:
        remove(ACRONYMS, [had["term"]], folder)

    def change(cells, row):
        cells[1].value = ", ".join(row["forms"] + [x for x in more if x not in row["forms"]])
        return True
    return _edit(ACRONYMS, term, change, folder)


def remove_form(term, form, folder=None):
    def change(cells, row):
        keep = [x for x in row["forms"] if form not in (x, twin(x))]
        if len(keep) == len(row["forms"]):
            return False
        cells[1].value = ", ".join(keep)
        return True
    return _edit(ACRONYMS, term, change, folder)


def openpyxl_load(p):
    import openpyxl
    return openpyxl.load_workbook(p)


# ---------------------------------------------------------------- carried over once (design 7)
def _carried_path(folder=None):
    """Beside the workbook, so every PC that shares it knows what was carried (a row deleted stays deleted)."""
    return os.path.join(os.path.dirname(path(folder)), CARRIED)


def carried(folder=None):
    try:
        with open(_carried_path(folder), encoding="utf-8") as f:
            d = json.load(f)
        return set(d.get("terms") or [])
    except (OSError, ValueError, AttributeError):
        return set()


def _keep_carried(keys, folder=None):
    p = _carried_path(folder)
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"format": 1, "terms": sorted(carried(folder) | set(keys))}, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


READ_ONLY = [False]                                   # a tool that only reads (tools/acreval.py) carries nothing over


def carry_database(rows, folder=None):
    """rows: [(folded key, term, note)] the database marks Exclude. Each not carried before goes onto Terminology, once.
    Returns the keys still to treat as excluded from the database (those not yet carried: the workbook was busy)."""
    if READ_ONLY[0]:
        before = carried(folder)
        return {k for k, _t, _n in rows if k not in before}
    before = carried(folder)
    todo = [(k, t, n) for k, t, n in rows if k not in before]
    if not todo:
        return set()
    try:
        add(TERMINOLOGY, [{"term": t, "note": n or "", "added_from": "The Exclusion List before 4.188.0"} for _k, t, n in todo], folder)
    except Exception:  # noqa: BLE001  open in Excel, or a half-synced file: the database rows hold until next time
        diag.swallowed()
        return {k for k, _t, _n in todo}
    _keep_carried([k for k, _t, _n in todo], folder)
    return set()


def carry_ordinary(folder=None):
    """4.233.0 (OW1, his card "Own Ordinary Words list"): the Terminology tab rows of Exclusion Lists.xlsx move to
    Ordinary Words.xlsx, once: added there first, then the tab taken out of Exclusion Lists.xlsx. Returns how many moved
    (0 when none, or a workbook is open in Excel: they are still read where they are until the next load)."""
    if READ_ONLY[0]:
        return 0
    rows = _read_file(path(folder), (TERMINOLOGY,))[TERMINOLOGY]
    if not rows:
        return 0
    try:
        add(TERMINOLOGY, [dict(r, added_from=r.get("added_from") or "Exclusion Lists, Terminology tab") for r in rows], folder)
        have = {r["term"].upper() for r in _read_file(path(folder, TERMINOLOGY), (ORDINARY,))[ORDINARY]}
        if any(r["term"].upper() not in have for r in rows):       # never take the old tab out before every row is there
            return 0
        _again(_drop_legacy, LEGACY, folder)
    except Exception:  # noqa: BLE001  open in Excel, or a half-synced file: the rows are read where they are meanwhile
        diag.swallowed()
        return 0
    return len(rows)


def _drop_legacy(_legacy, folder=None, was=None):
    p = path(folder)
    wb = openpyxl_load(p)
    if TERMINOLOGY in wb.sheetnames:
        del wb[TERMINOLOGY]
        _save(wb, p, was)


def carry_skips(rows, folder=None):
    """The Left out always entries (acrskip's file) onto Acronyms, Abbreviations, Units. True when written."""
    if READ_ONLY[0]:
        return False
    try:
        add(ACRONYMS, [{"term": r["term"], "forms": r.get("forms") or [], "note": r.get("note") or "",
                        "added_from": "Left out always before 4.188.0", "added": r.get("added") or ""} for r in rows], folder)
        return True
    except Exception:  # noqa: BLE001  open in Excel, or a half-synced file: the file's entries hold until next time
        diag.swallowed()
        return False


# ---------------------------------------------------------------- what the scan reads (app_gui.load_database)
def merge(include_db, exclude_db, exclude_upper, db_excl, held, alts_of, fold, _action_kind):
    """4.188.0 (EL1): the Terminology tab of Exclusion Lists.xlsx is what is excluded, in any capitals. The database's
    Exclude rows are carried there once each (exclusionlists.carry_database) and then not read as exclusions, so a row
    deleted in the workbook stays deleted; a row that had meanings has them read again. Until a carry can be written
    (the workbook open in Excel) the database rows are excluded as before."""
    db_excl = [x for x in db_excl if x[0] not in include_db]   # a database meaning beat its own Exclude row: nothing to carry
    carry_ordinary()                                     # 4.233.0 (OW1): the old Terminology tab to Ordinary Words.xlsx
    still = carry_database([(t, cell, d) for t, cell, d, _c in db_excl])
    for term, cell, defn, cat in db_excl:
        if term in still:
            exclude_db[term] = {"category": cat, "definition": defn or "Excluded by user rule"}
            exclude_upper.add(term.upper())
    for term, cat, defn, alts, was, why in held:
        if term in still:
            continue
        d = include_db.setdefault(term, {"category": cat, "definitions": []})
        if _action_kind(was) == "omit":                  # it was on the omit list: known again, left off the lists
            d["known"] = True
            d["omit_reason"] = why or d.get("omit_reason", "")
        if defn not in d["definitions"]:
            d["definitions"].append(defn)
        if _action_kind(was) != "omit":
            for a in alts:
                alts_of.setdefault(term, {}).setdefault(fold(a), defn)
    try:
        words = read()[TERMINOLOGY]
    except Exception:  # noqa: BLE001
        diag.swallowed(); words = []
    typed = set()
    for r in words:
        note = r.get("note") or "On the Terminology exclusion list"
        for w in [r["term"]] + list(r.get("forms") or []):
            key = fold(w)
            if not key:
                continue
            typed.add(key)
            if key != key.lower():                         # a word typed in small letters is matched by its capitals
                exclude_db[key] = {"category": "Terminology", "definition": note}   # only (never every "contract" in prose)
            exclude_upper.add(key.upper())
    for key in [k for k in include_db if k in typed]:   # the workbook wins over a database meaning written the same way;
        include_db.pop(key, None)                       # AM (a meaning) stays when Terminology holds Am
        alts_of.pop(key, None)


# ---------------------------------------------------------------- EL2: which list, and what is left out where
def tab_for(term):
    """Design 6: an ordinary English word, in any capitals (SF9's rule: a common word, a document label, a long word
    with an English ending), goes to Terminology; anything else to Acronyms, Abbreviations, Units."""
    import app_gui as A
    t = str(term or "")
    low = t.lower()
    if t.isalpha() and len(t) >= 2 and (low in A.common_words() or low in A._STRUCTURE_WORDS
                                        or (len(low) >= 7 and low.endswith(A._ENGLISH_ENDINGS))):
        return TERMINOLOGY
    return ACRONYMS


_sets = {}


def _keys(book):
    """The writings of each list, built once for each reading of the workbook (apply runs for every term)."""
    lists = read(book)
    got = _sets.get(path(book))
    if got is None or got[0] is not lists:
        got = (lists, {w for r in lists[ACRONYMS] for w in writings(r)},
               {w.upper() for r in lists[TERMINOLOGY] for w in [r["term"]] + list(r["forms"]) if w},
               {x for x in (_dn().rule_letters(r["term"]) for r in lists[ACRONYMS]) if x})
        _sets[path(book)] = got
    return got[1], got[2], got[3]


def _hits(term, book):
    acr, words, nums = _keys(book)
    if term in acr or _dn().covered(term, nums):          # 4.275.0 (DN-A): KF# leaves out KF-2201, KF4345
        return ACRONYMS
    if str(term).upper() in words:
        return TERMINOLOGY
    return ""


def where_left_out(term, session=None):
    """("every", tab) on the shared workbook, ("effort", tab) on the effort's own list, or None."""
    tab = _hits(term, None)
    if tab:
        return ("every", tab)
    book = effort_book(session) if session is not None else None
    tab = _hits(term, book) if book is not None else ""
    return ("effort", tab) if tab else None


_current = [None]


def set_current(book):
    """The open effort's own list (acrsession sets it at each scan), for the draft checks that are given no session."""
    _current[0] = book


def leaves_out(session=None):
    """For the draft checks: `term in leaves_out(session)` when the shared workbook or the effort's own list leaves it
    out (design 4: draft checks never send them back). Read once for many terms. With no session: the open effort's
    list (set_current). A whole term still waiting in acronym_skips.json (its carry refused while Excel had the
    workbook open) counts too."""
    book = effort_book(session) if session is not None else _current[0]
    every = read(None)
    try:
        here = read(book) if book is not None else None
    except Exception:  # noqa: BLE001  the effort's workbook could not be read: the shared lists still hold
        here = None
    acr = {w for lists in (every, here) if lists for r in lists[ACRONYMS] for w in writings(r)}
    nums = {x for lists in (every, here) if lists for x in (_dn().rule_letters(r["term"]) for r in lists[ACRONYMS]) if x}
    words = {w.upper() for lists in (every, here) if lists for r in lists[TERMINOLOGY] for w in [r["term"]] + list(r["forms"]) if w}
    try:
        acr |= __import__("acrskip").terms()             # entries still in this PC's file (the carry was refused)
    except Exception:  # noqa: BLE001  the shared lists still hold
        diag.swallowed()
    return _Out(acr, words, nums)


class _Out:
    """`term in leaves_out(...)`: on Acronyms, Abbreviations, Units as written or as a number of a rule's letters
    (4.275.0, DN-A), or on Terminology in any capitals."""
    def __init__(self, acr, words, nums=()):
        self.acr, self.words, self.nums = acr, words, set(nums)

    def __contains__(self, t):
        return t in self.acr or str(t).upper() in self.words or _dn().covered(t, self.nums)


def open_in_excel(folder=None, ordinary=False):
    """Makes the workbook if there is none (so Excel has something to open) and opens it. Returns its path. ordinary:
    Ordinary Words.xlsx (4.233.0)."""
    import sys
    p = path(folder, TERMINOLOGY if ordinary else None)
    if not os.path.isfile(p):
        _save(_new_book(ordinary), p)
    if sys.platform.startswith("win"):
        os.startfile(p)                                   # noqa: S606  the team's own workbook
    return p
