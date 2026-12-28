"""The counts on the Acronyms tab names (4.179.0, step DC3; call 4 of the drafts design, as the 2026-12-09 sketch
showed): Decide (finds to decide), Lists (4.230.0, DL1: each volume's newest draft against the list, green plus red; the
Changes tab is gone), First use (findings to fix).

of(main, key) -> the count for a tab when its row is built (0: no count shown)
refresh(main, known=None) -> the tab names brought in step, without building the row again; known {key: n} from the
    page that just counted
Plain Qt; rules only (No AI); nothing leaves the PC."""
import diag

KEYS = ("acronyms", "acrlist", "draftacr")


def _decide(main):
    ap = getattr(main, "acronym_page", None)
    c = getattr(ap, "_counts", None) if ap is not None else None
    return int((c or {}).get("To decide", 0) or 0)


def _ordinary(main, n):
    ap = getattr(main, "acronym_page", None)
    return __import__("skqt.acrordinaryui", fromlist=["x"]).split(ap, n)[1] if ap is not None else 0


def _lists(main):
    """4.230.0 (DL1): what is left to decide on Lists, each volume's newest draft against the list (green plus red)."""
    return __import__("skqt.listgroups", fromlist=["x"]).count(main)


def _first_use(main):
    fp = getattr(main, "draftacr_page", None)
    return sum(1 for r in (getattr(fp, "rows", None) or []) for f in ((r.get("report") or {}).get("findings") or [])
               if f.get("kind") not in ("unlisted", "kept", "gone"))      # 4.315.0: a choice kept, or gone, asks nothing


def of(main, key):
    if key not in KEYS or getattr(main, "ws", None) is None:
        return 0
    try:
        return {"acronyms": _decide, "acrlist": _lists, "draftacr": _first_use}[key](main)
    except Exception:  # noqa: BLE001  a count that cannot be made is not shown
        diag.swallowed()
        return 0


def tip(key, n, words=0):
    """4.357.0 (I2): what the number on a tab counts, so it is not taken for a page's or a draft's own count."""
    if not n:
        return ""
    if key == "acronyms" and words:                        # 4.365.0 (OG-A): the likely ordinary words named apart
        from .acrordinaryui import words as said
        return (f"{n - words} term{'' if n - words == 1 else 's'} to decide and " if n > words else "To decide: ") + said(words) + ", in every document read"
    s = "" if n == 1 else "s"
    return {"acronyms": f"{n} term{s} to decide, in every document read",
            "acrlist": f"{n} difference{s} between the newest drafts and the effort's list",
            "draftacr": f"{n} first use finding{s} to fix"}.get(key, "")


def refresh(main, known=None):
    keys, bar = (getattr(main, "_tab_keys", None) or []) if main is not None else [], getattr(main, "page_tabs", None)
    if bar is None or "acrlist" not in keys:
        return None
    from .menudef import TABS
    names = dict(TABS.get("acronyms") or [])
    out = {}
    for i, k in enumerate(keys):
        if k not in KEYS or k not in names:
            continue
        n = (known or {}).get(k)
        n = of(main, k) if n is None else n
        text = f"{names[k]} ({n})" if n else names[k]
        if bar.tabText(i) != text:
            bar.setTabText(i, text)
        bar.setTabToolTip(i, tip(k, n, _ordinary(main, n) if k == "acronyms" else 0))
        out[k] = n
    from . import programdocpick as PDP                   # 4.295.0 (PB-B): each program document's own count
    PDP.count(main)
    from . import acrtopline as TL                        # a longer tab name may leave the line less room
    TL.fit(main)
    return out
