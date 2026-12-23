"""What the effort holds, as plain numbers (3.96.0): the counts on the Overview and Shred, and two the "Complete means" lines
read (changes_left, made). The six steps and the next step it worked out until 4.301.0 gave way to the board "Where
things stand" (standboard.py, 4.302.0). Rules only (No AI); nothing leaves the PC."""
import datetime

_PAIR_COUNT = {}                                       # (effort folder, pair key): changes in a version not opened yet


def changes_left(ws):
    """How many changes new versions made that nobody has reviewed yet."""
    import changereview as CHR
    import docversions as DV
    rv = CHR.Review(ws.root).load()
    n = sum(k for _a, _b, k in rv.undecided())
    for d in DV.Library(ws.p("documents")).load().docs:    # 4.6.0: a new version not opened yet counts its changes too
        vs = d.get("versions") or []
        for k in range(1, len(vs)):
            key = CHR.pair_key(vs[k - 1], vs[k])
            if not vs[k].get("reviewed") and key not in rv.pairs:
                ck = (ws.root, key)                        # 4.7.1: versions never change, so a pair is compared once
                if ck not in _PAIR_COUNT:
                    lib = DV.Library(ws.p("documents"))
                    c = DV.summary(DV.compare(lib.text(vs[k - 1]), lib.text(vs[k])))
                    _PAIR_COUNT[ck] = c["changed"] + c["added"] + c["removed"]
                n += _PAIR_COUNT[ck]
    return n


def facts(ws, effort_path="", M=None, acronyms_left=None, today=None):
    """What the effort holds, as plain numbers (each part on its own: one that cannot be read is left as None)."""
    today = today or datetime.date.today()
    f = {"today": today, "docs": 0, "to_check": 0, "reqs": None, "compare": 0, "sections": 0, "made": False,
         "acronyms": acronyms_left, "drafts_read": False, "check": None, "due_date": None, "days": None, "due": "",
         "items": 0, "acr_total": 0, "reshred": 0}
    if ws is None:
        return f
    import diag
    try:
        import effortstate as ES
        d = ES.State(ws, effort_path, M).dashboard(today)
        f["reqs"], f["due_date"], f["days"], f["due"] = d["reqs"], d["due_date"], d["days_to_due"], d["due"]
        f["to_check"] = d["to_review"]
        if f["acronyms"] is None:
            f["acronyms"] = d["acronyms"]["No definition"]
        f["acr_total"] = d["acronyms"]["total"]
    except Exception:  # noqa: BLE001
        diag.swallowed()
    try:
        import docversions as DV
        lib = DV.Library(ws.p("documents")).load()
        f["docs"] = len(lib.all)
        f["to_check"] = max(f["to_check"], len(lib.undecided()))
    except Exception:  # noqa: BLE001
        diag.swallowed()
    try:
        f["compare"] = changes_left(ws)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    try:                                                   # 4.6.0: the passages Changes sent back to Shred
        import reshred as RS
        f["reshred"] = len(RS.Queue(ws.root).load().open_items())
    except Exception:  # noqa: BLE001
        diag.swallowed()
    if M is not None:
        f["items"] = sum(1 for it in M.items if it.get("type") != "Heading")
        try:
            import outline_ops as O
            vols = O.volume_heads(M)
            f["sections"] = sum(1 for lab in O.labels(M) if lab not in vols)
        except Exception:  # noqa: BLE001
            diag.swallowed()
        f["made"] = made(M)
    try:
        import effortrec as R
        import setupread as SRD
        rec = R.Record(ws.root)
        f["drafts_read"] = bool(SRD.dashboard(rec)["read"])
        last = next((e for e in reversed(rec.data.get("timeline") or [])
                     if e.get("kind") == "check" and str(e.get("text", "")).startswith(("Final Check", "Submission Check:"))), None)
        if last:
            f["check"] = {"at": str(last.get("at", ""))[:10], "ok": " 0 fail" in str(last.get("text", ""))}
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return f


def made(M):
    """The setup has been made at least once (Setup's Make the setup writes it in the matrix's history)."""
    return any(len(h) > 3 and h[2] == "(setup)" and str(h[3]).startswith("setup made") for h in (getattr(M, "history", None) or []))
