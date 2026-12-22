"""Wrong forms of a term (4.248.0, WT2 of claude/stationkeeper-acronyms-direction.md, "Right forms on the Wall of Truth,
wrong forms flagged, and part of a word"; his words 2026-12-14 12:00 MT: "I need to be able to hit a button that sends it
to the acronym list and in another column says where it is and why it was flagged. Incorrect letter case use for
example"; his card W5: "One button, reason worked out").

The rules are the effort's Wall of Truth Term and Name truths (Write it as, Never write). The Global Wall of Truth's rows reach
the wall when found (teamsheet.onto_wall, at every scan). At each scan a find that is a Never write form (POP for PoP)
is tied to its right form like a form (never a row of its own, never in the exported list; its uses count for the right
one) and marked wrong_of. Its places in our drafts and graphics are flagged on the right term's row (Flagged); in the
customer's documents they are only noted ("The customer writes POP"). Worked out at each scan, nothing stored per place.

The automatic tie of other capitals (VT1) never ties a wrong form. Rules only (No AI); nothing leaves the PC; no Qt."""
import acrlook as LK
import teamsheet as TSH
import unitpower as UP

CASE, SPELL, POWER = "Incorrect letter case", "Misspelling", "Power written with ^"


def reason(wrong, right):
    """Incorrect letter case when only capitals differ, Power written with ^ for in^3 (UP-A), else Misspelling (design 2)."""
    if UP.right(wrong) == right:
        return POWER
    return CASE if TSH.case_only(wrong, right) else SPELL


def _rec(s):
    root = getattr(getattr(s, "ws", None), "root", None)
    if not root:
        return None
    import effortrec as R
    return R.Record(root)


def rules(rec):
    """[(right, [wrong forms])] from the wall's Term and Name truths that have wrong forms."""
    if rec is None:
        return []
    import walloftruth as WT
    return [(t["value"], list(t.get("wrong") or [])) for t in WT.items(rec)
            if t.get("kind") in ("Term", "Name") and t.get("wrong") and t.get("value")]


def wrong_of(term, rules_):
    """The right form this find is a wrong form of, or None. A unit power written with a caret is always a wrong form of
    the raised one (in^3 of in³; UP-A, his card 2026-12-21 16:44 MT "Yes, the unit with its power")."""
    for right, wrongs in rules_:
        if term == right:
            return None
    for right, wrongs in rules_:
        if any(TSH.is_wrong(term, w, right) for w in wrongs):
            return right
    return UP.right(term)


def session_rules(s):
    got = getattr(s, "_wrong_rules", None)
    if got is None:
        got = rules(_rec(s))
        s._wrong_rules = got
    return got


def is_wrong(s, term):
    return wrong_of(term, session_rules(s)) is not None


def from_sheet(s):
    """The Global Wall of Truth's rows found among this scan's finds go on the effort's wall (design 3). Returns the rights."""
    rec = _rec(s)
    if rec is None or not getattr(s, "results", None):
        return []
    try:
        TSH.off_wall(rec)                                 # 4.249.0: a row gone from the sheet ends its rule here too
        return TSH.onto_wall(rec, TSH.found_rows(s.results.keys()))
    except Exception:  # noqa: BLE001  the sheet unreadable: the wall keeps what it has
        __import__("diag").swallowed()
        return []


def apply(s):
    """Ties every find that is a wrong form to its right form; a tie made here whose rule left the wall goes. Returns the
    terms tied."""
    if not getattr(s, "results", None) or not hasattr(s, "forms"):
        return []
    s._wrong_rules = None
    rules_ = session_rules(s)
    auto = s.__dict__.setdefault("wrong_auto", {})
    fm = dict(getattr(s, "forms", {}) or {})
    changed = False
    for t, right in list(auto.items()):
        if wrong_of(t, rules_) != right:
            auto.pop(t, None)
            if fm.get(t) == right:
                fm.pop(t, None)
            d = s.results.get(t)
            if d is not None:
                for k in ("form_of", "alt_of", "wrong_of"):
                    d.pop(k, None)
                d["status"] = "Needs Review"
            if right not in fm.values():                 # 4.249.0: a right form made only from its wrong forms goes too
                bd = s.results.get(right)
                if bd is not None and bd.get("from_forms"):
                    s.results.pop(right, None)
                    (getattr(s, "manual_items", None) or {}).pop(right, None)
            changed = True
    new = []
    va = s.__dict__.setdefault("variants_auto", {})
    for t, d in s.results.items():
        right = wrong_of(t, rules_)
        if right is None or d.get("excluded"):
            continue
        if va.get(t):                                    # VT1 tied it as a variant: a wrong form is not one
            va.pop(t, None)
            for store in (getattr(s, "plurals", {}) or {},):
                store.pop(t, None)
        if fm.get(t) != right:
            fm[t] = right
            new.append(t)
        auto[t] = right
        d["wrong_of"] = right
    if new or changed:
        s.forms = fm
        s.apply_forms()
    for t, right in auto.items():
        d = s.results.get(t)
        if d is not None:
            d["wrong_of"] = right
            d["status"] = f"Wrong form of {right}"
    return new


def places(s, right=None):
    """[{"right", "found", "reason", "place", "ours"}] for the wrong forms found: in our documents (ours True, flagged)
    and in the customer's (noted). right: only that term's."""
    kinds = s.doc_kinds() if hasattr(s, "doc_kinds") else {}
    import acrrules
    out = []
    for t, d in (getattr(s, "results", None) or {}).items():
        r = d.get("wrong_of")
        if not r or (right is not None and r != right):
            continue
        for loc in d.get("locations", []) or []:
            kind = kinds.get(acrrules._file_of(loc).lower()) if kinds else None
            why = reason(t, r)
            if _from_picture(loc) and LK.lookalike(t, r):          # 4.249.0 (WT3, design 7): c, o, p, s, v, w, x, z
                why = LK.may_read(t, r)
            out.append({"right": r, "found": t, "reason": why, "place": loc, "ours": kind == "ours"})
    return out


def _from_picture(loc):
    import app_gui as A
    return bool(A._OCR_LOC.search(str(loc or "")))


def flagged(s):
    """{right: [places in our documents]} for the Flagged column and filter."""
    out = {}
    for p in places(s):
        if p["ours"]:
            out.setdefault(p["right"], []).append(p)
    return out


def cell(s, right):
    """The Flagged cell: 'POP: 2 places, incorrect letter case' (ours), '; the customer writes POP' (theirs)."""
    ps = places(s, right)
    if not ps:
        return "", ""
    ours = [p for p in ps if p["ours"]]
    theirs = sorted({p["found"] for p in ps if not p["ours"]})
    parts = []
    for f, why in sorted({(p["found"], p["reason"]) for p in ours}):
        n = sum(1 for p in ours if p["found"] == f and p["reason"] == why)
        parts.append(f"{f}: {n} place{'' if n == 1 else 's'}, {why[0].lower() + why[1:]}")
    parts += [f"The customer writes {f}" for f in theirs]
    import acrwhere as AW
    tip = "\n".join(f"{p['found']} ({p['reason'].lower()}): {AW.line(p['place'])}" for p in ps)
    return "; ".join(parts), tip


def mark(rec, right, wrong, team=False, kind="Term", added_from=""):
    """Wrong form of...: the rule on the effort's wall, and on the Global Wall of Truth when team. Returns a line to say, or
    raises PermissionError when the Global Wall of Truth is open in Excel (the wall is written first)."""
    TSH.add_to_wall(rec, right, [wrong], source="Wrong form of...")
    t = TSH.wall_truth(rec, right)
    if t is not None and not team and t.get("source") == TSH.FROM_SHEET:     # this effort's own now: kept if the row goes
        import walloftruth as WT
        WT.update(rec, t["id"], source="Wrong form of...")
    said = f"{wrong} is a wrong form of {right} ({reason(wrong, right).lower()}): on this effort's Wall of Truth"
    if team:
        TSH.add(right, [wrong], kind=kind, added_from=added_from)
        said += " and the Global Wall of Truth"
    return said


PLACES_COLS = ("Term as found", "Write it as", "Reason", "Volume", "Section", "Page", "The words around it", "Document")


def places_to_fix(s):
    """4.249.0 (TF-B, design 6; his card TF3 "Word clean, Excel adds a tab"): one row for each wrong form found in our
    drafts and graphics, for the Excel export's Places to fix tab, in PLACES_COLS order."""
    import os
    import acrwhere as AW
    paths = {os.path.basename(p).casefold(): p for p in (getattr(s, "last_scan", None) or {}).get("paths", []) or []}
    ws = getattr(s, "ws", None)
    out, seen = [], {}
    for p in places(s):
        if not p["ours"]:
            continue
        where = AW.parts(p["place"])
        file = where.get("file") or ""
        words = ""
        path = paths.get(os.path.basename(file).casefold(), "")
        if path.lower().endswith((".docx", ".docm")):
            nth = seen.get((path, p["found"]), 0)
            seen[(path, p["found"])] = nth + 1
            try:
                import wordplace as WP
                got = WP.place(path, p["place"], p["found"], 0)
                words = (got or {}).get("find", "")
            except Exception:  # noqa: BLE001  the row is kept without its words
                __import__("diag").swallowed()
        vol = ""
        try:
            import acrflags
            vol = acrflags.volume_of(ws, file)
        except Exception:  # noqa: BLE001
            __import__("diag").swallowed()
        out.append([p["found"], p["right"], p["reason"], vol, where.get("section", ""), where.get("page", ""), words,
                    os.path.basename(file)])
    return sorted(out, key=lambda r: (r[3].casefold(), r[7].casefold(), r[1].casefold()))
