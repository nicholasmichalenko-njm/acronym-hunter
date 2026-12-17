"""Acronyms > List: what the drafts say about each term (4.169.0, NT5 of claude/stationkeeper-acronyms-direction.md).

His picks on the cards, 2026-12-09: T4 "Both" (the Changes tab stays, and the list also marks each term New or Removed
since the last draft) and T9 "On The list, as a Show choice" (Show: Differs from the volume's Acronyms table).

since(ws) -> {term: NEW | REMOVED}       from each volume's two newest kept readings (acrchecks); a term new in one
                                          volume is New; Removed only when every volume that had it lost it
table_diffs(page) -> {term: words}        each volume's own Acronyms table against what the volume uses: in the table
                                          and not used, or used and not in the table. A draft not read yet in this
                                          sitting is read for its text alone.
Rules only (No AI); nothing leaves the PC."""
import diag

NEW, REMOVED = "New since the last draft", "Removed since the last draft"
TABLEDIFF = "Differs from the volume's Acronyms table"


def since(ws):
    import acrchecks as AK
    if ws is None:
        return {}
    new, gone, still = set(), set(), set()
    try:
        vols = AK.volumes(ws)
    except Exception:  # noqa: BLE001  no reading kept yet
        diag.swallowed()
        return {}
    for v in vols:
        h = AK.history(ws, v)
        if not h:
            continue
        cur = set(h[-1].get("terms") or {})
        still |= cur
        if len(h) < 2:
            continue
        prev = set(h[-2].get("terms") or {})
        new |= cur - prev
        gone |= prev - cur
    out = {t: NEW for t in new}
    out.update({t: REMOVED for t in gone - still})
    return out


def _reports(page):
    """[(volume, report)] of each volume's newest draft: this sitting's reading, or its text read now."""
    host = page.host
    fp = getattr(host, "draftacr_page", None)
    if fp is None or host.ws is None:
        return []
    if not fp.rows:
        import draftvols as DV
        fp.rows = [dict(d, report=None, said="") for d in DV.drafts(host.ws, fp.M())]
    s = page.session
    out = []
    for r in fp.rows:
        if r.get("report") is None and r.get("file"):
            try:
                import acrfix as F
                from .acrlayout import list_entries, first_use_terms
                r["report"] = F.check(r["file"], list_entries(s) if s else [], __import__("acrkeep").reads(s) if s else None,
                                      first_use_terms(s) if s else None)
            except Exception:  # noqa: BLE001  not a Word file it can read
                diag.swallowed()
        if r.get("report") is not None:
            out.append((r["volume"], r["report"]))
    return out


def table_diffs(page):
    out = {}
    for vol, rep in _reports(page):
        tab = rep.get("table") or {}
        if not tab.get("rows"):
            continue
        L = getattr(page.session, "effort", None) if getattr(page, "session", None) is not None else None
        for t in tab.get("listed_not_used") or []:
            out.setdefault(t, []).append(__import__("writtenout").table_words(L, vol, t)    # 4.216.0 (UO-B)
                                         or f"in {vol}'s Acronyms table, not used there")
        for t in tab.get("used_not_listed") or []:
            out.setdefault(t, []).append(f"used in {vol}, not in its Acronyms table")
    return {t: "; ".join(v) for t, v in out.items()}
