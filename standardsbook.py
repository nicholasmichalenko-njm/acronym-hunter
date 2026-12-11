"""The Global Standards workbook (4.7.0; claude/stationkeeper-team-library-files-decisions-2026-11-10.md): the values of
the Global Standards in one Excel workbook that people edit in Excel or in the app. The workbook is the
truth; production_standards.json and field_recipes.json are the app's cache of it, rebuilt from it.

One row per item, wide (decision 1):
- the organizing columns first: ID (hidden; the app fills it, so a rename keeps identity), Name, Category, Status
  (Draft, Approved, Retired: only Approved rows reach the standard, templates and the macros), Changed (who, when, in
  the app or in Excel), then where they apply: Used on, Set, Menu group, Show in menu, Notes, Tags, Owner;
- then the property columns, only those some row uses, in Excel groups that collapse (Font, Paragraph, Spacing,
  Indents, Borders and shading, Numbering, Other), the key columns frozen on the left;
- "Other Word settings" last: every property without a column of its own, as text, so nothing is lost.
Columns a person adds are kept both ways and never reach Word. The Columns sheet says what each column holds.

Sheets: Styles, Table looks, Table types, Heading numbering, List numbering, Page setups, Captions, Fonts allowed,
Settings (the base fonts, sizes and margins) and Fields (the field recipes). An effort's workbook has the same sheets
and holds only that effort's changes: a blank cell means the Global Standards value.

Rules only (No AI); nothing leaves the PC."""
import copy, datetime, getpass, json, os, re, uuid

import diag
import stylecells as SC

ORG = ("ID", "Name", "Category", "Status", "Changed", "Used on", "Set", "Menu group", "Show in menu", "Notes", "Tags", "Owner")
OTHER = "Other Word settings"
VOLUME = "Volume"                            # 4.10.0: an effort's workbook only; blank means every volume
STATUSES = ("Approved", "Draft", "Retired")
GROUPS = ("Font", "Paragraph", "Spacing", "Indents", "Borders and shading", "Numbering", "Other")
_GROUP_OF = {"font": "Font", "size": "Font", "bold": "Font", "italic": "Font", "underline": "Font", "caps": "Font",
             "small_caps": "Font", "color": "Font", "hidden": "Font", "type": "Paragraph", "based_on": "Paragraph",
             "next": "Paragraph", "jc": "Paragraph", "align": "Paragraph", "keep_next": "Paragraph", "keep_lines": "Paragraph",
             "page_break_before": "Paragraph", "widow": "Paragraph", "valign": "Paragraph", "repeat": "Paragraph",
             "before": "Spacing", "after": "Spacing", "line": "Spacing", "line_rule": "Spacing", "left": "Indents",
             "right": "Indents", "first": "Indents", "hanging": "Indents", "tabs": "Indents", "number_at": "Numbering",
             "text_at": "Numbering", "fmt": "Numbering", "text": "Numbering", "restart": "Numbering", "level": "Numbering",
             "fill": "Borders and shading", "shading": "Borders and shading"}
_GROUP_OF.update(SC.GROUP)                               # 4.109.0 (FS3): the 18 values of a style the app now holds
_FIXED = ("used_on",)                     # a style's Used on is an organizing column, not a property
# (sheet, path in the standard, shape, the field that names a row)
SHEETS = (("Styles", ("style_defs",), "map", None), ("Table looks", ("row_types",), "map", None),
          ("Table types", ("table_types",), "map", None), ("Heading numbering", ("heading_numbering", "levels"), "list", "style"),
          ("List numbering", ("list_numbering", "lists"), "lists", None), ("Page setups", ("page_setups",), "map", None),
          ("Captions", ("captions",), "list", None), ("Fonts allowed", ("fonts",), "map", None))
SETTINGS = "Settings"
FIELDS = "Fields"
COLUMNS = "Columns"
ABOUT = "About"
FORMAT = 5                                   # formats.py "Global Standards workbook" (2: 4.10.0, Volume, Theme, Suggestion rules;
#                                              3: 4.58.0, the plain column names and Word's words; 4: 4.59.0, Read me, no About;
#                                              5: 4.109.0, a style's 49 values and the cell forms agreed 2026-12-03)
FIELD_COLS = (("Field code(s)", "codes"), ("Text between", "between"), ("What it does", "note"), ("Where it goes", "where"),
              ("Use case", "use_case"), ("Bookmark it needs", "bookmark"), ("What the bookmark spans", "spans"),
              ("Style it reads", "style"), ("Depends on", "depends"), ("Sample result", "sample"))
OTHER_WORDS = {"jc": "align", "align": "align", "line_rule": "rule", "fmt": "fmt", "valign": "lower", "orient": "lower"}
SETTING_ROWS = (("heading_numbering.on", "Heading numbering on"), ("list_numbering.on", "List numbering on"))


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def _label(key):
    try:
        import libstyle as LS
        lab = dict((k, n) for k, n, _t in LS.PROPS)
    except Exception:  # noqa: BLE001
        lab = {}
    out = lab.get(key) or key.replace("_", " ").replace(".", ": ").strip().capitalize()
    return out + " (value)" if out in ORG or out == OTHER else out


def group_of(key):
    k = key.split(".")[0]
    if k.startswith("border") or k in ("edges", "fill", "shading"):
        return "Borders and shading"
    return _GROUP_OF.get(k, "Other")


# ------------------------------------------------------------------ cells
def to_cell(v):
    """A value as a cell: numbers, words and yes/no as they are; lists and tables as text Excel shows and keeps."""
    if v is None:
        return None
    if isinstance(v, (bool, int, float)):
        return v
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    return str(v)


def from_cell(v):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, str):
        t = v.strip()
        if t[:1] in "[{":
            try:
                return json.loads(t)
            except ValueError:
                return v
        if t.upper() in ("TRUE", "FALSE"):
            return t.upper() == "TRUE"
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


def _flat(d, prefix=""):
    """{prop: value} with nested tables as "edges.top" keys (one level; deeper stays a cell of its own)."""
    out = {}
    for k, v in (d or {}).items():
        if isinstance(v, dict) and k not in ("override", "rules") and all(not isinstance(x, dict) for x in v.values()):
            for k2, v2 in v.items():
                out[f"{prefix}{k}.{k2}"] = v2
        else:
            out[prefix + k] = v
    return out


def _unflat(flat):
    out = {}
    for k, v in flat.items():
        if "." in k:
            a, b = k.split(".", 1)
            out.setdefault(a, {})
            if isinstance(out[a], dict):
                out[a][b] = v
        else:
            out[k] = v
    return out


def _dig(d, path):
    for p in path:
        d = (d or {}).get(p) if isinstance(d, dict) else None
    return d


def _put(d, path, v):
    for p in path[:-1]:
        d = d.setdefault(p, {})
    d[path[-1]] = v


# ------------------------------------------------------------------ the standard as rows
def rows_of(company, sheet):
    """[(name, {prop: value})] for one sheet, from the standard (the company layer, or an effort's layer)."""
    spec = next(s for s in SHEETS if s[0] == sheet)
    _n, path, shape, name_key = spec
    data = _dig(company, path)
    out = []
    if shape == "map":
        for name, props in (data or {}).items():
            out.append((str(name), _flat(props if isinstance(props, dict) else {"value": props})))
    elif shape == "list":
        for k, props in enumerate(data or []):
            if not isinstance(props, dict):
                continue
            nm = props.get(name_key) if name_key else " ".join(str(props.get(x) or "") for x in ("label", "part")).strip()
            out.append((str(nm or f"Row {k + 1}"), _flat(props)))
    elif shape == "lists":
        for lst in data or []:
            for lv, props in enumerate(lst.get("levels") or [], 1):
                out.append((f"{lst.get('name', 'List')} {lv}", dict(_flat(props), **{"list": lst.get("name", ""), "level": lv})))
    return out


def _clean(props):
    """A row's values without the empty ones (a blank cell and a value never set are the same)."""
    return {k: v for k, v in (props or {}).items() if v is not None and v != "" and v != {}}   # 4.58.0: {} is not set


def _same(props):
    """4.58.0: a row's values as compared: a table type's kinds of row are a set (the Has columns give no order)."""
    if isinstance(props.get("roles"), list):
        return dict(props, roles=sorted(map(str, props["roles"])))
    if isinstance(props.get("tabs"), list):                     # 4.109.0: tab stops are read back in the order of the page
        return dict(props, tabs=sorted(props["tabs"], key=lambda t: float(t[0]) if t else 0))
    return props


def put_rows(company, sheet, rows):
    """Write a sheet's [(name, {prop: value})] back into the standard (a new copy); rows keep the workbook's order."""
    spec = next(s for s in SHEETS if s[0] == sheet)
    _n, path, shape, _name_key = spec
    c = copy.deepcopy(company)
    if shape == "map":
        _put(c, path, {name: _unflat(props) for name, props in rows})
    elif shape == "list":
        _put(c, path, [_unflat(props) for _name, props in rows])
    elif shape == "lists":
        lists = []
        for _name, props in rows:
            p = dict(props)
            ln = p.pop("list", "") or "List"
            p.pop("level", None)
            if not lists or lists[-1]["name"] != ln:
                lists.append({"name": ln, "levels": []})
            lists[-1]["levels"].append(_unflat(p))
        _put(c, path, lists)
    return c


# ------------------------------------------------------------------ writing
def _meta(company, sheet):
    return ((company.get("book_meta") or {}).get(sheet) or {})


def _columns(rows, known=()):
    """The property columns some row uses, by group then first use."""
    seen = []
    for _n, props in rows:
        for k, v in props.items():
            if k not in seen and k not in _FIXED and v is not None:
                seen.append(k)
    for k in known:
        if k not in seen:
            seen.append(k)
    return sorted(seen, key=lambda k: (GROUPS.index(group_of(k)), seen.index(k)))


def book_rows(company, recipes=None):
    """{sheet: [row dict by column]} and {sheet: [property keys]}: what the workbook holds for this standard."""
    sheets, cols = {}, {}
    for sheet, _p, _s, _k in SHEETS:
        meta = _meta(company, sheet)
        rows = rows_of(company, sheet)
        held = [(n, p) for n, p in (meta.get("_held") or {}).items()]            # Draft and Retired rows wait here
        allrows = rows + [(n, p) for n, p in held if n not in dict(rows)]
        extra = [x for x in (meta.get("_sets") or []) if isinstance(x, dict) and x.get("name")]   # 4.110.0: Name and Set
        keys = _columns(allrows + [(x["name"], x.get("props") or {}) for x in extra])
        cols[sheet] = keys
        out = []
        for name, props in allrows:
            m = meta.get(name) or {}
            r = {"ID": m.get("id") or uuid.uuid4().hex[:10], "Name": name, "Category": m.get("category", ""),
                 "Status": m.get("status") or ("Approved" if name not in dict(held) else "Draft"),
                 "Changed": m.get("changed", ""), "Used on": props.get("used_on") or m.get("used_on", ""),
                 "Set": m.get("set", ""), "Menu group": m.get("menu_group", ""), "Show in menu": m.get("show_in_menu", ""),
                 "Notes": m.get("notes", ""), "Tags": m.get("tags", ""), "Owner": m.get("owner", "")}
            for k in keys:
                r[k] = props.get(k)
            r[OTHER] = m.get("other", "")
            r.update(m.get("own") or {})
            out.append(r)
        out += __import__("stylerows").book_rows(extra, keys)   # 4.110.0: a set's own row, as the workbook had it
        sheets[sheet] = out
    sheets[SETTINGS] = [{"Name": k, "Value": v} for k, v in sorted((company.get("variables") or {}).items())] + \
        [{"Name": lab, "Value": _dig(company, key.split("."))} for key, lab in SETTING_ROWS
         if _dig(company, key.split(".")) is not None]                 # an effort's book: only what it sets
    fr = []
    for r in recipes or []:
        x = r.get("extra") or {}
        row = {"ID": r.get("id", ""), "Name": r.get("name", ""), "Category": x.get("category", r.get("where", "")),
               "Status": x.get("status", "Approved"), "Changed": x.get("changed", ""), "Menu group": x.get("menu_group", ""),
               "Show in menu": x.get("show_in_menu", ""), "Notes": x.get("notes", ""), "Tags": x.get("tags", ""),
               "Owner": x.get("owner", ""), OTHER: x.get("other", "")}
        for lab, key in FIELD_COLS:
            v = r.get(key)
            row[lab] = " | ".join(v) if isinstance(v, list) else (v or "")
        if not row.get("Sample result") and r.get("codes"):              # worked out on the sample page (fieldpreview)
            try:
                import fieldpreview as FP
                txt, known = FP.recipe(r["codes"], r.get("between", ""), label=FP.label_of(r["codes"]))
                row["Sample result"] = txt if known else ""
            except Exception:  # noqa: BLE001
                diag.swallowed()
        row.update(x.get("own") or {})
        fr.append(row)
    sheets[FIELDS] = fr
    return sheets, cols


def _with_volumes(sheets, cols, volumes):
    """4.10.0: an effort's workbook: the every-volume rows (Volume blank), then each volume's own rows."""
    for sheet, _p, _s, _k in SHEETS:
        for r in sheets[sheet]:
            r[VOLUME] = ""
    for r in sheets[SETTINGS]:
        r[VOLUME] = ""
    for label, lay in volumes:
        s2, c2 = book_rows(lay)
        for sheet, _p, _s, _k in SHEETS:
            for r in s2[sheet]:
                r[VOLUME] = label
                sheets[sheet].append(r)
            seen = cols[sheet] + [k for k in c2[sheet] if k not in cols[sheet]]
            cols[sheet] = sorted(seen, key=lambda k: (GROUPS.index(group_of(k)), seen.index(k)))
        for r in s2[SETTINGS]:
            r[VOLUME] = label
            sheets[SETTINGS].append(r)
    return sheets, cols


def _open_kept(path):
    """4.56.2 (the one-system rule): the workbook as it is, so a sheet the app does not know (a Read me, a list the
    Stationkeeper Macros keep, a sheet of the person's own) is still there after the app writes. Before, the app wrote
    a new workbook each time and such a sheet was lost. A workbook that is not there or cannot be opened: a new one."""
    import openpyxl
    if os.path.isfile(path):
        try:
            return openpyxl.load_workbook(path)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    return wb


def _fresh(wb, name):
    """The app's own sheet, written new in the place it had (people may put the sheets in any order)."""
    if name in wb.sheetnames:
        i = wb.sheetnames.index(name)
        wb.remove(wb[name])
        return wb.create_sheet(name, i)
    return wb.create_sheet(name)


BEFORE = "Workbooks as they were before 4.58"   # 4.58.0: in the config folder, one copy per workbook


def disk_format(path):
    """The format number a workbook on disk states on its About sheet (None when it states none)."""
    import openpyxl
    try:
        wb = openpyxl.load_workbook(path, read_only=True)
    except Exception:  # noqa: BLE001
        return None
    try:
        for name in [s for s in wb.sheetnames if s.strip().casefold() in ("read me", "about")]:   # 4.59.0: Read me too
            for row in wb[name].iter_rows(values_only=True):
                if row and str(row[0] or "").strip().casefold() == "format" and len(row) > 1:
                    try:
                        return int(float(row[1]))
                    except (TypeError, ValueError):
                        return None
    finally:
        wb.close()
    return None


def keep_before(path, keep_dir):
    """4.58.0: before the first write in the plain shape over a workbook written in an older format, a copy of it as it
    was is kept in the config folder. Once: a copy already kept for that file is never written over. Returns its path."""
    import shutil
    if not keep_dir or not os.path.isfile(path):
        return None
    n = disk_format(path)
    if n is not None and n >= 3:                                # 4.59.0: only a workbook from before the plain names
        return None
    d = os.path.join(keep_dir, BEFORE)
    base = os.path.splitext(os.path.basename(path))[0]
    tag = __import__("hashlib").sha256(os.path.normcase(os.path.abspath(path)).encode("utf-8")).hexdigest()[:8]
    dst = os.path.join(d, f"{base} as it was ({tag}).xlsx")
    if os.path.isfile(dst):
        return dst
    os.makedirs(d, exist_ok=True)
    shutil.copyfile(path, dst + ".tmp")
    os.replace(dst + ".tmp", dst)
    diag.activity("workbook_kept_before_plain_names")
    return dst


def write(path, company, recipes=None, own_cols=None, lists=None, volumes=None, keep_dir=None, kind=None, owner=None,
          refused=None):
    """Write the workbook (to a .tmp, then in place). kind, owner (4.59.0): what its Read me tab says it is and whose
    (Global Standards by default; Effort Standards for an effort's). keep_dir (4.58.0): the config folder, where a workbook written in
    an older format is copied once before the plain shape is written over it. own_cols: {sheet: [column names people added]}, kept. volumes
    (an effort's workbook): [(volume name, its own layer)], written as rows with a Volume column. Raises
    PermissionError when Excel has it open; the caller waits and says so. refused (4.175.0): the cells the last reading
    could not use (bookguard.check); each is written back as it was typed unless the app has a value for it now."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    sheets, cols = book_rows(company, recipes)
    org = ORG
    if volumes is not None:
        sheets, cols = _with_volumes(sheets, cols, volumes)
        org = ORG[:2] + (VOLUME,) + ORG[2:]
    keep_before(path, keep_dir)                                 # 4.58.0: the workbook as it was, before the new shape
    wb = _open_kept(path)                                       # 4.56.2: sheets the app does not know stay as they are
    make = lambda name: _fresh(wb, name)                        # noqa: E731
    head = Font(bold=True)
    fill = PatternFill("solid", fgColor="DCE6F1")
    colsheet = [("Sheet", "Column", "Key", "Group", "What it holds")]
    import bookwrite as BW                                      # 4.58.0: the plain shape, written
    lab = lambda _sheet, k: _label(k)                           # noqa: E731
    labelled, keyof = {}, {}
    for sheet, _p, _s, _k in SHEETS:
        own = list((own_cols or {}).get(sheet) or [])
        rows = []
        for r in sheets[sheet]:
            d = {h: r.get(h) for h in org}
            for k in cols[sheet]:
                d[_label(k)] = r.get(k)
            d[OTHER] = r.get(OTHER)
            for h in own:
                if h in r:
                    d[h] = r[h]
            rows.append(d)
        labelled[sheet] = rows
        known = list(cols[sheet]) + [k for k in __import__("bookshape").KEYS.get(sheet, ()) if k not in cols[sheet]]
        if sheet == "Styles":
            import libstyle as LS
            known += [k for k, _n, _t in LS.PROPS if k not in known]
        keyof[sheet] = {BW.plain_name(sheet, _label(k)): k for k in known if k not in ("roles", "override", "rules")}
    BW.convert(labelled, {sh: _meta(company, sh) for sh, _p, _s, _k in SHEETS}, lab, effort=volumes is not None)
    import bookguard as BG                                      # 4.175.0: only what the tools understand
    dressing, heads = [], {}
    for sheet, _p, _s, _k in SHEETS:
        BG.put_back(sheet, labelled[sheet], refused)
    for sheet, _p, _s, _k in SHEETS:
        ws = make(sheet)
        own = list((own_cols or {}).get(sheet) or [])
        header = BW.header(sheet, org, labelled[sheet], OTHER, own)
        ws.append(header)
        for r in labelled[sheet]:
            ws.append([to_cell(r.get(h)) for h in header])
        _dress(ws, header, head, fill, get_column_letter)
        dressing.append((ws, sheet, header, len(org) + 1)); heads[sheet] = header
        if sheet != "Fonts allowed":                             # Fonts allowed is read by its own names (bookshape)
            for h in header:
                k = keyof[sheet].get(h)
                if k:
                    colsheet.append((sheet, h, k, BW.group_of(sheet, h, k), ""))
        for h in header:
            if h in own and h not in keyof[sheet]:
                colsheet.append((sheet, h, "", "Yours", "A column you added: kept, never sent to Word"))
    ws = make(SETTINGS)
    sh = ["Name", VOLUME, "Value", "Notes"] if volumes is not None else ["Name", "Value", "Notes"]
    ws.append(sh)
    for r in sheets[SETTINGS]:
        ws.append([r["Name"]] + ([r.get(VOLUME, "")] if volumes is not None else []) + [to_cell(r["Value"]), ""])
    _dress(ws, sh, head, fill, get_column_letter, freeze="B2")
    ws = make(FIELDS)
    own = list((own_cols or {}).get(FIELDS) or [])
    header = ["ID", "Name", "Category", "Status", "Changed"] + [lab for lab, _k in FIELD_COLS] + \
        ["Menu group", "Show in menu", "Notes", "Tags", OTHER] + own
    ws.append(header)
    BG.put_back(FIELDS, sheets[FIELDS], refused)
    for r in sheets[FIELDS]:
        ws.append([to_cell(r.get(h)) for h in header])
    _dress(ws, header, head, fill, get_column_letter)
    dressing.append((ws, FIELDS, header, len(header) + 1)); heads[FIELDS] = header
    if volumes is None:                                         # 4.10.0: the theme's colors and fonts (the team's book)
        import themebook as TB
        ws = make(TB.SHEET)
        ws.append(list(TB.COLS))
        for r in TB.rows(company):
            ws.append([r[c] for c in TB.COLS])
        _dress(ws, list(TB.COLS), head, fill, get_column_letter, freeze="B2")
        ws.column_dimensions["C"].width = 48
    for sheet, (cols, rows) in (lists or {}).items():          # 4.7.1: the team's small lists (listsbook)
        ws = make(sheet)
        own = [h for h in (own_cols or {}).get(sheet) or [] if h not in cols]
        cols = list(cols) + (["Status"] if sheet == "Phrases" and "Status" not in cols else [])   # 4.58.0: always
        ws.append(list(cols) + own)
        cells = [dict({c: _list_cell(sheet, c, r) for c in cols}, **{h: (r.get("_own") or {}).get(h) for h in own}) for r in rows]
        BG.put_back(sheet, cells, refused)
        for r in cells:
            ws.append([to_cell(r.get(c)) for c in list(cols) + own])
        _dress(ws, list(cols) + own, head, fill, get_column_letter, freeze="B2")
        dressing.append((ws, sheet, list(cols) + own, len(cols) + len(own) + 1)); heads[sheet] = list(cols) + own
    import bookreadme as BR                                     # 4.59.0: the Read me tab says what it is; About goes
    BR.write(wb, kind or (BR.EFFORT if volumes is not None else BR.GLOBAL), owner or "", FORMAT,
             ("Stationkeeper " + str(getattr(diag, "VERSION", "") or "")).strip())
    refs = BG.write_tab(make(BG.TAB), heads)                    # the words the drop-downs read, on one tab
    for ws, sheet, header, start in dressing:
        BW.dress(ws, sheet, header, start, refs)
    ws = make(COLUMNS)
    for row in colsheet:
        ws.append(list(row))
    for c in ws[1]:
        c.font = head
    wb.active = 0
    tmp = path + ".tmp.xlsx"
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    wb.save(tmp)
    try:
        os.replace(tmp, path)
    except PermissionError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return path


LIST_CELLS = (("Authors", "Efforts"), ("Document types", "Words that find it"))   # 4.58.0: several names, semicolons


def _list_cell(sheet, col, r):
    v = r.get(col)
    if sheet == "Phrases" and col == "Status":
        return str(v or "").strip().capitalize() if str(v or "").strip().capitalize() in STATUSES else "Approved"
    if (sheet, col) in LIST_CELLS:
        if isinstance(v, (list, tuple)):
            return "; ".join(str(x).strip() for x in v if str(x).strip())
        if isinstance(v, str) and "," in v and ";" not in v:
            return "; ".join(x.strip() for x in v.split(",") if x.strip())
    return v


def _dress(ws, header, head, fill, letter, freeze="C2"):
    for c in ws[1]:
        c.font = head
        c.fill = fill
    for i, h in enumerate(header, 1):
        ws.column_dimensions[letter(i)].width = max(10, min(40, len(str(h)) + 4))
    if header and header[0] == "ID":
        ws.column_dimensions["A"].hidden = True
    ws.freeze_panes = freeze
    for row in ws.iter_rows(min_row=2):                         # "=caption_font" stays words, never a formula
        for c in row:
            if isinstance(c.value, str) and c.value.startswith("="):
                c.data_type = "s"


# ------------------------------------------------------------------ reading
def read(path):
    """{"sheets": {sheet: [row dict]}, "headers": {sheet: [header]}, "problems": [text]}. A sheet that cannot be read
    is reported; nothing is half-read (the caller keeps its last good reading)."""
    import openpyxl
    out = {"sheets": {}, "headers": {}, "problems": [], "rownos": {}, "refused": []}
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=False)
    except Exception as e:  # noqa: BLE001
        out["problems"].append(f"The workbook could not be opened ({type(e).__name__}).")
        return out
    try:
        for ws in wb.worksheets:
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                continue
            header = [str(h).strip() if h is not None else "" for h in rows[0]]
            out["headers"][ws.title] = header
            got, nos = [], []
            for n, vals in enumerate(rows[1:], 2):
                if vals is None or all(v is None or (isinstance(v, str) and not v.strip()) for v in vals):
                    continue
                got.append({h: v for h, v in zip(header, vals) if h})
                nos.append(n)
            out["sheets"][ws.title], out["rownos"][ws.title] = got, nos
    finally:
        wb.close()
    import bookshape as BS                                      # 4.57.0: the plain column names, read as today's
    n = BS.format_of(out)
    import bookreadme as BR                                     # 4.59.0: what its Read me tab says it is
    out["kind"], out["owner"] = BR.kind_of(out)
    if n is not None and n > FORMAT:
        out["problems"].append(BS.FORMAT_NEWER)
        return out
    import bookguard as BG                                      # 4.175.0: a cell the tools cannot use is listed and
    out["refused"] = BG.check(out)                              # read as blank; the workbook itself is not touched
    return BS.old_shape(out)


def wrong_kind(path, expect):
    """4.59.0: the reason the workbook at path is not taken as expect ("Global Standards" or "effort"), or None. A workbook that
    says it is the other kind is not read and never written over."""
    import bookreadme as BR
    return BR.refused(read(path), expect) if os.path.isfile(path) else None


def newer(path):
    """4.57.0: the workbook states a format this version does not know. It is not read and never written over."""
    import bookshape as BS
    return os.path.isfile(path) and BS.FORMAT_NEWER in read(path)["problems"]


def split_volumes(book, labels=()):
    """4.10.0: an effort's workbook read as one reading per volume: {"": the every-volume rows, name: that volume's rows}.
    labels: volume names to include even with no rows (a volume whose rows were all taken out)."""
    found = {""} | {str(x) for x in labels}
    for sheet, rows in book["sheets"].items():
        if VOLUME in (book["headers"].get(sheet) or []):
            found |= {" ".join(str(r.get(VOLUME) or "").split()) for r in rows}
    out = {}
    for lab in found:
        b = {"sheets": {}, "headers": book["headers"], "problems": list(book.get("problems") or []),
             "aside": book.get("aside") or {}, "leave": book.get("leave") or set()}
        pf = book.get("plain_fonts")
        if pf:                                                  # 4.58.0: each volume's own font rows
            import bookshape as BS
            b["plain_fonts"] = {"rows": [r for r in pf["rows"] if " ".join(str(r.get(VOLUME) or "").split()) == lab],
                                "seen": {k: v for k, v in pf["seen"].items() if k.partition(BS.SEP)[0] == lab}}
        for sheet, rows in book["sheets"].items():
            if VOLUME in (book["headers"].get(sheet) or []):
                b["sheets"][sheet] = [r for r in rows if " ".join(str(r.get(VOLUME) or "").split()) == lab]
            else:
                b["sheets"][sheet] = rows
        out[lab] = b
    return out


def _key_map(book, sheet):
    """Header -> property key for a sheet, from the Columns sheet (the app's own labels as a fallback)."""
    import bookshape as BS
    m = dict(BS.key_map(sheet))                                 # 4.57.0: a workbook with no Columns sheet is read too
    for r in book["sheets"].get(COLUMNS, []):
        if r.get("Sheet") == sheet and r.get("Column") and r.get("Key"):
            m[str(r["Column"]).strip()] = str(r["Key"]).strip()
    return m


def apply(company, recipes, book, user=None, removed_answer=None):
    """The standard and recipes the workbook says, from a reading. Returns {"company", "recipes", "own_cols",
    "changed": [(sheet, name)], "removed_cols": [(sheet, key)], "problems"}. A property column that disappeared since
    the last write is listed in removed_cols; removed_answer "drop" takes it off every row, "keep" (the default until
    the person answers) keeps the values as they were."""
    c = copy.deepcopy(company)
    meta_all = copy.deepcopy(c.get("book_meta") or {})
    who = user or getpass.getuser()
    res = {"changed": [], "removed_cols": [], "problems": list(book.get("problems") or []), "own_cols": {}}
    if res["problems"]:
        res.update(company=company, recipes=recipes)
        return res
    for sheet, _p, _s, _k in SHEETS:
        if sheet not in book["sheets"]:
            continue
        header = book["headers"].get(sheet) or []
        kmap = _key_map(book, sheet)
        prop_cols = [h for h in header if h in kmap]
        own = [h for h in header if h and h not in ORG and h not in (OTHER, VOLUME) and h not in kmap]
        res["own_cols"][sheet] = own
        before = dict(rows_of(c, sheet))
        old_meta = meta_all.get(sheet) or {}
        last_cols = set((old_meta.get("_cols") or []))
        here = {kmap[h] for h in prop_cols}
        gone = [k for k in last_cols if k not in here]
        for k in gone:
            res["removed_cols"].append((sheet, k))
        kept_cols = set() if removed_answer == "drop" else set(gone)     # a column taken out is asked about until answered
        new_rows, held, meta = [], {}, {"_cols": sorted(here | kept_cols)}
        aside = {str(x).casefold() for x in (book.get("aside") or {}).get(sheet) or ()} - {k.casefold() for k in before}
        if sheet in (book.get("leave") or ()):
            meta["_leave"] = True                               # 4.57.0: read, and left on its sheet as the person has it
        if sheet == "Fonts allowed" and book.get("plain_fonts"):  # 4.58.0: written back as it was where not changed
            meta["_plain_rows"] = book["plain_fonts"]["rows"]
            meta["_plain_seen"] = book["plain_fonts"]["seen"]
        id_name = {m.get("id"): n for n, m in old_meta.items() if isinstance(m, dict) and m.get("id")}
        import stylerows as SR                                  # 4.110.0 (FS4, U2): on Styles, Name and Set together
        set_rows = SR.set_rows(book["sheets"][sheet]) if sheet == "Styles" else set()
        if sheet == "Styles":
            meta["_sets"] = []
        for k, r in enumerate(book["sheets"][sheet]):
            name = str(r.get("Name") or "").strip()
            if not name:
                continue
            if k in set_rows:                                      # a set's own row: kept apart, written back as it is
                meta["_sets"].append(SR.set_row(r, kmap, prop_cols, own))
                continue
            props = {}
            rid = str(r.get("ID") or "").strip()
            was = id_name.get(rid)
            base = dict(before.get(was or name) or {})
            for h in prop_cols:
                props[kmap[h]] = from_cell(r.get(h))
            for k in gone:                                          # a column people took out
                if removed_answer == "drop":
                    continue
                if k in base:
                    props[k] = base[k]
            other = r.get(OTHER)
            if other:
                try:
                    extra = json.loads(other) if str(other).strip()[:1] == "{" else {}
                    import bookshape as BS
                    for k, v in extra.items():               # 4.58.0: Word's words or the older ones, the same value
                        props.setdefault(k, BS._word(OTHER_WORDS[k], v) if k in OTHER_WORDS else v)
                except ValueError:
                    res["problems"].append(f"{sheet}, {name}: Other Word settings is not readable; kept as it was.")
            props = _clean(props)
            if sheet == "Styles" and r.get("Used on"):
                props["used_on"] = str(r["Used on"])
            status = str(r.get("Status") or "Approved").strip().capitalize()
            status = status if status in STATUSES else "Approved"
            held_before = old_meta.get("_held") or {}               # 4.58.0: a row kept aside is compared with itself
            old_props = _clean(before.get(was or name) if (was or name) in before else held_before.get(was or name))
            m = {"id": rid or uuid.uuid4().hex[:10], "category": r.get("Category") or "", "status": status,
                 "changed": r.get("Changed") or "", "set": r.get("Set") or "", "menu_group": r.get("Menu group") or "",
                 "show_in_menu": r.get("Show in menu") or "", "notes": r.get("Notes") or "", "tags": r.get("Tags") or "",
                 "owner": r.get("Owner") or "", "other": other or "", "own": {h: r.get(h) for h in own if r.get(h) is not None}}
            named_look = name.casefold() in aside and was is None and name not in old_meta
            if (_same(props) != _same(old_props) or was not in (None, name)) and not named_look:   # 4.58.0: a type's own look,
                m["changed"] = f"{who} {_now()} (Excel)"           # written by the app: the type's row carries a change
                res["changed"].append((sheet, name))
            meta[name] = m
            if status == "Approved" and name.casefold() not in aside:
                new_rows.append((name, props))
            else:
                held[name] = props
        meta["_held"] = held
        meta_all[sheet] = meta
        if new_rows or _dig(c, _p) not in (None, [], {}):          # an empty sheet never empties what was not there
            c = put_rows(c, sheet, new_rows)
    st = book["sheets"].get(SETTINGS)
    if st:
        labs = {lab: key for key, lab in SETTING_ROWS}
        var = dict(c.get("variables") or {})
        for r in st:
            n = str(r.get("Name") or "").strip()
            if not n:
                continue
            v = from_cell(r.get("Value"))
            if n in labs:
                if v is not None:
                    _put(c, labs[n].split("."), bool(v))
            elif v is None:
                if var.pop(n, None) not in (None, ""):          # blank: not set here (the default below holds)
                    res["changed"].append((SETTINGS, n))
            elif var.get(n) != v:
                var[n] = v
                res["changed"].append((SETTINGS, n))
        c["variables"] = var
    c["book_meta"] = meta_all
    th = book["sheets"].get("Theme")
    if th is not None:                                          # 4.10.0: the theme's colors and fonts
        import themebook as TB
        t, probs, names = TB.apply(c, th)
        res["problems"] += probs
        if t is not None:
            c["theme"] = t
            res["changed"] += [(TB.SHEET, n) for n in names]
    new_recipes = recipes
    fr = book["sheets"].get(FIELDS)
    if fr is not None:
        header = book["headers"].get(FIELDS) or []
        known = {"ID", "Name", "Category", "Status", "Changed", "Menu group", "Show in menu", "Notes", "Tags", OTHER} | \
            {lab for lab, _k in FIELD_COLS}
        own = [h for h in header if h and h not in known]
        res["own_cols"][FIELDS] = own
        old = {r.get("id"): r for r in recipes or []}
        new_recipes = []
        for r in fr:
            name = str(r.get("Name") or "").strip()
            if not name:
                continue
            x = {"category": r.get("Category") or "", "status": str(r.get("Status") or "Approved"),
                 "changed": r.get("Changed") or "", "menu_group": r.get("Menu group") or "",
                 "show_in_menu": r.get("Show in menu") or "", "notes": r.get("Notes") or "", "tags": r.get("Tags") or "",
                 "other": r.get(OTHER) or "", "own": {h: r.get(h) for h in own if r.get(h) is not None}}
            rec = {"id": str(r.get("ID") or "") or uuid.uuid4().hex[:10], "name": name, "extra": x}
            for lab, key in FIELD_COLS:
                v = r.get(lab)
                rec[key] = [s.strip() for s in str(v).split("|") if s.strip()] if key == "codes" else (str(v) if v is not None else "")
            o = old.get(rec["id"])
            if o is None or any((o.get(k) or ("" if k != "codes" else [])) != rec[k] for _l, k in FIELD_COLS if k != "sample") \
                    or o.get("name") != name:                    # Sample result is worked out when blank: not a change
                x["changed"] = f"{who} {_now()} (Excel)"
                res["changed"].append((FIELDS, name))
            new_recipes.append(rec)
    res.update(company=c, recipes=new_recipes)
    return res


def stamp_app_changes(old_company, new_company, user=None):
    """Mark the rows the app changed (Changed: who, when, in the app) in new_company's book_meta. Returns the names."""
    who = user or getpass.getuser()
    meta_all = new_company.setdefault("book_meta", {})
    out = []
    for sheet, _p, _s, _k in SHEETS:
        a, b = dict(rows_of(old_company, sheet)), dict(rows_of(new_company, sheet))
        meta = meta_all.setdefault(sheet, {})
        for name, props in b.items():
            if _clean(a.get(name)) != _clean(props):
                meta.setdefault(name, {})["changed"] = f"{who} {_now()} (app)"
                out.append((sheet, name))
    return out


def row_hashes(company):
    """{"sheet/name": fingerprint} of every row's values, to tell which rows the app changed since the last write."""
    import hashlib
    out = {}
    for sheet, _p, _s, _k in SHEETS:
        for name, props in rows_of(company, sheet):
            out[f"{sheet}/{name}"] = hashlib.sha256(json.dumps(_clean(props), sort_keys=True, default=str).encode()).hexdigest()[:12]
    return out


def stamp_since(company, last_hashes, user=None):
    """Changed (who, when, in the app) on every row whose values differ from last_hashes. Returns the row keys."""
    who = user or getpass.getuser()
    meta_all = company.setdefault("book_meta", {})
    out = []
    for key, h in row_hashes(company).items():
        if last_hashes and last_hashes.get(key) != h:
            sheet, name = key.split("/", 1)
            meta_all.setdefault(sheet, {}).setdefault(name, {})["changed"] = f"{who} {_now()} (app)"
            out.append(key)
    return out


def remember_cols(company):
    """After a write: the property columns each sheet now has, so a column people take out is noticed."""
    meta_all = company.setdefault("book_meta", {})
    _sheets, cols = book_rows(company)
    for sheet, keys in cols.items():
        meta_all.setdefault(sheet, {})["_cols"] = sorted(keys)
    return company


def conflict_copies(path):
    """OneDrive's and SharePoint's copies of the workbook ("Global Standards-PCNAME.xlsx"): reported, never read."""
    d, base = os.path.dirname(path), os.path.splitext(os.path.basename(path))[0]
    try:
        return sorted(f for f in os.listdir(d) if f.lower().endswith(".xlsx") and f != os.path.basename(path)
                      and re.match(re.escape(base) + r"[-\s(]", f, re.I) and not f.startswith("~$"))
    except OSError:
        diag.swallowed()
        return []
