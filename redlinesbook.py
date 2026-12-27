"""The Effort Redlines workbook (4.354.0, RL-A, open item 275; its 23 columns agreed 2026-12-06 21:53 MT, step R0 on
claude/stationkeeper-column-lists-for-both-tools.md). "<name> Effort Redlines.xlsx" in the effort's folder: one row for
each redline of every document of the effort. It is the record; the app keeps no other copy.

read(path)                   the rows, [{column: value}], read again only when the file changed
write(path, owner, put, drop) rows added or changed by their hidden ID, and rows taken out. The file is read fresh each
                             time, so what a person typed, their columns and their tabs are kept. A cell not named in a
                             row of put is not touched.
Locked: the workbook is open in Excel. Newer: a later version of the app wrote it; it is read and never written.
openpyxl only. Rules only (No AI); nothing leaves the PC; no Qt."""
import datetime, os, re, zipfile

import bookreadme as BR
import diag
import workspace as W

FORMAT = 1                                       # formats.py "effort redlines workbook"
KIND, NAME, TAB = "Effort Redlines", "{} Effort Redlines.xlsx", "Redlines"
ID, DOC, VERSION, REPLACED, PLACE, MARK, FROM = "ID", "Document", "Version", "Replaced", "Place", "Mark", "Came from"
THEIRS, OURS, ASKED, WHO, ANSWER = "Customer's words", "Our words", "What was asked", "Who answers", "Answer"
REASON, NOTE, STATE, AGREED_BY, AGREED_ON = "Reason for the customer", "Team note", "State", "Agreed by", "Agreed on"
AFTER, LOOKED, OUTCOME, BY, ON, CHANGED = ("After the customer's new version", "Customer's version looked at", "Outcome", "Made by",
                                           "Made on", "Changed")
COLS = (ID, DOC, VERSION, REPLACED, PLACE, MARK, FROM, THEIRS, OURS, ASKED, WHO, ANSWER, REASON, NOTE, STATE, AGREED_BY,
        AGREED_ON, AFTER, LOOKED, OUTCOME, BY, ON, CHANGED)
PAGE, WORD = "Marked on the page", "Found in Word"
OPEN, ANSWERED, AGREED = "Needs an Answer", "Answered", "Agreed"
CHOICES = {REPLACED: ("TRUE", "FALSE"), MARK: ("Strike", "Insert", "Replace", "Comment"), FROM: (PAGE, WORD),
           ANSWER: ("We Can", "We Can If", "We Cannot", "Ask the Customer"), STATE: (OPEN, ANSWERED, AGREED),
           AFTER: ("Unchanged", "The customer changed this", "The customer removed this"),
           OUTCOME: ("Accepted", "Accepted with changes", "Not accepted", "Not known yet")}
WIDE = {DOC: 28, PLACE: 30, THEIRS: 46, OURS: 46, ASKED: 40, REASON: 36, NOTE: 36, FROM: 20, CHANGED: 28, AFTER: 26, LOOKED: 24}
LAST = 5000                                      # the row the drop-downs reach, as in the other workbooks
TEXT = (
    "Stationkeeper keeps every redline of this effort here, one row each. You can read and edit it in Excel.",
    "Customer's words are the words the redline is on. Our words are what we put in. What was asked is a comment's own words.",
    "Free to change: any cell but the hidden ID; the order of tabs and columns; colours and widths. You can add tabs and "
    "columns of your own; they are kept.",
    "Please do not change: the name of a tab; the first row of the Redlines tab (the column names); the hidden ID column.",
    "A row you delete is a redline taken off the page.",
    "Close the workbook when you are done. While it is open in Excel the app cannot save to it; it keeps your redlines and "
    "saves them when the file is free.",
)
_cache = {}


class Locked(Exception):
    """The workbook is open in Excel."""


class Newer(Exception):
    """A later version of Stationkeeper wrote the workbook."""


def path_of(effort_path, effort_name):
    return os.path.join(os.path.dirname(os.path.abspath(effort_path)), NAME.format(effort_name))


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def clean(v):
    """A value as a cell can hold it: no control characters."""
    if not isinstance(v, str):
        return v
    return re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", v)[:32767]


def _stamp(p):
    try:
        st = os.stat(p)
        return st.st_mtime_ns, st.st_size
    except OSError:
        return None


def _tab(wb, name):
    return next((wb[s] for s in wb.sheetnames if s.strip().casefold() == name.casefold()), None)


def _said(wb):
    """(the kind the Read me tab says, its format)."""
    ws, kind, fmt = _tab(wb, BR.TAB), "", None
    for r in (ws.iter_rows(max_col=2, values_only=True) if ws is not None else ()):
        k = " ".join(str(r[0] or "").replace(":", " ").split()).casefold()
        if k == BR.KIND_LINE.casefold():
            kind = str(r[1] or "").strip()
        elif k == BR.FORMAT_LINE.casefold():
            fmt = r[1]
    return kind, fmt


def _is_ours(wb):
    kind, _f = _said(wb)
    return not kind or kind.casefold() == KIND.casefold()


def _heads(first):
    """{column: its index}, by name in any letter case; one named twice: the first counts."""
    out = {}
    names = {c.casefold(): c for c in COLS}
    for i, v in enumerate(first):
        c = names.get(" ".join(str(v or "").split()).casefold())
        if c and c not in out:
            out[c] = i
    return out


def read(path):
    st = _stamp(path)
    if st is None:
        return []
    hit = _cache.get(path)
    if hit and hit[0] == st:
        return [dict(r) for r in hit[1]]
    import openpyxl
    try:
        with open(path, "rb") as f:                    # read into memory: Excel or the app can save meanwhile
            wb = openpyxl.load_workbook(__import__("io").BytesIO(f.read()), data_only=True)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        diag.swallowed()                               # half written, or not a workbook: the last good reading stays
        return [dict(r) for r in hit[1]] if hit else []
    ws = _tab(wb, TAB)
    out = []
    if ws is not None and _is_ours(wb):
        rows = ws.iter_rows(values_only=True)
        at = _heads(next(rows, ()))
        if ID in at:
            for r in rows:
                got = {c: r[i] if i < len(r) and r[i] is not None else "" for c, i in at.items()}
                if str(got[ID]).strip():
                    out.append({c: got.get(c, "") for c in COLS})
    _cache[path] = (st, out)
    return [dict(r) for r in out]


# ------------------------------------------------------------------ writing
def _new(owner, made_by):
    import openpyxl
    from openpyxl.styles import Alignment, Font
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = BR.TAB
    for k, v in ((BR.KIND_LINE, KIND), (BR.OWNER_LINE, owner)):
        ws.append([k, v])
        ws.cell(ws.max_row, 1).font = Font(bold=True)
        ws.cell(ws.max_row, 2).data_type = "s"
    ws.append([])
    for t in TEXT:
        ws.append([t])
        ws.merge_cells(start_row=ws.max_row, end_row=ws.max_row, start_column=1, end_column=2)
        ws.cell(ws.max_row, 1).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[ws.max_row].height = 32
    ws.append([])
    ws.append([BR.MADE_BY, made_by]); ws.append([BR.FORMAT_LINE, FORMAT])
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 22, 80
    _redlines_tab(wb)
    return wb


def _redlines_tab(wb):
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    ws = wb.create_sheet(TAB)
    ws.append(list(COLS))
    for i, c in enumerate(COLS, 1):
        ws.cell(1, i).font = Font(bold=True); ws.cell(1, i).fill = PatternFill("solid", fgColor="DCE6F1")
        ws.column_dimensions[get_column_letter(i)].width = WIDE.get(c, 16)
    ws.column_dimensions["A"].hidden = True
    ws.freeze_panes = "A2"
    _choices(ws, {c: i for i, c in enumerate(COLS)})
    return ws


def _choices(ws, at):
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    for c, words in CHOICES.items():
        if c not in at:
            continue
        dv = DataValidation(type="list", formula1='"' + ",".join(words) + '"', allow_blank=True)
        dv.errorStyle, dv.showErrorMessage = "stop", True
        dv.errorTitle, dv.error = c[:32], f"{c} accepts {', '.join(words)}. Or leave the cell blank."
        ws.add_data_validation(dv)
        x = get_column_letter(at[c] + 1)
        dv.add(f"{x}2:{x}{LAST}")


def _put(cell, v):
    from openpyxl.styles import Alignment
    v = clean(v)
    cell.value = None if v == "" else v
    if isinstance(v, str) and v:
        cell.data_type = "s"                           # =ten and #N/A are words here, never a formula or an error
        if v[0] in "=+-@":
            cell.quotePrefix = True
    cell.alignment = Alignment(wrap_text=True, vertical="top")


def write(path, owner, put=(), drop=(), made_by="", who=""):
    with W.saving(path):
        _write(path, owner, put, drop, made_by, who)


def _write(path, owner, put, drop, made_by, who):
    import openpyxl
    if W.gone(path):
        raise W.FolderGone(2, "The effort's folder is not where it was", path)
    if os.path.isfile(path):
        try:
            wb = openpyxl.load_workbook(path)
        except PermissionError as e:
            raise Locked(path) from e
        except (zipfile.BadZipFile, KeyError, ValueError) as e:      # damaged: never written over, the changes wait
            raise OSError(f"{os.path.basename(path)} could not be read, so nothing was saved in it.") from e
        if not _is_ours(wb):
            raise OSError(f"{os.path.basename(path)} says it is {_said(wb)[0]}, so no redline was saved in it.")
        fmt = _said(wb)[1]
        if isinstance(fmt, (int, float)) and fmt > FORMAT:
            raise Newer(path)
    else:
        wb = _new(owner, made_by)
    ws = _tab(wb, TAB) or _redlines_tab(wb)
    at = _heads([c.value for c in ws[1]])
    for c in COLS:                                     # a column taken out by hand comes back at the end
        if c not in at:
            at[c] = ws.max_column
            ws.cell(1, at[c] + 1).value = c
    where = {}
    for n in range(2, ws.max_row + 1):
        v = str(ws.cell(n, at[ID] + 1).value or "").strip()
        if v:
            where.setdefault(v, n)
    stamp = f"{who} {now()}".strip()
    nxt = max(where.values(), default=1) + 1
    while any(ws.cell(nxt, k).value is not None for k in range(1, ws.max_column + 1)):
        nxt += 1                                       # a line a person typed under the table stays
    for r in put:
        n = where.get(r[ID])
        if n is None:
            n = where[r[ID]] = nxt
            nxt += 1
        for c, v in dict(r, **{CHANGED: stamp}).items():
            if c in at:
                _put(ws.cell(n, at[c] + 1), v)
    for n in sorted((where[i] for i in drop if i in where), reverse=True):
        ws.delete_rows(n)
    _save(wb, path)


def _save(wb, path):
    folder = os.path.dirname(path)
    fd, tmp = W.temp_file(folder, ".sk_", ".tmp")
    os.close(fd)
    try:
        W.save_book(wb, tmp)
        W.replace_retry(tmp, path, tries=3, wait=0.1)
    except PermissionError as e:
        raise Locked(path) from e
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    _cache.pop(path, None)
