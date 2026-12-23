"""Every earlier decision holds in the next draft (4.167.4, SF16).

His words, 2026-12-08 (sign-off of acronyms): "When putting another draft in after doing the acronym process, I don't want
to have to go through, obviously, each one and assign again ... If it comes across the same thing again, it identifies
that I made a change. I want to make sure that the draft review process is very reliable."

Check the drafts already left out what is in the effort's list, a find kept as its part (acrkeep.reads) and a term
Left out always. It still said as "not in the list" a term he had called Not a term, a plural, a form, part of a longer
term, a picture reading he fixed and a picture reading that is not text. Those no longer count as not in the list and
are not sent back to decide: each is named with the decision that held, so the check says what it applied.

how(s) -> a function: term -> the decision that holds for it ("" when none).
apply(s, report) -> {term: decision}: takes the decided terms out of a draft's report (its text and its figures).
said(applied) -> the line Check the drafts shows. Rules only (No AI); nothing leaves the PC."""
import diag
from counted import s as _pl


def how(s):
    """The decision that holds for a term in this effort and on this PC, in his words."""
    import app_gui as A
    import acrpages as AG
    res = dict(getattr(s, "results", None) or {}) if s is not None else {}
    forms = dict(getattr(s, "forms", None) or {}) if s is not None else {}
    try:
        fixes = A.load_ocr_fixes()
    except Exception:  # noqa: BLE001
        diag.swallowed(); fixes = {}
    try:
        notext = {A.fold(r[0]).strip() for r in A.read_ocr_ignore_rows() if r and r[0]}
    except Exception:  # noqa: BLE001
        diag.swallowed(); notext = set()
    try:
        import acrskip
        skipped = set(acrskip.terms())
    except Exception:  # noqa: BLE001
        diag.swallowed(); skipped = set()

    def of(term, picture=False):
        d = res.get(term) or {}
        if d.get("plural_of"):
            return f"Plural of {d['plural_of']}"
        if d.get("wrong_of"):                          # 4.248.0 (WT2)
            return f"Wrong form of {d['wrong_of']}"
        if term in forms or d.get("form_of"):
            return f"Kept as {forms.get(term) or d.get('form_of')}"
        if d.get("part_of"):
            return f"Part of {d['part_of']}"
        if AG.state_of(d) == "not":
            return "Not a term"
        if term in skipped:
            return "Excluded"                          # 4.192.0 (EL3): was Left out always
        key = A.fold(term).strip()
        if picture and key in fixes:
            return f"Read as {fixes[key]}"
        if picture and key in notext:
            return "Not text"
        return ""
    return of


def apply(s, report, of=None):
    """Takes every term with a decision out of the report's not-in-the-list finds (text and figures). Returns
    {term: decision}."""
    if not report or s is None:
        return {}
    of = of or how(s)
    applied = {}
    keep = []
    for f in report.get("findings") or []:
        h = of(" ".join(str(f.get("term", "")).split())) if f.get("kind") == "unlisted" else ""
        if h:
            applied[f["term"]] = h
        else:
            keep.append(f)
    report["findings"] = keep
    figs = report.get("figures") or {}
    if figs.get("unlisted"):
        still = []
        for u in figs["unlisted"]:
            h = of(" ".join(str(u.get("term", "")).split()), picture="read from the picture" in str(u.get("where", "")))
            if h:
                applied[u["term"]] = h
            else:
                still.append(u)
        figs["unlisted"] = still
    for t in applied:
        (report.get("unlisted_use") or {}).pop(t, None)
    report["applied"] = applied
    return applied


def said(applied, most=8):
    """ "Your earlier decisions held for N term(s): ZQX (Not a term), PSRs (Plural of PSR), ..." or ""."""
    if not applied:
        return ""
    items = sorted(applied.items(), key=lambda x: x[0].casefold())
    shown = ", ".join(f"{t} ({h})" for t, h in items[:most])
    more = f", and {len(items) - most} more" if len(items) > most else ""
    return f" Your earlier decisions held for {len(items)} term{_pl(len(items))}, nothing to decide again: {shown}{more}."
