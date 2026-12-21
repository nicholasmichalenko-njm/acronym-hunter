"""The Global Wall of Truth's terms (4.248.0 as the Global Wall of Truth; named by his card 2026-12-20 10:56 MT, "Global Wall
of Truth", the workbook of decision 272; his words 2026-12-20 08:39 MT: "the wall of truth for the effort can't include everything
from our master database of proper ways to write things, just those that are used and specific to the effort. So i want
it on the wall of truth if it is found in the document and it should exist on the style sheet I think"; his card 09:31
MT: "A team-level Style Sheet"). claude/stationkeeper-acronyms-direction.md, "The Global Wall of Truth and where a right
form lives".

One workbook, Global Wall of Truth.xlsx, beside Global Standards.xlsx in the Global Standards folder (the linked folder when
Settings names one), like Exclusion Lists.xlsx: every effort on every PC that reads the folder reads it. One Terms tab:

    Write it as | Never write | Kind | Note | Added from | Added

Never write holds the wrong forms, several with a semicolon between. A wrong form that differs from Write it as only by
capitals (POP for PoP) is matched as written; any other in any capitals. The app reads the workbook live and writes it
only to add or change a row; deleting a row ends the rule. A row reaches an effort's Wall of Truth only when its right
form or a wrong form is found in that effort's documents (onto_wall).

openpyxl only. Rules only (No AI); nothing leaves the PC; no Qt."""
import datetime, os, re

import diag

BOOK = "Global Wall of Truth.xlsx"                # his card 2026-12-20 10:56 MT: "Global Wall of Truth"
FORMAT = 1                                       # formats.py "global wall of truth workbook"
TAB = "Terms"
README = "Read me"
COLS = ("Write it as", "Never write", "Kind", "Note", "Added from", "Added")
KINDS = ("Acronym", "Term", "Name")
KIND = "Global Wall of Truth"
LOCKED = "Global Wall of Truth.xlsx is open in Excel, so nothing was written to it. Close it there and try again."
FROM_SHEET = "Global Wall of Truth"                 # a wall truth's source when this sheet put it there
_cache = {}


def _cfg():
    import app_gui as A
    return A.CONFIG_DIR


def path(folder=None):
    """The workbook: in folder when one is given (a test's), else beside Global Standards.xlsx."""
    if folder:
        return os.path.join(folder, BOOK)
    import teamlib
    return os.path.join(teamlib.folder(_cfg()), BOOK)


def split(text):
    return [w for w in (" ".join(x.split()) for x in re.split(r"[;\n]+", str(text or ""))) if w]


def case_only(wrong, right):
    return bool(wrong) and wrong != right and wrong.casefold() == (right or "").casefold()


def is_wrong(text, wrong, right):
    """True when text is that wrong form: as written when it differs from the right one only by capitals."""
    return text == wrong if case_only(wrong, right) else text.casefold() == wrong.casefold() and text != right


def _stamp(p):
    try:
        return (os.path.getmtime(p), os.path.getsize(p))
    except OSError:
        return None


def rows(folder=None):
    """[{"right", "wrong": [..], "kind", "note", "from", "added"}], read again when the file changed. A file that cannot
    be read keeps its last good reading."""
    import exclusionlists as XL
    p = path(folder)
    st = _stamp(p)
    if st is None:
        return []
    hit = _cache.get(p)
    if hit and hit[0] == st:
        return hit[1]
    try:
        import openpyxl
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        try:
            got = []
            if TAB in wb.sheetnames:
                ws = wb[TAB]
                hd = XL._heads(ws)
                col = {c: hd.get(c.casefold()) for c in COLS}
                if col["Write it as"] is not None:
                    for vals in ws.iter_rows(min_row=2, values_only=True):
                        get = lambda c: XL._cell(vals[col[c]]) if col[c] is not None and col[c] < len(vals) else ""  # noqa: E731
                        right = get("Write it as")
                        if right:
                            got.append({"right": right, "wrong": [w for w in split(get("Never write")) if w != right],
                                        "kind": get("Kind") or "Term", "note": get("Note"), "from": get("Added from"),
                                        "added": get("Added")})
        finally:
            wb.close()
    except Exception:  # noqa: BLE001  a half-written or foreign file: the last reading stays
        diag.swallowed()
        return hit[1] if hit else []
    _cache[p] = (st, got)
    return got


def read_ok(folder=None):
    """True when the sheet is there and its reading is this file's (not a last good reading of a file now unreadable)."""
    p = path(folder)
    rows(folder)
    hit = _cache.get(p)
    return bool(hit) and hit[0] == _stamp(p)


def find(right, folder=None):
    return next((r for r in rows(folder) if r["right"] == right), None)


def _readme(ws):
    ws.append(["This workbook is", KIND])
    ws.append(["Format", FORMAT])
    ws.append([])
    ws.append([TAB, "How a term, acronym or name is written in every effort (PoP, never POP). "
               "Never write: the wrong forms, with a semicolon between."])
    ws.append([])
    ws.append(["How it works", "Every effort reads this list. A row goes on an effort's Wall of Truth once its right form or "
               "a wrong form is found in that effort's documents; from then on the wrong form is flagged in our drafts and "
               "graphics. A wrong form that differs only by capitals is matched as written. Delete a row to end the rule."])
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 100


def _open(p):
    import openpyxl
    from openpyxl.styles import Font
    if os.path.isfile(p):
        wb = openpyxl.load_workbook(p)
        if TAB not in wb.sheetnames:
            wb.create_sheet(TAB).append(list(COLS))
        return wb
    wb = openpyxl.Workbook()
    _readme(wb.active)
    wb.active.title = README
    ws = wb.create_sheet(TAB)
    ws.append(list(COLS))
    for c in ws[1]:
        c.font = Font(bold=True)
    ws.freeze_panes = "A2"
    for letter, width in zip("ABCDEF", (24, 36, 12, 40, 24, 12)):
        ws.column_dimensions[letter].width = width
    return wb


def _save(wb, p):
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    tmp = p + ".tmp.xlsx"
    wb.save(tmp)
    try:
        os.replace(tmp, p)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    _cache.pop(p, None)


def add(right, wrong=(), kind="Term", note="", added_from="", folder=None):
    """Puts a right form on the sheet, or adds wrong forms to its row. Returns "added", "changed" or "same".
    PermissionError while Excel holds the workbook."""
    import exclusionlists as XL
    right = " ".join(str(right or "").split())
    wrong = [w for w in dict.fromkeys(" ".join(str(x).split()) for x in (wrong or ())) if w and w != right]
    if not right:
        return "same"
    p = path(folder)
    wb = _open(p)
    ws = wb[TAB]
    hd = XL._ensure_cols(ws, COLS)
    for n in range(2, ws.max_row + 1):
        if XL._cell(ws.cell(row=n, column=hd["write it as"] + 1).value) != right:
            continue
        c = ws.cell(row=n, column=hd["never write"] + 1)
        had = split(c.value)
        more = [w for w in wrong if w not in had]
        if not more:
            return "same"
        c.value = "; ".join(had + more)
        _save(wb, p)
        return "changed"
    vals = {"write it as": right, "never write": "; ".join(wrong), "kind": kind if kind in KINDS else "Term",
            "note": note, "added from": added_from, "added": datetime.date.today().isoformat()}
    n = ws.max_row + 1
    for k, v in vals.items():
        ws.cell(row=n, column=hd[k] + 1, value=v)
    _save(wb, p)
    return "added"


def remove(right, folder=None):
    """Takes a right form's row off. Returns True when one went. PermissionError while Excel holds it."""
    import exclusionlists as XL
    p = path(folder)
    if not os.path.isfile(p):
        return False
    wb = _open(p)
    ws = wb[TAB]
    hd = XL._heads(ws)
    if "write it as" not in hd:
        return False
    for n in range(ws.max_row, 1, -1):
        if XL._cell(ws.cell(row=n, column=hd["write it as"] + 1).value) == right:
            ws.delete_rows(n)
            _save(wb, p)
            return True
    return False


# ------------------------------------------------------------------ onto an effort's Wall of Truth, when found
def found_rows(found, folder=None, sheet=None):
    """The rows whose right form or a wrong form is one of the found terms (as written: a case-only wrong form exactly)."""
    found = set(found or ())
    low = {f.casefold() for f in found}
    out = []
    for r in (sheet if sheet is not None else rows(folder)):
        if r["right"] in found or any((w in found) if case_only(w, r["right"]) else (w.casefold() in low)
                                      for w in r["wrong"]):
            out.append(r)
    return out


def found_in_text(text, folder=None, sheet=None):
    """The rows whose right form or a wrong form is written in the text (whole words)."""
    text = str(text or "")
    low = text.lower()
    out = []
    for r in (sheet if sheet is not None else rows(folder)):
        def hit(w, exact):
            return re.search(r"(?<!\w)" + re.escape(w if exact else w.lower()) + r"(?!\w)", text if exact else low)
        if hit(r["right"], True) or any(hit(w, case_only(w, r["right"])) for w in r["wrong"]):
            out.append(r)
    return out


def onto_wall(rec, found_rows_):
    """Puts each row on the effort's Wall of Truth as a Term truth (Write it as, Never write, From: Global Wall of Truth), or
    adds its wrong forms to the truth already there. Returns the rights put on or changed."""
    import walloftruth as WT
    out = []
    for r in found_rows_:
        if add_to_wall(rec, r["right"], r["wrong"], source=FROM_SHEET, label=r.get("note") or ""):
            out.append(r["right"])
    return out


def off_wall(rec, folder=None):
    """4.249.0 (code review): a row taken off the Global Wall of Truth ends its rule (the Read me: "Delete a row to end the
    rule"). The wall's truths that came from the sheet (From: Global Wall of Truth) whose row is gone leave the wall. Only
    when the sheet was read: a missing or unreadable sheet takes nothing off. Returns the rights taken off."""
    import walloftruth as WT
    if not read_ok(folder):
        return []
    have = {r["right"] for r in rows(folder)}
    out = []
    for t in list(WT.items(rec)):
        if t.get("source") == FROM_SHEET and t.get("kind") in ("Term", "Name") and t.get("value") not in have:
            WT.remove(rec, t["id"])
            out.append(t.get("value"))
    return out


def wall_truth(rec, right):
    import walloftruth as WT
    return next((t for t in WT.items(rec) if t.get("kind") in ("Term", "Name") and t.get("value") == right), None)


def add_to_wall(rec, right, wrong, source="", label=""):
    """A Term truth for right on the effort's wall, with these wrong forms. True when the wall changed."""
    import walloftruth as WT
    wrong = [w for w in dict.fromkeys(wrong or ()) if w and w != right]
    t = wall_truth(rec, right)
    if t is None:
        return bool(WT.add(rec, label or right, right, "Term", [], wrong, source=source))
    more = [w for w in wrong if w not in t.get("wrong", [])]
    if not more:
        return False
    return WT.update(rec, t["id"], wrong=list(t.get("wrong", [])) + more)
