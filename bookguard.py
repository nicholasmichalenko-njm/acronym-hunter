"""4.175.0 (RA1, claude/stationkeeper-the-record-and-the-app-direction.md, section 5d; Nicholas's card answer of
2026-12-10 16:39 MT, "Refuse it, and the app lists misses"): a standards workbook accepts only what the tools understand.

- What each column of the tools' tabs accepts: one of a list of words (the same lists the drop-downs use,
  bookwrite.choices), TRUE or FALSE, or a number inside limits (Word's own: a size from 1 to 1638 pt, a distance up to
  22 in, which is 1584 pt). A text column, a column of the person's own and a tab of the person's own accept anything.
- In Excel: each of those columns refuses a typed value outside its list or limits and says what is allowed. The words
  live on one tab, Allowed values, written by the app each time and read by the drop-downs, so the list a person sees
  is the list the tools use. Sheets are not locked: rows and columns can still be added.
- On reading: Excel checks only what is typed (a paste gets past it), so the reader checks too. A cell it cannot use is
  listed by tab, row and column with what was typed and what is allowed. A word not on a choice column's list is kept
  as written and never reaches Word (as since 4.109.0). A number outside its limits and a switch that is not TRUE or
  FALSE would be used as they are, so they are read as a blank cell (not set); a Status that is not a status is read as
  Draft, so the row waits. The cell itself is never changed: the next time the app writes the workbook it puts back
  what was typed (put_back), unless the value was set in the app since.
Standard library only (openpyxl when a workbook is dressed). Rules only (No AI); nothing leaves the PC; no Qt."""
import re

TAB = "Allowed values"
HEAD = ("Tab", "Column", "What it accepts")
ABOUT = ("The tools write this tab each time they save the workbook; the drop-downs on the other tabs read it. "
         "A change made here is written over.")

PT = 1584                                               # 22 inches: Word's own limit for a distance
_N = {
    "size (pt)": (1, 1638), "min size (pt)": (1, 1638), "max size (pt)": (1, 1638),
    "space before (pt)": (0, PT), "space after (pt)": (0, PT), "line spacing (lines, or pt if exact)": (0.06, PT),
    "left indent (pt)": (-PT, PT), "right indent (pt)": (-PT, PT), "first line (pt)": (0, PT), "hanging (pt)": (0, PT),
    "character spacing (pt)": (-PT, PT), "kerning from (pt)": (0, 1638), "order in the gallery": (0, 99),
    "width (%)": (1, 600), "cell margin top (pt)": (0, PT), "cell margin bottom (pt)": (0, PT),
    "cell margin left (pt)": (0, PT), "cell margin right (pt)": (0, PT),
    "number at (in)": (0, 22), "text at (in)": (0, 22), "left indent (in)": (0, 22), "hanging (in)": (0, 22),
    "paper width (in)": (0.1, 22), "paper height (in)": (0.1, 22), "top margin (in)": (0, 22),
    "bottom margin (in)": (0, 22), "left margin (in)": (0, 22), "right margin (in)": (0, 22),
    "header distance (in)": (0, 22), "footer distance (in)": (0, 22), "level": (1, 9), "chapter level": (1, 9),
}
# older words the reader still takes for a choice column (bookshape, stylecells): never refused
_ALSO = {
    "alignment": ("center", "both"), "line rule": ("exact", "atleast"), "vertical alignment": ("centered",),
    "theme font": ("+body", "+headings"), "outline level": ("bodytext",) + tuple(f"level{n}" for n in range(1, 10)),
    "type": ("numbering",), "separator": ("-", ".", ":", "—", "–", "emdash", "endash"),
    "used for": ("headings", "tables", "captions", "header_footer", "footnotes", "graphics"),
}
_LINE = 'a line such as "0.5, 1F3864" or "0.5, 1F3864, Double, 4", or None'
FORMS = {"Tab stops": 'stops such as "0.5; 3.25 Center; 6.5 Right Dots"', "Border above": _LINE, "Border below": _LINE,
         "Border left": _LINE, "Border right": _LINE}
_SWITCH = ("true", "false")
_YES_NO = ("yes", "no", "y", "n", "1", "0")              # the kinds of row and a page setup's switches are read this way too
_UNIT = re.compile(r"\((pt|in|%)\)\s*$")
_NAMED = re.compile(r"^=\s*[A-Za-z_][A-Za-z0-9_]*$")       # "=table_size": the value of that row on the Settings tab
SETTING = "or = and the name of a row on the Settings tab, typed as text ('=table_size)"


def tabs():
    """The tabs the tools read rows from: the only ones checked."""
    import standardsbook as SB
    import listsbook as LB
    return tuple(s[0] for s in SB.SHEETS) + (SB.FIELDS,) + tuple(LB.SHEETS)


def _known(sheet):
    return sheet in tabs()


def accepts(sheet, column):
    """{"kind": "choice", "words"} / {"kind": "switch", "words"} / {"kind": "number", "lo", "hi", "unit"}, or None for a
    column that accepts anything (text, a column or a tab of the person's own)."""
    import bookwrite as BW
    column = str(column or "").strip()
    if not column or not _known(sheet):
        return None
    words = BW.choices(sheet, column)
    if words:
        return {"kind": "switch" if tuple(words) == ("TRUE", "FALSE") else "choice", "words": tuple(words)}
    if sheet == "Styles" and column in FORMS:                # a written form (stylecells): read, never refused in Excel
        return {"kind": "form", "words": (), "says": FORMS[column]}
    lim = _N.get(column.casefold()) if column in BW.FULL.get(sheet, ()) else None   # the agreed columns only
    if lim:
        m = _UNIT.search(column)
        return {"kind": "number", "lo": lim[0], "hi": lim[1], "unit": m.group(1) if m else ""}
    return None


def _list(words):
    words = list(words)
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " or " + words[-1]


def says(sheet, column):
    """What the column accepts, in words ("" for one that accepts anything)."""
    a = accepts(sheet, column)
    if not a:
        return ""
    if a["kind"] == "form":
        return a["says"]
    if a["kind"] == "number":
        return f"a number from {a['lo']:g} to {a['hi']:g}" + (f" ({a['unit']})" if a["unit"] else "")
    return _list(a["words"])


def message(sheet, column):
    """Excel's own message when a value is refused (at most 255 characters)."""
    a = accepts(sheet, column) or {}
    msg = f"{column} accepts {says(sheet, column)}{', ' + SETTING if a.get('kind') == 'number' else ''}. Or leave the cell blank."
    return msg if len(msg) <= 255 else f"{column}: see its row on the {TAB} tab. Or leave the cell blank."


def _blank(v):
    return v is None or (isinstance(v, str) and not v.strip())


def understood(sheet, column, value, settings=None):
    """True when the reader can use the cell (a blank cell always; any letter case; the older words it still reads; in
    a number column, = and a name, which is a row of the Settings tab when settings lists its rows' names)."""
    a = accepts(sheet, column)
    if a is None or _blank(value):
        return True
    if a["kind"] == "form":
        import stylecells as SC
        if isinstance(value, (bool, int, float)):
            value = _typed(value)                                # 4.380.0: 6.5 is a stop; 0.5 alone is no border
        if not isinstance(value, str) or value.strip()[:1] in "[{":
            return True                                          # the app's older bracket form
        return not SC.tabs_read(value)[1] if column == "Tab stops" else SC.border_read(value) is not None
    if a["kind"] == "number":
        if isinstance(value, bool):
            return False
        if isinstance(value, str) and _NAMED.match(value.strip()):
            return settings is None or value.strip()[1:].strip() in settings
        try:
            x = float(value)
        except (TypeError, ValueError):
            return False
        return a["lo"] <= x <= a["hi"]
    if isinstance(value, bool):
        return a["kind"] == "switch"
    t = " ".join(str(value).split()).casefold()
    if a["kind"] == "switch":
        import bookshape as BS
        loose = column in {n for n, _r in BS.HAS} | {n for n, _k in BS.SWITCHES}
        return t in _SWITCH or (loose and t in _YES_NO)
    if t in {w.casefold() for w in a["words"]}:
        return True
    also = _ALSO.get(column.casefold(), ())
    return t in also or t.replace(" ", "") in also


def _typed(v):
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def _name_of(sheet, row):
    import bookmerge as BM
    return str(row.get(BM.KEYS.get(sheet, "Name")) or "").strip()


def check(reading, blank=True):
    """The cells of a reading (standardsbook.read, before it is reshaped) the tools cannot use:
    [{"tab", "row", "column", "typed", "raw", "allowed", "name", "volume", "set"}], in the workbook's order. blank: each such
    number or switch cell is read as not set, and a Status as Draft, in the reading itself."""
    out = []
    st = (reading.get("sheets") or {}).get("Settings")
    settings = {str(r.get("Name") or "").strip() for r in st} if st else None
    for sheet, rows in (reading.get("sheets") or {}).items():
        if not _known(sheet):
            continue
        cols = [h for h in (reading.get("headers") or {}).get(sheet) or [] if h and accepts(sheet, h)]
        if not cols:
            continue
        nos = (reading.get("rownos") or {}).get(sheet) or []
        for i, r in enumerate(rows):
            if not _name_of(sheet, r):
                continue                                         # a row with no name: the tools never read one
            for h in cols:
                v = r.get(h)
                if understood(sheet, h, v, settings):
                    continue
                # every one is kept, however many: the next write puts each back as it was typed (put_back)
                out.append({"tab": sheet, "row": nos[i] if i < len(nos) else i + 2, "column": h, "typed": _typed(v),
                            "allowed": says(sheet, h), "name": _name_of(sheet, r),
                            "raw": v if isinstance(v, (bool, int, float, str)) else _typed(v),
                            "volume": " ".join(str(r.get("Volume") or "").split()), "set": str(r.get("Set") or "").strip()})
                # A word not on a choice column's list stays in the reading as written: the app keeps it and Word
                # never gets it (specification rule 7, 4.109.0). A number, a switch and a Status would be used as
                # they are, so those are read as not set, and a Status as Draft.
                status = h.strip().casefold() == "status"
                if blank and (status or accepts(sheet, h)["kind"] in ("number", "switch")):
                    r[h] = "Draft" if status else None
    return out


def line(r):
    """One cell, in a sentence."""
    who = f" ({r['name']})" if r.get("name") else ""
    return f"{r['tab']}, row {r['row']}{who}, {r['column']}: \"{r['typed']}\" was typed. It accepts {r['allowed']}."


def said(refused, what):
    """The notice when a workbook is read: how many cells, and the first of them. [] when there is none."""
    n = len(refused or ())
    if not n:
        return []
    if n == 1:
        return [f"{what}: 1 cell could not be used. {line(refused[0])} The cell was not changed."]
    return [f"{what}: {n} cells could not be used. The first: {line(refused[0])} The cells were not changed; "
            "the standards pages list them all."]


def by_tab(refused):
    out = {}
    for r in refused or ():
        out.setdefault(r["tab"], []).append(r)
    return out


def own_count(own_cols, sheets):
    """How many columns of the person's own the tabs hold (kept, never sent to Word). An agreed column the app holds
    no value for yet is not the person's own."""
    import bookwrite as BW
    return sum(1 for s in sheets for h in (own_cols or {}).get(s) or () if h not in BW.FULL.get(s, ()))


def put_back(sheet, rows, refused):
    """Before the app writes a tab: a cell it could not use holds what was typed, unless the app has a value for it now.
    rows: the tab's rows by its column names, changed in place. Returns how many cells were put back."""
    mine = [r for r in refused or () if r.get("tab") == sheet]
    if not mine:
        return 0
    n = 0
    for row in rows:
        name = _name_of(sheet, row)
        vol = " ".join(str(row.get("Volume") or "").split())
        st = str(row.get("Set") or "").strip()
        for r in mine:
            if r["name"] != name or r.get("volume", "") != vol or r.get("set", "") != st:
                continue
            col = r["column"]
            cur = row.get(col)
            if _blank(cur) or (col.strip().casefold() == "status" and str(cur).strip() == "Draft"):
                row[col] = r.get("raw", r["typed"])
                n += 1
    return n


# ------------------------------------------------------------------ the workbook, dressed
def tab_rows(headers):
    """The Allowed values tab's rows for {tab: its header}: (tab, column, what it accepts, the words one a cell...)."""
    out = []
    for sheet, head in headers.items():
        for h in head:
            a = accepts(sheet, h)
            if a:
                out.append((sheet, h, says(sheet, h)) + tuple(a.get("words") or ()))
    return out


def write_tab(ws, headers):
    """Write the Allowed values tab into ws (an empty sheet). Returns {(tab, column): the range its words are in}."""
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter, quote_sheetname
    rows = tab_rows(headers)
    width = max([len(r) for r in rows] + [len(HEAD) + 1])
    ws.append(list(HEAD) + [f"Word {i}" for i in range(1, width - len(HEAD) + 1)])
    refs = {}
    for n, r in enumerate(rows, 2):
        ws.append(list(r))
        if len(r) > len(HEAD):
            a, b = get_column_letter(len(HEAD) + 1), get_column_letter(len(r))
            refs[(r[0], r[1])] = f"{quote_sheetname(TAB)}!${a}${n}:${b}${n}"
    ws.append([])
    ws.append([ABOUT])
    for c in ws[1]:
        c.font = Font(bold=True)
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width, ws.column_dimensions["C"].width = 20, 34, 44
    ws.freeze_panes = "A2"
    return refs


def dress(ws, sheet, head, refs=None, last=5000):
    """Each column of the tab that accepts only some values refuses the rest in Excel, with a message that says what is
    allowed. A choice or switch column gets its drop-down, read from the Allowed values tab when refs names its range."""
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    n = 0
    for i, h in enumerate(head, 1):
        a = accepts(sheet, str(h))
        if not a or a["kind"] == "form":
            continue
        letter = get_column_letter(i)
        if a["kind"] == "number":      # a number inside the limits, or = and a Settings name (as words, or typed as a formula)
            dv = DataValidation(type="custom", allow_blank=True, formula1=(
                f"IF(_xlfn.ISFORMULA({letter}2),TRUE,OR(AND(ISNUMBER({letter}2),{letter}2>={a['lo']:g},{letter}2<={a['hi']:g}),"
                f"LEFT({letter}2,1)=\"=\"))"))
        else:
            # a switch keeps its two words in the rule itself: Excel holds TRUE as a value, not as the word on the tab
            src = (None if a["kind"] == "switch" else (refs or {}).get((sheet, h))) or '"' + ",".join(a["words"]) + '"'
            dv = DataValidation(type="list", formula1=src, allow_blank=True)
        dv.errorStyle, dv.showErrorMessage = "stop", True
        dv.errorTitle, dv.error = str(sheet)[:32], message(sheet, str(h))
        ws.add_data_validation(dv)
        dv.add(f"{letter}2:{letter}{last}")
        n += 1
    return n
