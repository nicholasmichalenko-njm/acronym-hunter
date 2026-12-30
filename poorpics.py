"""The pictures neither reader could read well, named after a read (4.373.0, PR-2 of open item 304).

His pick 2026-12-29: "Name the pictures it clearly failed on". A picture still unsure after it was turned (picturn) is
named on Decide in one line, "2 pictures could not be read well. Check them by eye.", and opens at its place. One looked
at leaves the line; the next read says it again if it still reads badly. No percentages: the readers' confidence is not a
score. Kept in the effort's settings.

of_capture(capture) -> [place] of a scan's pictures read badly (app_gui.POOR among each file's skips)
scanned(ws, places)            the places of the scan just done (the drafts' stay)
drafted(ws, volume, path, figures)    a draft's figures read just now (draftfigs.terms)
left(ws, path_of) -> [{"place", "name"}] not looked at yet, in files still here
looked(ws, place)              words(rows) -> the line, "" for none
Rules only (No AI); nothing leaves the PC."""
import os

import diag

KEY = "poor_pictures"


def of_capture(capture):
    import app_gui as A
    return list(dict.fromkeys(label for entry in (capture or {}).values() for label, why in (entry or {}).get("skips") or []
                              if why == A.POOR))


def _all(ws):
    return list((ws.get(KEY) if ws is not None else None) or [])


def scanned(ws, places):
    if ws is None:
        return
    old = _all(ws)
    new = [{"place": p, "name": p} for p in places] + [r for r in old if r.get("volume")]
    if new != old:
        ws.set(KEY, new)


def drafted(ws, volume, path, figures):
    if ws is None:
        return
    old = _all(ws)
    new = [r for r in old if r.get("volume") != volume]
    poor = (figures or {}).get("poor") or []
    if poor:
        at = _places(path, volume, [n for _lab, n in poor])
        new += [{"place": at[n], "name": f"{volume}, {lab}", "volume": volume} for lab, n in poor]
    if new != old:
        ws.set(KEY, new)


def _places(path, volume, paras):
    """{paragraph: the draft's passage that holds it, or the one before it}, as draftvols.places names a passage."""
    import app_gui as A
    import draftvols as DV
    whole, base, spans = f"{DV.FROM}: {volume}", os.path.basename(path or ""), []
    try:
        for label, _text in A.typed_chunks(path):
            span = A._para_span(str(label))
            if span and label.startswith(base + " (") and label.endswith(")"):
                spans.append((span[0] - 1, label[len(base) + 2:-1]))
    except Exception:  # noqa: BLE001  the volume's name alone
        diag.swallowed()
    out = {}
    for n in paras:
        before = [s for s in spans if n is not None and s[0] <= n]
        out[n] = whole + DV.SEP + max(before)[1] if before else whole
    return out


def left(ws, path_of=None):
    from skqt.whereview import parse_loc
    return [r for r in _all(ws) if not r.get("seen") and (path_of is None or path_of(parse_loc(r["place"])[0]))]


def looked(ws, place, name=None):
    if ws is None:
        return
    rows = _all(ws)
    for r in rows:
        if r["place"] == place and name in (None, r["name"]):
            r["seen"] = True
    ws.set(KEY, rows)


def words(rows):
    n = len(rows)
    return "" if not n else "1 picture could not be read well. Check it by eye." if n == 1 else f"{n} pictures could not be read well. Check them by eye."
