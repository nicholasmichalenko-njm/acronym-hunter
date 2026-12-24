"""Lists by type (4.152.0, LT1; claude/stationkeeper-acronyms-direction.md, "Lists by type").

His words, 2026-12-07 10:44 MT: "I need to be able to decide if I need one list that combines them all or multiple lists
for each ... I could have a list that holds all four or four lists, one for each. Or any combination of items in any
number of lists And still have those lists export in alphabetical order no matter what they contain."

A term carries only its Type (Acronym, Abbreviation, Unit, Symbol). Which list it is sent out in is a setting of the
effort: its Lists, each a name and the types it holds. Every type is in at least one list; a type may be in more than
one. Changing the lists changes no term. Kept with the effort (workspace key "acronym_lists"); an effort that has not set
them sends out one list of all four. The last lists set on this PC are offered as a starting choice, "As last set"
(settings "acronym_lists_last"), so a customer's usual layout is picked once.

TYPES, presets(), preset(key)                     the four types and the starting choices (one, two, four, as last set)
lists(ws) / set_lists(ws, xs) -> (ok, why)        the effort's lists (one list of all four when none is set)
problem(xs) -> why or ""                          a type in no list, a list with no name or no type, a name twice
type_of(row) -> one of TYPES                      the row's Type (a candidate is its type; anything else is an Acronym)
sort_key(term, meaning)                           A to Z for every type: letters, case, periods and hyphens ignored; a
                                                  Greek letter by its English name; another symbol by its meaning's first word
split(rows, xs) -> [(list, rows A to Z)]          each list's rows
names_of(row, xs) -> "A; B"                       the lists a row is sent out in (the workbook's List column)
export(session, folder, scope, approved_only)     Word, one file per list (per volume too), and the workbook
Rules only (No AI); nothing leaves the PC."""
import datetime, os, re, unicodedata

TYPES = ("Acronym", "Abbreviation", "Unit", "Symbol")
KEY, LAST = "acronym_lists", "acronym_lists_last"
ALL_FOUR = "Acronyms, Abbreviations, Units and Symbols"
PRESETS = (("one", "One list, all four"), ("two", "Two lists"), ("four", "Four lists, one per type"))


def presets():
    return PRESETS + ((("last", "As last set: " + "; ".join(x["name"] for x in _last())),) if _last() else ())


def preset(key):
    if key == "last" and _last():
        return _last()
    if key == "two":
        return [{"name": "Acronyms and Abbreviations", "types": ["Acronym", "Abbreviation"]},
                {"name": "Units and Symbols", "types": ["Unit", "Symbol"]}]
    if key == "four":
        return [{"name": n, "types": [t]} for n, t in (("Acronyms", "Acronym"), ("Abbreviations", "Abbreviation"),
                                                         ("Units", "Unit"), ("Symbols", "Symbol"))]
    return [{"name": ALL_FOUR, "types": list(TYPES)}]


def _clean(xs):
    out = []
    for x in xs or []:
        name = " ".join(str((x or {}).get("name", "")).split())
        types = [t for t in TYPES if t in ((x or {}).get("types") or [])]
        out.append({"name": name, "types": types})
    return out


def problem(xs):
    xs = _clean(xs)
    if not xs:
        return "Keep at least one list."
    for x in xs:
        if not x["name"]:
            return "Every list needs a name."
        if not x["types"]:
            return f"{x['name']} holds no type: tick at least one, or remove the list."
    names = [x["name"].casefold() for x in xs]
    if len(set(names)) != len(names):
        return "Two lists have the same name."
    left = [t for t in TYPES if not any(t in x["types"] for x in xs)]
    if left:
        return f"{' and '.join(left)} {'is' if len(left) == 1 else 'are'} in no list: every type must be in at least one."
    return ""


def _last():
    try:
        import app_gui as A
        xs = A.load_settings().get(LAST)
    except Exception:                                    # noqa: BLE001
        return None
    return _clean(xs) if xs and not problem(xs) else None


def lists(ws):
    xs = ws.get(KEY) if ws is not None else None
    if xs and not problem(xs):
        return _clean(xs)
    return preset("one")


def set_lists(ws, xs):
    why = problem(xs)
    if why:
        return False, why
    xs = _clean(xs)
    if ws is not None:
        ws.set(KEY, xs)
    try:
        import app_gui as A
        st = A.load_settings(); st[LAST] = xs; A.save_settings(st)
    except Exception:                                    # noqa: BLE001  (the effort keeps them all the same)
        pass
    return True, ""


def type_of(row):
    t = str((row or {}).get("Type", "") or "").replace(" (Candidate)", "").strip()
    for x in TYPES:
        if t.casefold().startswith(x.casefold()):
            return x
    return "Acronym"


def _letters(s):
    return re.sub(r"[.\-‐‑–\s]", "", str(s or "")).casefold()


def sort_key(term, meaning=""):
    t = " ".join(str(term or "").split())
    first = next((c for c in t if not c.isspace()), "")
    if first and not first.isalpha():
        word = next(iter(re.findall(r"[^\W\d_]+", str(meaning or ""))), "")
        return (word.casefold() or "~", _letters(t))
    if first and "GREEK" in unicodedata.name(first, ""):
        name = unicodedata.name(first).split()[-1].casefold()          # GREEK SMALL LETTER ALPHA -> alpha
        return (name + _letters(t[1:]), "")
    return (_letters(t), t)


def _sorted(rows):
    return sorted(rows, key=lambda r: sort_key(r.get("Term", ""), r.get("Definition", "")))


def split(rows, xs):
    return [(x, _sorted([r for r in rows if type_of(r) in x["types"]])) for x in _clean(xs)]


def names_of(row, xs):
    return "; ".join(x["name"] for x in _clean(xs) if type_of(row) in x["types"])


def shown_term(sess, row):
    """4.169.3 (his words 2026-12-10 13:05 MT: "I want that version to appear alongside the item it is a version of in
    the exported word and excel in parentheses and if there are multiple, separated by commas"): the Term cell of an
    exported list, the term with every form of it: its other writings (Alt forms), then the terms that are it plus a
    number or code (the session's forms). KGS (KgS, Kgs); FY (FY27). A term with none is written alone."""
    import alt_forms as AF
    term = row.get("Term", "")
    wrong = getattr(sess, "wrong_auto", None) or {}          # 4.248.0 (WT2): a wrong form is never shown with its term
    plus = sorted((t for t, base in (getattr(sess, "forms", None) or {}).items() if base == term and t not in wrong), key=str.lower)
    return AF.join_term(term, list(dict.fromkeys(AF.parse_alts(row.get(AF.ALT_COL, "")) + [t for t in plus if t])))   # one kept in both: once


def _safe(s):
    return re.sub(r"[^\w\- ]+", "", str(s or "")).strip() or "list"


def export(sess, folder, scope=None, approved_only=False):
    """The effort's lists (moved from acrrules.export_effort_lists): whole effort, per volume (one per file in Found in),
    or both; one Word file per list, A to Z, titled by the list's name; one workbook with a List column."""
    import diag
    import docxw
    import acrsay as SAY
    import datum as DT
    import acrreview as AR
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    L = sess.effort
    if L is None or not folder:
        return None
    info = sess.efforts.get(__import__("programdocs").home_name(sess)) or {}
    scope = scope or info.get("list_format", "whole")
    rows = _sorted(sess._list_rows(approved_only))
    xs = lists(getattr(sess, "ws", None))
    one = len(xs) == 1
    stamp = datetime.date.today().isoformat()
    stem = _safe(L.name).replace(" ", "_")
    made = []
    green = AR.green(getattr(sess, "ws", None))          # RG-A: a term marked Author review is a green row

    def word(path, title, rs):
        d = docxw.Doc()
        d.props = {"StationkeeperEffort": __import__("programdocs").home_name(sess), "Client": L.client, "Solicitation": L.solicitation}
        d.heading(title, 1)
        d.table(["Term", "Definition"], [[shown_term(sess, r), SAY.exported(r.get("Definition"))] for r in rs], [1800, 7560],
                [AR.GREEN if r.get("Term") in green else None for r in rs])
        d.save(path); made.append(path)

    def each(where, label, rs):
        for x, part in split(rs, xs):
            if not part and not one:
                continue                                 # a list with nothing in it makes no file
            title = ("Acronyms and Abbreviations" if one and x["name"] == ALL_FOUR else x["name"]) + f": {label}"
            tag = "" if one else "_" + _safe(x["name"]).replace(" ", "_")
            word(os.path.join(folder, f"{stem}_Acronym_List{tag}{where}_{stamp}.docx"), title, part)

    if scope in ("whole", "both"):
        each("", L.name, rows)
    if scope in ("volume", "both"):
        vols = sorted({f for r in rows for f in re.split(r"\s*;\s*", r.get("Found in", "")) if f}, key=str.lower)
        cdir = info.get("customer_dir") or ""
        cust = set(os.listdir(cdir)) if cdir and os.path.isdir(cdir) else set()
        for vname in vols:
            if vname in cust:
                continue                                   # customer documents are sources, not volumes
            rs = [r for r in rows if vname in re.split(r"\s*;\s*", r.get("Found in", ""))]
            import acrdoubt as DB                          # 4.348.0 (HP-A): the meaning this volume uses, when one is known
            rs = [dict(r, Definition=DB.meaning_of(sess, r["Term"], vname, f"From our drafts: {vname}") or r.get("Definition")) for r in rs]
            each("_" + _safe(os.path.splitext(vname)[0]), os.path.splitext(vname)[0], rs)
    wb = Workbook(); ws = wb.active; ws.title = "Acronym list"
    cols = ["Term", "Definition", "Type", "List", "Status", "Found in", "First found", "Last found", "Scan status", "Effort",
            "Client", "Solicitation"]
    ws.append(cols)
    for c in ws[1]:
        c.font = Font(bold=True)
    fixed = {"Effort": L.name, "Client": L.client, "Solicitation": L.solicitation}
    for r in rows:
        ws.append([fixed[c] if c in fixed else names_of(r, xs) if c == "List" else SAY.decision(r.get(c, "")) if c == "Status"
                   else SAY.exported(r.get(c)) if c == "Definition" else shown_term(sess, r) if c == "Term" else r.get(c, "") for c in cols])
        if r.get("Term") in green:
            for c in ws[ws.max_row]:
                c.fill = PatternFill("solid", fgColor=AR.GREEN)
    from openpyxl.styles import Alignment
    for c in ws["B"][1:]:                                # 4.187.10: each meaning on its own line
        if "\n" in str(c.value or ""):
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCDEFGHIJKL", (14, 44, 14, 30, 12, 50, 12, 12, 30, 22, 18, 18)):
        ws.column_dimensions[col].width = w
    try:                                                 # 4.249.0 (TF-B): each wrong form in our drafts and graphics
        import acrwrong as WR
        fix = WR.places_to_fix(sess) if sess is not None else []
    except Exception:  # noqa: BLE001  the list is written without the tab
        diag.swallowed()
        fix = []
    if fix:
        pf = wb.create_sheet("Places to fix")
        pf.append(list(WR.PLACES_COLS))
        for c in pf[1]:
            c.font = Font(bold=True)
        for r in fix:
            pf.append(r)
        for col, w in zip("ABCDEFGH", (16, 16, 34, 20, 30, 10, 60, 30)):
            pf.column_dimensions[col].width = w
        pf.freeze_panes = "A2"
    about = wb.create_sheet("About this list")          # 4.46.0 (decision 64): a working export names its scan
    files = sorted({os.path.basename(p) for p in (getattr(sess, "last_scan", None) or {}).get("paths", [])}
                   or {f for r in rows for f in re.split(r"\s*;\s*", r.get("Found in", "")) if f}, key=str.lower)
    import app_gui as A
    for line in (("Effort", L.name), ("List made", datetime.datetime.now().strftime("%Y-%m-%d %H:%M")),
                 ("Last scan", max((str(r.get("Last found") or "") for r in rows), default="") or "not recorded"),
                 ("Working from", DT.line(DT.state(A.CONFIG_DIR))),   # 4.47.0: the Global version's number
                 ("Lists", "; ".join(f"{x['name']} ({', '.join(x['types'])})" for x in xs)),
                 AR.GREEN_SAYS, ("Files scanned", len(files))) + tuple(("", f) for f in files):
        about.append(list(line))
    about.column_dimensions["A"].width, about.column_dimensions["B"].width = 16, 70
    xp = os.path.join(folder, f"{stem}_Acronym_List_{stamp}.xlsx")
    wb.save(xp); made.append(xp)
    diag.activity("effort_lists_exported", files=len(made), rows=len(rows), sheets=len(xs))
    return made
