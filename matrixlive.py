"""The matrix workbook read live (4.185.0, step ER5 of the effort workbook design, first release; Nicholas's card answers
of 2026-12-11 12:01 MT: "A second workbook: outline and matrix" and, for a row deleted in Excel, "Hold it and ask").

{Effort}_Compliance_Matrix.xlsx is the record of the shredded pieces, one row a piece on its Compliance Matrix tab. The
app reads it every few seconds while the effort is open, as it reads the effort's workbook:
- a cell changed in Excel comes in at once; a cell changed in both places keeps the workbook's, and that is said;
- a row typed under the last one comes in as a requirement typed by a person (Source file "Typed in Excel", no place in
  a customer document); it needs only its wording, the app fills the ID;
- a row with no wording is kept at the foot of the tab as typed and listed, never dropped;
- a column of the person's own (a heading the app does not know) is kept with each row and written back;
- a row deleted in Excel is held: it stays in the app, in the setup, the checks and the exports, and waits on the
  workbook's "Removed in Excel" tab until someone confirms the removal or puts it back. A row taken off that tab in
  Excel too is confirmed.
- a Decision the app does not know, or an Outline section that is not a heading of the outline, is not used and listed.
The copy the next reading compares with (matrix_base.json) is kept in the effort's app data folder: the workbook's
cells as last read or written. The macros do not read this workbook.

parse_row / cell_value / own_of / read_held / write_more: used by compliance.Matrix.load and save.
read(path) -> the workbook's rows; plan(M, theirs, base, who) -> what a reading changes; apply(M, plan);
keep_base(data_dir, M) after a write or a first load; base_of(theirs) after a reading.
Standard library, openpyxl and the app's own modules. Rules only (No AI); nothing leaves the PC."""
import datetime, json, os

SHEET = "Compliance Matrix"
HELD_SHEET = "Removed in Excel"
HELD_COLS = ["Removed on", "Removed by", "Was after"]
BASE = "matrix_base.json"
FORMAT = 1
TYPED = "Typed in Excel"
APP = "Stationkeeper"                # the workbook's last-saved-by when the app wrote it (Excel puts the person's name)
HOW = ("To add a requirement here, type its wording in the Requirement column of the first empty row; Stationkeeper fills "
       "in the rest within a few seconds of your save. A column you add yourself is kept. A row you delete waits on the "
       "Removed in Excel tab, and stays in the response, until someone confirms it in Stationkeeper. ")
_DECISION = {"k": "Keep", "keep": "Keep", "yes": "Keep", "d": "Drop", "drop": "Drop", "no": "Drop", "c": "Context",
             "context": "Context", "customer": "Customer", "customer's": "Customer"}


def _c():
    import compliance as C
    return C


def norm(v):
    """A cell as text, the way the matrix is read: nothing for an empty cell, no control characters, no outer spaces."""
    return "" if v is None else _c().clean_chars(str(v)).strip()


def own_of(head):
    """The headings of a person's own columns: every heading the app does not know."""
    C = _c()
    return [h for h in dict.fromkeys(head) if h and h not in C.FIELD and h not in HELD_COLS]


def own_columns(M):
    """The person's own columns to write: as read, then any a row carries."""
    out = list(getattr(M, "own", None) or [])
    for it in M.items:
        for h in it.get("own") or ():
            if h not in out:
                out.append(h)
    return out


def parse_row(vals, idx, own=(), loose=None):
    """One row of the tab as a piece (None for a row with no wording; such a row with anything typed in it is added to
    loose as {heading: text}). idx: {heading: column}."""
    C = _c()

    def cell(col):
        return vals[idx[col]] if col in idx and idx[col] < len(vals) else None

    if not any(v not in (None, "") for v in vals):
        return None
    row = {f: norm(cell(col)) for col, f in C.FIELD.items()}
    if not row["text"]:
        if loose is not None:
            kept = {h: norm(vals[i]) for h, i in idx.items() if h and i < len(vals) and norm(vals[i])}
            if kept:
                loose.append(kept)
        return None
    row["compound"] = row["compound"].lower() in ("yes", "true", "1")
    row["decision"] = _DECISION.get(row["decision"].lower(), "")
    row["draft"] = {"keep": "Keep", "context": "Context", "drop": "Drop", "undecided": C.UNDECIDED}.get(row["draft"].lower(), "")
    if not row["draft"]:
        row["draft_cf"] = ""
    row["page"] = C._page(row["loc"])
    row["key"] = row["key"] or C.text_key(row["text"])
    lvl = row.get("hlevel", "").upper().lstrip("H")     # 4.17.0: a heading marked at a level, H1 to H9
    if lvl.isdigit():
        row["hlevel"] = int(lvl)
    else:
        row.pop("hlevel", None)
    if row.get("base"):
        row["base"] = row["base"].split("|", 1) + ([""] if "|" not in row["base"] else [])
    else:
        row.pop("base", None)
    try:                                           # 4.18.0: compliance language marked on the piece
        row["cl"] = json.loads(row["cl"]) if row.get("cl", "").startswith("{") else None
    except ValueError:
        row["cl"] = None
    if not row.get("cl"):
        row.pop("cl", None)
    mine = {h: norm(cell(h)) for h in own}
    mine = {h: v for h, v in mine.items() if v}
    if mine:
        row["own"] = mine
    return row


def cell_value(it, c, owner=None):
    """What the app writes in a row's cell under a heading of its own."""
    C = _c()
    if c == "Compound":
        v = "Yes" if it.get("compound") else ""
    elif c == "Heading under":
        v = "|".join(it.get("base") or [])
    elif c == "Heading level":
        v = f"H{it['hlevel']}" if it.get("hlevel") else ""
    elif c == "Compliance language":
        v = json.dumps(it["cl"], ensure_ascii=False) if it.get("cl") else ""
    elif c == "Owner" and owner:
        v = owner(it)
    else:
        v = it.get(C.FIELD[c], "")
    return C.clean_chars(v)


def _owner(M):
    if not getattr(M, "setup", None):
        return None
    import setupdoc
    return lambda it: setupdoc.owner_of(M, it)


def cells(M, it, own=None, owner=False):
    """A row as the text of its cells: {heading: text}, empty cells left out."""
    C = _c()
    own = own_columns(M) if own is None else own
    ow = _owner(M) if owner is False else owner
    out = {c: norm(cell_value(it, c, ow)) for c in C.COLUMNS}
    out.update({h: norm((it.get("own") or {}).get(h, "")) for h in own})
    return {k: v for k, v in out.items() if v}


# ------------------------------------------------------------------ the Removed in Excel tab and the rows without wording
def read_held(M, wb):
    """The rows that wait on the Removed in Excel tab: back in the matrix, marked held, each after the row it was after."""
    if HELD_SHEET not in wb.sheetnames:
        return
    it = wb[HELD_SHEET].iter_rows(values_only=True)
    head = [str(h or "").strip() for h in next(it, [])]
    idx = {h: i for i, h in enumerate(head)}
    for vals in it:
        vals = list(vals or [])
        row = parse_row(vals, idx, getattr(M, "own", ()))
        if not row:
            continue
        g = lambda h: norm(vals[idx[h]]) if h in idx and idx[h] < len(vals) else ""
        row["held"] = {"when": g("Removed on"), "who": g("Removed by"), "after": g("Was after")}
        place(M.items, row)


def place(items, row):
    """Put a held row back in the list after the row it was after (at the end when that row is gone)."""
    after = (row.get("held") or {}).get("after") or ""
    k = next((n for n, x in enumerate(items) if after and x.get("id") == after), None)
    if after == "(first)":
        items.insert(0, row)
    elif k is None:
        items.append(row)
    else:
        items.insert(k + 1, row)


def write_more(M, ws, wb, own, owner=None):
    """After the pieces: the rows without wording at the foot of the tab, as typed, and the Removed in Excel tab."""
    C = _c()
    cols = C.COLUMNS + own
    for lr in getattr(M, "loose", None) or []:
        ws.append([C.clean_chars(lr.get(c, "")) for c in cols])
    held = [it for it in M.items if it.get("held")]
    if not held:
        return
    hs = wb.create_sheet(HELD_SHEET)
    hs.append(HELD_COLS + cols)
    for it in held:
        h = it["held"]
        hs.append([h.get("when", ""), h.get("who", ""), h.get("after", "")] + [cell_value(it, c, owner) for c in C.COLUMNS]
                  + [C.clean_chars((it.get("own") or {}).get(x, "")) for x in own])
    hs.freeze_panes = "D2"


# ------------------------------------------------------------------ a reading
def read(path):
    """The workbook as it is now: {"rows": [{"id", "cells", "item"}], "held": {id: {"cells", "item", "held"}},
    "own": [headings], "loose": [{heading: text}], "bad": [(id, heading, typed)]}."""
    from openpyxl import load_workbook
    C = _c()
    out = {"rows": [], "held": {}, "own": [], "loose": [], "bad": [], "by": "", "head": set(), "outline": None}
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        out["by"] = saved_by(wb)
        ws = wb[SHEET] if SHEET in wb.sheetnames else wb.worksheets[0]
        it = ws.iter_rows(values_only=True)
        head = [str(h or "").strip() for h in next(it, [])]
        idx = {h: i for i, h in enumerate(head)}
        out["own"], out["head"] = own_of(head), set(head)
        out["outline"] = __import__("outlinelive").read(wb)   # 4.186.0: the Outline tab, in the same reading
        cols = C.COLUMNS + out["own"]
        for vals in it:
            vals = list(vals or [])
            item = parse_row(vals, idx, out["own"], out["loose"])
            if not item:
                continue
            raw = {h: norm(vals[idx[h]]) for h in cols if h in idx and idx[h] < len(vals)}
            out["rows"].append({"id": item["id"], "cells": {k: v for k, v in raw.items() if v}, "item": item})
        if HELD_SHEET in wb.sheetnames:
            it = wb[HELD_SHEET].iter_rows(values_only=True)
            head = [str(h or "").strip() for h in next(it, [])]
            idx = {h: i for i, h in enumerate(head)}
            for vals in it:
                vals = list(vals or [])
                item = parse_row(vals, idx, out["own"])
                if item and item["id"]:
                    g = lambda h: norm(vals[idx[h]]) if h in idx and idx[h] < len(vals) else ""
                    out["held"][item["id"]] = {"item": item, "held": {"when": g("Removed on"), "who": g("Removed by"), "after": g("Was after")}}
    finally:
        wb.close()
    return out


def saved_by(wb):
    """Who saved the workbook last: APP when the app wrote it, the person's name when Excel did."""
    try:
        return " ".join(str(wb.properties.lastModifiedBy or "").split())
    except Exception:  # noqa: BLE001
        return ""


def opened(M, base, when=None):
    """The matrix was just opened from its workbook. A row of the last reading that is gone now, when a person saved the
    workbook last, was deleted in Excel while the app was closed: it is held like any other. Returns how many."""
    by = getattr(M, "saved_by", APP)
    if not base or by == APP:
        return 0
    C = _c()
    when = when or datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    have = {it.get("id") for it in M.items}
    was_held = set(base.get("held") or ())
    prev, n = "", 0
    for i, bc in base["rows"].items():
        if i in have:
            prev = i
            continue
        if i in was_held or not isinstance(bc, dict):
            continue
        heads = list(bc)
        row = parse_row([bc[h] for h in heads], {h: k for k, h in enumerate(heads)}, [h for h in heads if h not in C.FIELD])
        if not row:
            continue
        row["held"] = {"when": when, "who": by, "after": prev or "(first)"}
        place(M.items, row)
        prev = i
        n += 1
    return n


def base_path(data_dir):
    return os.path.join(data_dir, BASE)


def load_base(data_dir):
    """{"rows": {id: {heading: text}}, "held": [ids]} or None when there is no agreed reading yet."""
    try:
        with open(base_path(data_dir), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("rows"), dict):
        return None
    return {"rows": d["rows"], "held": list(d.get("held") or []), "outline": d["outline"] if isinstance(d.get("outline"), dict) else None}


def _save_base(data_dir, rows, held, outline=None):
    p = base_path(data_dir)
    os.makedirs(data_dir, exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(dict({"format": FORMAT, "rows": rows, "held": sorted(held)}, **({"outline": outline} if outline is not None else {})),
                  f, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def keep_base(data_dir, M):
    """After the app wrote the workbook, or first loaded it: what it holds now is what the next reading compares with."""
    own, ow = own_columns(M), _owner(M)
    _save_base(data_dir, {it["id"]: cells(M, it, own, ow) for it in M.items if it.get("id") and not it.get("held")},
               [it["id"] for it in M.items if it.get("held") and it.get("id")], __import__("outlinelive").base_of(M))


def keep_read(data_dir, theirs, ids, oids=None):
    """After a reading: the workbook's cells as read (ids: each read row's id as the app now knows it; oids: the same
    for the Outline tab's headings)."""
    rows = {}
    for e, i in zip(theirs["rows"], ids):
        if i:
            rows[i] = dict(e["cells"], ID=i)
    OL = __import__("outlinelive")
    _save_base(data_dir, rows, list(theirs["held"]), OL.base_read(theirs.get("outline"), oids) if oids is not None and theirs.get("outline") else None)


def _label(it):
    t = " ".join((it.get("text") or "").split())
    return f"{it.get('id') or 'a new row'}: {t[:60]}{'...' if len(t) > 60 else ''}"


def plan(M, theirs, base, who="", when=None):
    """What a reading changes, without changing anything: {"set": [(id, heading, parsed item)], "both": [(id, heading)],
    "add": [items], "keep": [items the app took out and the workbook changed], "hold": [ids], "back": [ids],
    "gone": [ids], "held": {id: mark}, "bad": [(label, heading, typed)], "loose": [...], "own": [...], "ids": [...]}."""
    C = _c()
    when = when or datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    own = list(dict.fromkeys(list(theirs["own"]) + own_columns(M)))
    ow = _owner(M)
    mine = {}
    for it in M.items:
        mine.setdefault(it.get("id"), it)
    B = (base or {}).get("rows") or {}
    bheld = set((base or {}).get("held") or ())
    labels = {C.outline_label(o) for o in M.outline}
    by_app = theirs.get("by") == APP                         # written by the app on another PC: what it removed is removed
    P = {"set": [], "both": [], "add": [], "keep": [], "hold": [], "back": [], "gone": [], "drop": [], "held": {}, "bad": [],
         "loose": theirs["loose"], "own": own, "ids": [], "who": who, "when": when}
    seen = set()
    tids = {e["id"] for e in theirs["rows"] if e["id"]}
    typed = {it.get("key"): it["id"] for it in M.items if str(it.get("id") or "").startswith("TYPED-") and it["id"] not in tids}
    for e in theirs["rows"]:
        i, item, tc = e["id"], e["item"], e["cells"]
        if i and i in seen:
            i = ""                                           # a row pasted with another row's ID is a new row
        if not i and typed.get(item["key"]) and typed[item["key"]] not in seen:
            i = typed[item["key"]]                           # typed in Excel and read before; the workbook has no ID for it yet
        raw_dec = tc.get("Decision", "")
        if raw_dec and not item["decision"]:                 # a Decision the app does not know: not used
            P["bad"].append((_label(item), "Decision", raw_dec))
        if i and i in mine:
            seen.add(i)
            it = mine[i]
            if it.get("held"):
                P["back"].append(i)
            b = B.get(i)
            mc = cells(M, it, own, ow)
            for c in C.COLUMNS + own:
                t, m = tc.get(c, ""), mc.get(c, "")
                if t == m or c == "ID" or (theirs.get("head") and c not in theirs["head"]):
                    continue                                 # a column taken out of the tab clears nothing
                bb = b.get(c, "") if b is not None else m
                if t == bb:
                    continue                                 # changed in the app only: the app's stands
                if c == "Decision" and raw_dec and not item["decision"]:
                    continue
                if c == "Outline section" and t and t not in labels:
                    P["bad"].append((_label(it), c, t))
                    continue
                if m != bb:
                    P["both"].append((i, c))
                P["set"].append((i, c, item))
            P["ids"].append(i)
        elif i and i in B:                                   # the app took it out since the last reading
            if {k: v for k, v in tc.items() if k != "ID"} != {k: v for k, v in B[i].items() if k != "ID"}:
                P["keep"].append(item)
                P["ids"].append(i)
            else:
                P["ids"].append("")
        else:                                                # typed in Excel: a requirement typed by a person
            new = dict(item)
            new["id"] = i if i and i not in mine and not i.upper().startswith("TYPED-") else ""
            if not new["file"]:
                new["file"] = TYPED
            if not new["loc"]:
                new["loc"] = f"typed in Excel{' by ' + who if who else ''}, {when[:10]}"
                new["page"] = C._page(new["loc"])
            if not new["decision"]:
                new["decision"] = "Keep"
            if new["map"] and new["map"] not in labels:
                P["bad"].append((_label(new), "Outline section", new["map"]))
                new["map"] = ""
            new["typed"] = True
            P["add"].append(new)
            P["ids"].append(new)                             # its id is known once it is added
    order = [it.get("id") for it in M.items]
    for n, it in enumerate(M.items):
        i = it.get("id")
        if i in seen or mine.get(i) is not it:
            continue
        if i in theirs["held"]:
            if not it.get("held"):
                P["held"][i] = theirs["held"][i]["held"]     # held on another PC: held here too
        elif it.get("held"):
            if i in bheld:
                P["gone"].append(i)                          # taken off the Removed in Excel tab: the removal is confirmed
        elif i in B and by_app:
            P["drop"].append(i)
        elif i in B:
            prev = next((order[k] for k in range(n - 1, -1, -1) if order[k] in seen or order[k] in B), "")
            P["held"][i] = {"when": when, "who": who, "after": prev or "(first)"}
            P["hold"].append(i)
    for i, h in theirs["held"].items():                      # waiting in the workbook, unknown here: it waits here too
        if i not in mine and i not in B:
            new = dict(h["item"], held=dict(h["held"]))
            P["add"].append(new)
    return P


def to_write(P):
    """True when the workbook should be written after the reading: IDs to fill in, rows to move to or from the Removed
    in Excel tab. Cells that only came in need no write."""
    return bool(P["add"] or P["keep"] or P["hold"] or P["back"] or P["both"])


def changes(P, M=None):
    """True when applying the plan changes the matrix."""
    return bool(P["set"] or P["add"] or P["keep"] or P["held"] or P["back"] or P["gone"] or P["drop"]
                or (M is not None and (P["loose"] != (getattr(M, "loose", None) or []) or P["own"] != own_columns(M))))


def _set(M, it, c, parsed):
    C = _c()
    if c not in C.FIELD:
        o = dict(it.get("own") or {})
        v = (parsed.get("own") or {}).get(c, "")
        if v:
            o[c] = v
        else:
            o.pop(c, None)
        if o:
            it["own"] = o
        else:
            it.pop("own", None)
        return
    f = C.FIELD[c]
    if f in parsed:
        it[f] = parsed[f]
    else:
        it.pop(f, None)
    if c == "Location":
        it["page"] = parsed.get("page")
    elif c == "Draft" and not parsed.get("draft"):
        it["draft_cf"] = ""
    elif c == "Owner" and getattr(M, "setup", None):         # an owner equal to the section's lead was inherited, not set
        import setupdoc
        if it.get("owner") and it["owner"] == setupdoc.section_people(M, it.get("map", "")).get("lead"):
            it["owner"] = ""


def apply(M, P):
    """Make the plan's changes. Returns the said lines for the person."""
    C = _c()
    by = {}
    for it in M.items:
        by.setdefault(it.get("id"), it)
    for i, c, parsed in P["set"]:
        _set(M, by[i], c, parsed)
    for i in P["back"]:
        by[i].pop("held", None)
    for i, mark in P["held"].items():
        by[i]["held"] = dict(mark)
    gone, drop = set(P["gone"]), set(P["drop"])
    if gone or drop:
        M.items[:] = [it for it in M.items if not ((it.get("id") in gone and it.get("held")) or it.get("id") in drop)]
    used = {it.get("id") for it in M.items}
    n = 0
    for new in P["add"] + P["keep"]:
        if not new.get("id"):
            if new.get("typed"):
                while True:
                    n += 1
                    if f"TYPED-{n:02d}" not in used:
                        break
                new["id"] = f"TYPED-{n:02d}"
        used.add(new.get("id"))
        new.pop("typed", None)
        if new.get("held"):
            place(M.items, new)
        else:
            M.items.append(new)
    C.assign_ids(M.items)
    C.link_contexts(M.items)
    M.loose = list(P["loose"])
    M.own = list(P["own"])
    P["ids"] = [(x.get("id") if isinstance(x, dict) else x) for x in P["ids"]]
    return said(P)


def said(P):
    out = []
    n = len({(i, c) for i, c, _p in P["set"]})
    if n:
        out.append(f"Read from the matrix workbook: {n} cell{'s' if n != 1 else ''} changed in Excel.")
    k = len([x for x in P["add"] if not x.get("held")])
    if k:
        out.append(f"{k} row{'s' if k != 1 else ''} typed in Excel {'are' if k != 1 else 'is'} in the matrix as "
                   f"requirement{'s' if k != 1 else ''} typed by a person.")
    if P["both"]:
        ids = sorted({i for i, _c2 in P["both"]})
        out.append(f"Changed here and in Excel, the workbook's kept: {', '.join(ids[:5])}{' and more' if len(ids) > 5 else ''}.")
    if P["keep"]:
        out.append(f"{len(P['keep'])} row{'s' if len(P['keep']) != 1 else ''} taken out here and changed in Excel "
                   f"{'were' if len(P['keep']) != 1 else 'was'} kept.")
    h = len(P["hold"])
    if h:
        out.append(f"{h} row{'s' if h != 1 else ''} {'were' if h != 1 else 'was'} removed in Excel and "
                   f"wait{'s' if h == 1 else ''} for you: nothing is left out until you confirm.")
    if P["back"]:
        out.append(f"{len(P['back'])} row{'s' if len(P['back']) != 1 else ''} removed in Excel "
                   f"{'are' if len(P['back']) != 1 else 'is'} back in the matrix.")
    g = len(P["gone"]) + len(P["drop"])
    if g:
        out.append(f"{g} row{'s' if g != 1 else ''} removed on another PC or confirmed in the workbook "
                   f"{'are' if g != 1 else 'is'} out of the matrix.")
    return out


# ------------------------------------------------------------------ what waits
def held(M):
    """The rows removed in Excel that wait: [(id, reference, wording, when, who)]."""
    return [(it.get("id", ""), it.get("section") or it.get("file", ""), it.get("text", ""), it["held"].get("when", ""),
             it["held"].get("who", "")) for it in M.items if it.get("held")]


def confirm(M, ids):
    """Confirm the removal of held rows: they leave the matrix. Returns how many."""
    ids = set(ids)
    n = len(M.items)
    M.items[:] = [it for it in M.items if not (it.get("held") and it.get("id") in ids)]
    _c().link_contexts(M.items)
    return n - len(M.items)


def put_back(M, ids):
    """Put held rows back: they are written on the Compliance Matrix tab again. Returns how many."""
    ids, n = set(ids), 0
    for it in M.items:
        if it.get("held") and it.get("id") in ids:
            it.pop("held")
            n += 1
    return n
