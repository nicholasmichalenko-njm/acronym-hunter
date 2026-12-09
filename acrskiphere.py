"""SF18 (4.168.1; his words 2026-12-09: "If I skip, it leaves it as orange and therefore undecided. But I clearly made a
decison to skip which is skip this item vs always skip which always skips something. They are both decisions."): Skip
is a decision about one find, that term on that page. It is kept with the effort, drawn gray (skipped here), counted
apart from To decide, and not served again; the term stays to decide on its other pages. Undo takes it back."""

KEY = "acr_skipped_here"          # page key -> [terms skipped there]


def _store(s):
    ws = getattr(s, "ws", None)
    try:
        return dict(ws.get(KEY) or {}) if ws is not None else {}
    except Exception:  # noqa: BLE001
        return {}


def pairs(s):
    """{(page, term)} skipped here in this effort."""
    return {(k, t) for k, ts in _store(s).items() for t in ts}


def has(s, page, term):
    return (page, term) in pairs(s)


def _save(s, got):
    ws = getattr(s, "ws", None)
    if ws is not None:
        ws.set(KEY, {k: v for k, v in got.items() if v})


def add(s, page, terms):
    got = _store(s)
    new = [t for t in terms if t not in got.get(page, [])]
    got[page] = list(got.get(page, [])) + new
    _save(s, got)
    return new


def remove(s, page, terms):
    got = _store(s)
    got[page] = [t for t in got.get(page, []) if t not in terms]
    _save(s, got)


def adjust_pages(s, pgs):
    """The pages with a find skipped there marked "skipped" and taken out of to_decide (p["skipped"] counts them)."""
    sk = pairs(s)
    for p in pgs:
        n = 0
        for t, st in list(p["terms"].items()):
            if st == "decide" and (p["key"], t) in sk:
                p["terms"][t] = "skipped"; n += 1
        p["skipped"] = n
        p["to_decide"] = max(0, p["to_decide"] - n)
    return pgs
