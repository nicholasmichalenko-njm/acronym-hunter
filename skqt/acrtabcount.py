"""The counts on the Acronyms tab names (4.179.0, step DC3; call 4 of the drafts design, as the 2026-12-09 sketch
showed): Decide (finds to decide), Changes (the changes in each draft's newest comparison, added up), First use
(findings to fix). List carries none.

of(main, key) -> the count for a tab when its row is built (0: no count shown)
refresh(main, known=None) -> the tab names brought in step, without building the row again; known {key: n} from the
    page that just counted
Plain Qt; rules only (No AI); nothing leaves the PC."""
import diag

KEYS = ("acronyms", "acrchanges", "draftacr")


def _decide(main):
    ap = getattr(main, "acronym_page", None)
    c = getattr(ap, "_counts", None) if ap is not None else None
    return int((c or {}).get("To decide", 0) or 0)


def _changes(main):
    cp = getattr(main, "acrchanges_page", None)
    if cp is None or getattr(main, "ws", None) is None:
        return 0
    import acrbydraft as BD
    listed, customer = cp._lists()
    # 4.187.7 (his words, 2026-12-14: "how could there already be 21 changes if it's the first draft I've uploaded"): a
    # draft read once has nothing to compare, so the tab counts nothing for it (its figures to check stay on Changes)
    return sum(len([r for r in BD.rows(main.ws, v, listed=listed, customer=customer, custlist=cp._custlist()) if not r.get("first")])
               for v in BD.drafts(main.ws))


def _first_use(main):
    fp = getattr(main, "draftacr_page", None)
    return sum(1 for r in (getattr(fp, "rows", None) or []) for f in ((r.get("report") or {}).get("findings") or [])
               if f.get("kind") != "unlisted")


def of(main, key):
    if key not in KEYS or getattr(main, "ws", None) is None:
        return 0
    try:
        return {"acronyms": _decide, "acrchanges": _changes, "draftacr": _first_use}[key](main)
    except Exception:  # noqa: BLE001  a count that cannot be made is not shown
        diag.swallowed()
        return 0


def refresh(main, known=None):
    keys, bar = (getattr(main, "_tab_keys", None) or []) if main is not None else [], getattr(main, "page_tabs", None)
    if bar is None or "acrchanges" not in keys:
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
        out[k] = n
    from . import acrtopline as TL                        # a longer tab name may leave the line less room
    TL.fit(main)
    return out
