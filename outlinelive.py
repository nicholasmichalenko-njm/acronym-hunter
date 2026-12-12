"""The Outline tab of the matrix workbook, read live (4.186.0, step ER5 of the effort workbook design, second release;
Nicholas's card answers of 2026-12-11 12:01 MT: "A second workbook: outline and matrix" and "Hold it and ask").

The tab has a row a heading. In plain columns a person reads and types: Number, Title, Level, Part, Required by,
Author, Due, Pages, Direction. Setup already reads these from the matrix (the section's lead, its due date, its page
limit, its direction), so what is typed here is what Setup uses. The app's own columns (how many rows are placed,
the numbering, where the heading came from, the builder's data with the heading's ID) are hidden.
- a cell changed in Excel comes in at the next reading; changed in both places, the workbook's is kept and that is said;
- a title typed in the first empty row is a new heading, after the heading above it (one level deeper when its Level
  says so); it needs only its title;
- a retitled heading keeps everything placed in it;
- a heading deleted in Excel is held: it stays in the outline, the setup, the checks and the exports, and is written
  back with a note in the Removed in Excel column until someone confirms it in Stationkeeper or puts it back (clearing
  that cell in Excel puts it back too);
- Number and Level of a heading that exists are set in Stationkeeper (a heading is numbered by its place): a change to
  them in Excel is not used and is listed, as is a Pages cell that is not a whole number; a row with cells and no
  title is kept at the foot and listed.
The first eight columns are where every earlier version reads them. Rules only (No AI); nothing leaves the PC."""
import datetime, json, uuid

SHEET = "Outline"
OLD = ["Number", "Title", "Level", "Keep and Context rows placed", "Numbering", "From RFP section", "Part", "Builder"]
PLAIN = ["Required by", "Author", "Due", "Pages", "Direction"]
HELD = "Removed in Excel"
COLUMNS = OLD + PLAIN + [HELD]
HIDDEN = ("Keep and Context rows placed", "Numbering", "From RFP section", "Builder")
EDIT = ["Title"] + PLAIN + [HELD]
WIDTHS = (12, 60, 8, 18, 12, 16, 14, 30, 24, 20, 14, 8, 60, 44)
WAIT = "Still in the response. Confirm or put back in Stationkeeper (Matrix page), or clear this cell to put it back."


def _c():
    import compliance as C
    return C


def _s(v):
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float) and v == int(v):
        v = int(v)
    return "" if v is None else " ".join(_c().clean_chars(str(v)).split())


def ensure_ids(M):
    """Every heading has an ID of its own (kept in the builder's data, so every version carries it)."""
    seen = set()
    for o in M.outline:
        if not o.get("oid") or o["oid"] in seen:
            o["oid"] = "H" + uuid.uuid4().hex[:8]
        seen.add(o["oid"])


def cells(M, o):
    """A heading's cells as text: what a person reads and types."""
    C = _c()
    S = getattr(M, "setup", None) or {}              # read only: a matrix with no setup yet gets none from being written
    lab = C.outline_label(o)
    return {"Number": o.get("num", ""), "Title": o.get("title", ""), "Level": str(o.get("level", 1)), "Required by": _s(o.get("ref", "")),
            "Author": _s(((S.get("owners") or {}).get(lab) or {}).get("lead", "")), "Due": _s((S.get("due") or {}).get(lab, "")),
            "Pages": _s(o.get("limit") or ""), "Direction": _s((S.get("mgmt") or {}).get(lab, "")), HELD: _s(o.get("held", ""))}


# ------------------------------------------------------------------ the tab, written and loaded
def write(M, wb, Font):
    C = _c()
    import structparts as SP
    ensure_ids(M)
    ol = wb.create_sheet(SHEET)
    ol.append(COLUMNS)
    for c in ol[1]:
        c.font = Font(bold=True)
    placed = {}
    for it in M.items:
        if it["decision"] in ("Keep", "Context") and it.get("map"):
            placed[it["map"]] = placed.get(it["map"], 0) + 1
    for o in M.outline:
        x = cells(M, o)
        ex = {k: o[k] for k in C.OUTLINE_EXTRA if o.get(k)}
        ol.append([o["num"], o["title"], o["level"], placed.get(C.outline_label(o), 0), "auto" if o.get("auto") else "", o.get("from", ""),
                   SP.PART_NAME[SP.part_of(o)], json.dumps(ex) if ex else ""] + [x[c] for c in PLAIN] + [x[HELD]])
    for lr in getattr(M, "outline_loose", None) or []:
        ol.append([C.clean_chars(lr.get(c, "")) for c in COLUMNS])
    for n, (name, w) in enumerate(zip(COLUMNS, WIDTHS), 1):
        d = ol.column_dimensions[ol.cell(row=1, column=n).column_letter]
        d.width = w
        d.hidden = name in HIDDEN
    ol.freeze_panes = "C2"
    return ol


def _rows(ws):
    """[(values, {heading: column})] of the tab's rows with anything in them."""
    it = ws.iter_rows(values_only=True)
    head = [str(h or "").strip() for h in next(it, [])]
    idx = {h: i for i, h in enumerate(head) if h}
    for n, h in enumerate(OLD):                      # a tab with no headings is read by place, as every version did
        idx.setdefault(h, n)
    return [(list(r), idx) for r in it if r and any(v not in (None, "") for v in r)], set(h for h in head if h)


def _entry(r, idx):
    """A row as a heading of the outline (None when it has no title and no number)."""
    C = _c()
    g = lambda h: r[idx[h]] if h in idx and idx[h] < len(r) else None
    if not (g("Title") or g("Number")):
        return None
    try:
        lvl = max(1, min(9, int(g("Level") or 1)))
    except (TypeError, ValueError):
        lvl = 1
    o = {"num": str(g("Number") or "").strip(), "title": str(g("Title") or g("Number")).strip(), "level": lvl}
    if str(g("Numbering") or "").strip().lower() == "auto":
        o["auto"] = True                             # 2.69.0: numbered by its place (made in Assign)
    if g("From RFP section"):
        o["from"] = str(g("From RFP section")).strip()   # 2.69.0: the RFP section it was copied from
    if g("Part"):                                    # 3.19.0: its part (cover, title, front, appendix, back)
        import structparts as SP
        raw = str(g("Part")).strip().lower()
        pk = {v.lower(): k for k, v in SP.PARTS}.get(raw, raw)
        if pk in SP.PART_NAME and pk != "body":
            o["part"] = pk
    if g("Builder"):                                 # 3.30.0: the Structure Builder's kind, element, Word section, library items
        try:
            ex = json.loads(str(g("Builder")))
            o.update({k: ex[k] for k in C.OUTLINE_EXTRA if isinstance(ex, dict) and ex.get(k)})
        except ValueError:
            pass
    if _s(g(HELD)):
        o["held"] = _s(g(HELD))
    return o


def load(M, wb):
    """The outline from the workbook's Outline tab (compliance.Matrix.load)."""
    M.outline_loose, M.outline_ids_new = [], False
    if SHEET not in wb.sheetnames:
        return
    rows, _head = _rows(wb[SHEET])
    for r, idx in rows:
        o = _entry(r, idx)
        if o is None:
            M.outline_loose.append({h: _s(r[i]) for h, i in idx.items() if i < len(r) and _s(r[i])})
        else:
            M.outline.append(o)
    M.outline_ids_new = any(not o.get("oid") for o in M.outline)   # a workbook from before 4.186.0: the IDs are written soon
    ensure_ids(M)


def read(wb):
    """The tab as it is now, for a reading: {"rows": [{"oid", "cells", "entry"}], "head": {headings}, "loose": [...]}
    or None when the workbook has no Outline tab."""
    if SHEET not in wb.sheetnames:
        return None
    rows, head = _rows(wb[SHEET])
    out = {"rows": [], "head": head, "loose": []}
    for r, idx in rows:
        o = _entry(r, idx)
        raw = {h: _s(r[i]) for h, i in idx.items() if i < len(r) and _s(r[i])}
        if o is None:
            out["loose"].append(raw)
        else:
            out["rows"].append({"oid": o.get("oid", ""), "cells": raw, "entry": o})
    return out


def base_of(M):
    """What the app just wrote or loaded: {oid: cells}."""
    ensure_ids(M)
    return {o["oid"]: {k: v for k, v in cells(M, o).items() if v} for o in M.outline}


def base_read(T, oids):
    """What was just read: {oid: cells as read} (oids: each read row's ID as the app now knows it)."""
    return {i: dict(e["cells"]) for e, i in zip(T["rows"], oids) if i} if T else {}


# ------------------------------------------------------------------ a reading
def _name(o):
    return _c().outline_label(o) or "a heading"


def plan(M, T, base, by="", by_app=False, when=None):
    """What a reading of the tab changes, without changing anything. base: {oid: cells} or None."""
    when = when or datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    P = {"set": [], "both": [], "add": [], "hold": {}, "drop": [], "bad": [], "loose": [], "oids": []}
    if T is None:
        return P
    ensure_ids(M)
    mine = {o["oid"]: o for o in M.outline}
    seen, prev = set(), ""
    P["loose"] = T["loose"]
    C = _c()
    tids = {e["oid"] for e in T["rows"]}
    left = [o for o in M.outline if o["oid"] not in tids]   # their IDs are not in the workbook yet: known by number and title,
    unwritten = [{C.outline_label(o): o["oid"] for o in left}, {o["title"]: o["oid"] for o in left},   # by title, by number
                 {o["num"]: o["oid"] for o in left if o.get("num")}]
    for e in T["rows"]:
        i, tc = e["oid"], e["cells"]
        if i not in mine or i in seen:
            en = e["entry"]
            for k, d in ((C.outline_label(en), unwritten[0]), ("" if en["num"] else en["title"], unwritten[1]), (en["num"], unwritten[2])):
                if k and d.get(k) and d[k] not in seen:
                    i = d[k]
                    break
        if i in mine and i not in seen:
            seen.add(i)
            o = mine[i]
            mc = cells(M, o)
            b = base.get(i) if base is not None else None
            for c in EDIT:
                if c not in T["head"]:
                    continue                             # a tab written before this column: nothing is read from it
                t, m = tc.get(c, ""), mc.get(c, "")
                bb = b.get(c, "") if b is not None else m
                if t == m or t == bb:
                    continue
                if c == "Title" and not t:
                    P["bad"].append((_name(o), c, "(blank)", "A heading needs a title"))
                elif c == "Pages" and not t.isdigit():
                    P["bad"].append((_name(o), c, t, "A whole number of pages, or blank"))
                elif c == HELD and t and not by_app:
                    continue                             # the note is the app's; typed words there are not used
                else:
                    if m != bb and c != HELD:
                        P["both"].append((_name(o), c))
                    P["set"].append((i, c, t))
            for c in ("Number", "Level"):
                t = tc.get(c, "")
                if b is not None and c in T["head"] and t != mc[c] and t != b.get(c, ""):
                    P["bad"].append((_name(o), c, t or "(blank)", "Set in Stationkeeper: a heading is numbered by its place"))
            prev = i
            P["oids"].append(i)
        else:                                            # typed in Excel: a new heading after the one above it
            new = {"title": e["entry"]["title"] if tc.get("Title") else e["entry"]["num"], "after": prev, "level": e["entry"]["level"],
                   "cells": {c: tc.get(c, "") for c in PLAIN if tc.get(c)}, "oid": "H" + uuid.uuid4().hex[:8]}
            if new["cells"].get("Pages") and not new["cells"]["Pages"].isdigit():
                P["bad"].append((new["title"], "Pages", new["cells"].pop("Pages"), "A whole number of pages, or blank"))
            P["add"].append(new)
            prev = new["oid"]
            P["oids"].append(new["oid"])
    for o in M.outline:
        i = o["oid"]
        if i in seen:
            continue
        known = base is not None and i in base
        if by_app and (known or o.get("held")):
            P["drop"].append(i)                          # removed, or its removal confirmed, on another PC
        elif known and not o.get("held"):
            P["hold"][i] = f"Removed {when}{' by ' + by if by else ''}. {WAIT}"
    return P


def changes(P, M=None):
    return bool(P["set"] or P["add"] or P["hold"] or P["drop"]
                or (M is not None and P["loose"] != (getattr(M, "outline_loose", None) or [])))


def to_write(P):
    return bool(P["add"] or P["hold"] or P["both"] or P["bad"])


def _put(M, o, c, t):
    import outline_ops as O
    import setupdoc as SD
    C = _c()
    S = SD.setup_of(M)
    lab = C.outline_label(o)
    if c == "Title":
        O.rename(M, lab, t)
    elif c == "Required by":
        o["ref"] = t
        if not t:
            o.pop("ref")
    elif c == "Author":
        SD.set_people(M, lab, t, (S["owners"].get(lab) or {}).get("with", ""))
    elif c == "Due":
        d = S.setdefault("due", {})
        d[lab] = t
        if not t:
            d.pop(lab)
    elif c == "Pages":
        o["limit"] = int(t) if t else 0
        if not t:
            o.pop("limit")
    elif c == "Direction":
        S["mgmt"][lab] = t
        if not t:
            S["mgmt"].pop(lab)
    elif c == HELD:
        o["held"] = t
        if not t:
            o.pop("held")


def apply(M, P):
    """Make the plan's changes. Returns the said lines."""
    import outline_ops as O
    C = _c()
    by = lambda i: next((o for o in M.outline if o.get("oid") == i), None)
    back = 0
    for i, c, t in P["set"]:
        o = by(i)
        if o is not None:
            back += 1 if (c == HELD and not t and o.get("held")) else 0
            _put(M, o, c, t)
    for new in P["add"]:
        prev = by(new["after"])
        plab = C.outline_label(prev) if prev is not None else None
        deeper = prev is not None and new["level"] == prev["level"] + 1
        lab = O.add(M, new["title"], parent=plab if deeper else None, after=None if deeper else plab)
        o = M.outline[O.index_of(M, lab)] if lab else None
        if o is None:
            continue
        o["oid"] = new["oid"]
        for c, t in new["cells"].items():
            _put(M, o, c, t)
    for i, note in P["hold"].items():
        o = by(i)
        if o is not None:
            o["held"] = note
    for i in P["drop"]:
        o = by(i)
        if o is not None:
            O.delete(M, C.outline_label(o))
    M.outline_loose = list(P["loose"])
    out = []
    n = len(P["set"]) - back
    if n > 0:
        out.append(f"Read from the Outline tab: {n} cell{'s' if n != 1 else ''} changed in Excel.")
    if P["add"]:
        k = len(P["add"])
        out.append(f"{k} heading{'s' if k != 1 else ''} typed in Excel {'are' if k != 1 else 'is'} in the outline.")
    if P["both"]:
        out.append("Changed here and in Excel, the workbook's kept: " + ", ".join(sorted({a for a, _b in P["both"]})[:4]) + ".")
    if P["hold"]:
        k = len(P["hold"])
        out.append(f"{k} heading{'s' if k != 1 else ''} {'were' if k != 1 else 'was'} removed in Excel and wait{'s' if k == 1 else ''} "
                   "for you: nothing is left out until you confirm.")
    if back:
        out.append(f"{back} heading{'s' if back != 1 else ''} removed in Excel {'are' if back != 1 else 'is'} back in the outline.")
    if P["drop"]:
        k = len(P["drop"])
        out.append(f"{k} heading{'s' if k != 1 else ''} removed on another PC {'are' if k != 1 else 'is'} out of the outline.")
    return out


# ------------------------------------------------------------------ what waits
def held(M):
    """The headings removed in Excel that wait: [(oid, label, the note)]."""
    ensure_ids(M)
    return [(o["oid"], _c().outline_label(o), o["held"]) for o in M.outline if o.get("held")]


def confirm(M, oids):
    """Confirm the removal: the heading leaves the outline as Delete does (what is under it moves up a level, its rows
    go to the heading above it). Returns how many."""
    import outline_ops as O
    n = 0
    for i in oids:
        o = next((x for x in M.outline if x.get("oid") == i and x.get("held")), None)
        if o is not None and O.delete(M, _c().outline_label(o)) is not None:
            n += 1
    return n


def put_back(M, oids):
    n = 0
    for o in M.outline:
        if o.get("held") and o.get("oid") in oids:
            o.pop("held")
            n += 1
    return n
