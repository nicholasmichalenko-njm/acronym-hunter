"""Reading a compliance matrix made outside the app (4.366.0, open item 293; claude/stationkeeper-matrix-direction.md,
"A matrix made outside the app"): the sheet and the heading row that read most like a matrix, what each heading is,
and the rows under them. What the person changes is remembered for the next file with the same headings, on this PC
(outside_matrix.json). The file is only read. outsideplan.py matches the rows. Rules only; nothing leaves the PC."""
import datetime
import hashlib
import json
import os
import re

import diag

FILE = "outside_matrix.json"
WORD = (".docx", ".docm")
FILES = "Matrix (*.xlsx *.xlsm *.docx *.docm)"         # the file window's filter
FORMAT = 1                                            # formats.py "outside matrix columns"
KEEP = 60                                             # files' headings remembered, the newest kept
ROLES = (("requirement", "Requirement"), ("ref", "Reference"), ("source", "Source"), ("type", "Type"), ("volume", "Volume"),
         ("section", "Section"), ("owner", "Owner"), ("status", "Status"), ("notes", "Notes"), ("own", "A column of our own"), ("", "Not used"))
MANY = ("notes", "own", "")                           # what more than one column can be
LOOK = 30                                             # rows looked at for the headings
GAP = 500                                             # rows with nothing in them before the sheet is taken to have ended

_GUESS = tuple((r, re.compile(p)) for r, p in (
    ("", r"^(#|no|id|item|row|order|s no)$|\b(req|reqt|requirement|item|row|matrix|line)s? ?(#|no\b|num\b|number|id\b)"),
    ("status", r"status|\bcompliant\b|complete"),
    ("owner", r"\bowner|author|assign|responsib|\blead\b|\bpoc\b|writer"),
    ("section", r"(proposal|response|our|outline|volume|vol) ?/? ?(section|sect|para(s|graphs?)?\b|outline|location|ref)|addressed in|where addressed"),
    ("volume", r"^vol"),
    ("source", r"\bsource|document|\bdoc\b|attachment|\bfile\b"),
    ("type", r"\btype|category|\bl/m|\bkind\b"),
    ("notes", r"comment|\bnotes?\b|remark"),
    ("ref", r"\bpara(s|graphs?)?\b|\bref\b|reference|clause|citation|(rfp|solicitation|l/m|sow) ?(section|sect|no|number)|section ?(no\b|number|#)"),
    ("requirement", r"requirement|\bshall\b|verbatim|\btext\b|wording|statement|description|instruction"),
    ("section?", r"^(section|sect)\b")))
_CUSTOMER = re.compile(r"^(section )?[LMC]\b[.\-]?\d*", re.I)      # L.5.1, M.3, C.4: a place in the customer's documents


def norm(t):
    return " ".join(str(t if t is not None else "").casefold().split())


def shown(cell):
    """A cell as it reads in Excel: 1.10 kept as 1.10, 2.0 as 2, a date as a date."""
    import compliance as C
    v = cell.value
    if v is None:
        return ""
    if isinstance(v, bool):
        return "Yes" if v else "No"
    if isinstance(v, (int, float)):
        m = re.match(r"^0\.(0+)$", str(cell.number_format or ""))
        if m:
            return f"{v:.{len(m.group(1))}f}"
        return str(int(v)) if float(v).is_integer() else repr(v)
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.strftime("%Y-%m-%d")
    return C.clean_chars(str(v)).strip()


def _guess_heads(heads, below):
    """{column: role} for a row of headings; below: the first rows under it, for a heading that is only Section."""
    out, taken = {}, set()
    maybe = []
    for c, h in heads.items():
        t = norm(re.sub(r"\(.*?\)", " ", str(h))) or norm(h)
        role = next((r for r, p in _GUESS if p.search(t)), None)
        if role == "section?":
            maybe.append(c)
            role = ""
        elif role is None or (role in taken and role not in MANY):
            role = ""
        out[c] = role
        taken.add(role)
    for c in maybe:                                   # L.5.1 under it: a place in the customer's documents, else in the proposal
        vals = [r[c] for r in below if r.get(c)]
        theirs = sum(1 for v in vals if _CUSTOMER.match(v)) > len(vals) / 2
        for role in (("ref", "section") if theirs else ("section", "ref")):
            if role not in taken:
                out[c] = role
                taken.add(role)
                break
    if "requirement" not in taken and len(taken - {""}) >= 3 and below:      # no heading says so: the column of sentences
        free = [c for c, r in out.items() if not r]
        mean = {c: sum(len(r.get(c, "")) for r in below) / len(below) for c in free}
        best = max(mean, key=mean.get, default=None)
        if best is not None and mean[best] >= 40:
            out[best] = "requirement"
    return out


def _sheet(ws):
    """The sheet's rows as text, a cell merged down its rows read on each of them, and its headings when it has them."""
    fill = {}
    for m in ws.merged_cells.ranges:
        if m.max_row > m.min_row:
            v = shown(ws.cell(row=m.min_row, column=m.min_col))
            for r in range(m.min_row + 1, min(m.max_row, m.min_row + 5000) + 1):
                fill.setdefault(r, {})[m.min_col - 1] = v
    rows, empty = [], 0
    for n, cells in enumerate(ws.iter_rows(), 1):
        r = {c: t for c, t in ((c, shown(x)) for c, x in enumerate(cells)) if t}
        empty = 0 if r else empty + 1
        if empty > GAP:
            break
        if r:
            r.update({c: v for c, v in fill.get(n, {}).items() if v and c not in r})
            rows.append((n, r))
    return shape(rows, ws.title)


def shape(rows, title):
    """Rows [(number, {column: text})] as a matrix, when one of the first reads like its headings (None when none does)."""
    best = None
    for k, (n, r) in enumerate(rows[:LOOK]):
        g = _guess_heads(r, [x for _n, x in rows[k + 1:k + 40]])
        roles = set(g.values()) - {""}
        score = len(roles) + (2 if "requirement" in roles else 0)
        if len(r) >= 1 and (best is None or score > best[0]):
            best = (score, k, g)
    if best is None or not (best[0] >= 3):
        return None
    score, k, g = best
    n, r = rows[k]
    width = max((max(x) for _n, x in rows[k:]), default=0) + 1
    heads, seen = {}, set()
    from openpyxl.utils import get_column_letter
    for c in range(width):
        h = " ".join(r.get(c, "").split())
        if not h:
            if not any(c in x for _n, x in rows[k + 1:]):
                continue                              # an empty column
            h = f"Column {get_column_letter(c + 1)}"
        name, again = h, 1
        while name.casefold() in seen:                # Extra, Extra (2): also when a heading is already called that
            again += 1
            name = f"{h} ({again})"
        seen.add(name.casefold())
        heads[c] = name
    return {"name": title, "heads": heads, "head_row": n, "rows": rows[k + 1:], "guess": {c: g.get(c, "") for c in heads}, "score": score}


def read(path):
    """{"path", "file", "sheets", "best"}: every sheet that reads like a matrix. ValueError, in plain words, when none does."""
    from openpyxl import load_workbook
    if path.lower().endswith(WORD):                   # 4.370.0 (item 302): kept in a Word table
        import outsideword
        return outsideword.read(path)
    name = os.path.basename(path)
    try:
        wb = load_workbook(path, data_only=True)
    except Exception as e:  # noqa: BLE001  not a workbook, protected with a password, or damaged
        import filecheck
        diag.swallowed()
        raise ValueError(f"{name} was not read: {filecheck.unread(path, e)}") from e
    try:
        shs = [ws for ws in wb.worksheets if ws.sheet_state == "visible"] or wb.worksheets
        got = [s for s in (_sheet(ws) for ws in shs) if s is not None]
    finally:
        wb.close()
    if not got:
        raise ValueError(f"{name} has no row of headings with a Requirement column. An outline goes to Setup, Bring In an Outline.")
    return {"path": path, "file": name, "sheets": got, "best": max(range(len(got)), key=lambda k: (got[k]["score"], len(got[k]["rows"])))}


def like_matrix(sheet):
    """A matrix, not an outline: beside the wording, what a requirement is, where it came from or how far it is."""
    roles = set(sheet["guess"].values())
    return "requirement" in roles and bool(roles & {"type", "source", "status"})


def exported_from(path):
    """The effort's name on a matrix exported from Stationkeeper ("" for any other workbook)."""
    from openpyxl import load_workbook
    if path.lower().endswith(WORD):
        return ""
    try:
        wb = load_workbook(path, read_only=True, data_only=True)
        try:
            top = [str(r[0] or "") for r in wb.worksheets[0].iter_rows(max_row=2, max_col=1, values_only=True)]
        finally:
            wb.close()
    except Exception:  # noqa: BLE001  read() says what is wrong with it
        return ""
    if len(top) < 2 or "from the decisions in Stationkeeper" not in top[1]:
        return ""
    return re.sub(r": Compliance Matrix$", "", top[0]).strip()


# ------------------------------------------------------------------ the columns, remembered
def _key(sheet):
    return hashlib.sha1("|".join(norm(h) for h in sheet["heads"].values()).encode("utf-8")).hexdigest()[:16]


def _load(config_dir):
    try:
        with open(os.path.join(config_dir, FILE), encoding="utf-8") as f:
            d = json.load(f)
        return d["columns"] if isinstance(d.get("columns"), dict) else {}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def roles_for(sheet, config_dir=None):
    """{column: role}: as the person set them for these headings before, else as the headings read."""
    kept = _load(config_dir).get(_key(sheet)) if config_dir else None
    if isinstance(kept, list) and len(kept) == len(sheet["heads"]) and all(r in dict(ROLES) for r in kept):
        return dict(zip(sheet["heads"], kept))
    return dict(sheet["guess"])


def remember(config_dir, sheet, roles):
    if not config_dir:
        return
    d = _load(config_dir)
    d.pop(_key(sheet), None)
    d[_key(sheet)] = [roles.get(c, "") for c in sheet["heads"]]
    p = os.path.join(config_dir, FILE)
    tmp = f"{p}.{os.getpid()}.tmp"                    # two copies of the app never write the same one
    try:
        os.makedirs(config_dir, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"format": FORMAT, "columns": dict(list(d.items())[-KEEP:])}, f, indent=1)
        os.replace(tmp, p)
    except OSError:                                   # remembered next time; the matrix still comes in
        diag.swallowed()


def set_role(roles, col, role):
    """The column is role now; another column that was it is not used (only notes and our own can be several)."""
    out = {c: ("" if r == role and role not in MANY else r) for c, r in roles.items()}
    out[col] = role
    return out


def rows(sheet, roles):
    """([{"n": its row in the file, "text", "ref", ... , "own": {heading: value}}], rows without wording)."""
    out, skipped = [], 0
    for n, r in sheet["rows"]:
        d = {"n": n, "text": "", "own": {}}
        d.update({k: "" for k, _w in ROLES if k and k not in ("requirement", "own")})
        for c, role in roles.items():
            v = r.get(c, "")
            if not v or not role:
                continue
            if role == "own":
                d["own"][sheet["heads"][c]] = v
            elif role == "requirement":
                d["text"] = v
            elif role == "notes":
                d["notes"] = f"{d['notes']}\n{v}" if d["notes"] else v
            elif role == "section":                    # one on each line of the cell: the row goes to each
                d[role] = "; ".join(" ".join(x.split()) for x in v.split("\n") if x.strip())
            else:
                d[role] = " ".join(v.split())
        if re.search(r"\w", d["text"]):
            out.append(d)
        else:
            skipped += 1
    return out, skipped
