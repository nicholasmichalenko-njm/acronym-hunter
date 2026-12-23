"""Bring It Back (4.317.0): the one step on the card and the Quick Bar of a find taken out on this page (Not text, this page,
this document; acrgone). Its other choices wait, greyed, until it is a find again. Rules only (No AI)."""
import acrgone as GO
import diag
from . import cardtiles as CT, design as D

BACK = "Bring It Back"
TIP = "Makes it a find to decide again, where it was taken out"
FIRST = "bring this find back first"


def _taken(op, f):
    return len(f.terms) == 1 and bool(f.items) and all(x.get("taken") for x in f.items)


def button(op, f):
    return D.button(BACK, "ghost", lambda: bring(op, f.terms[0]), TIP) if _taken(op, f) else None


def hold(op, f):
    """Greys every choice of a card whose find was taken out here. True when it did."""
    if not _taken(op, f):
        return False
    for b in [f.main, f.b_later] + list(f.why.values()) + list(f.choices or []):
        CT.grey(b, FIRST)
    return True


def bring(op, t):
    """The find back on the page; a Not text one also comes off this PC's list (only the page's own row) and the effort's
    samples. Undo takes it out, the list and the samples as they were."""
    import efftrain as ET
    import notext as NT
    s, key = op.session, op.key
    locs = GO.back(s, t, key)
    if not locs:
        return None
    root = ET._root(s)
    old = [(x, _crop(root, x)) for x in (ET.load(root) if root else [])
           if x.get("kind") == "not text" and x.get("read") == t and x.get("where") == key]
    for x, _c in old:
        ET.remove(s, x["id"])
    off, still = NT.take_mine(t)
    diag.activity("acronym_bring_back")

    def undo():
        GO.again(s, t, locs)
        for x, crop in old:
            kept = {k: v for k, v in x.items() if k not in ("id", "crop")}         # its time and any other key, as they were
            ET.add(s, "not text", t, x.get("right", ""), [key], crop=crop, extra=kept)
        try:
            NT.put_back(off)
        except OSError:                                    # the list is open in Excel: the page is still as it was
            diag.swallowed()
    line = f"{t} is a find again."
    if still:                                              # another tool's row, or the list is open in Excel
        line += " It is still on this PC's Not Text list, so later scans of pictures may skip it."
    return op.decided("", undo=undo, line=line, move=False)


def _crop(root, x):
    """The sample's own picture, kept for Undo."""
    import os
    import efftrain as ET
    if not ET.own_crop(x):
        return None
    try:
        from PIL import Image
        with Image.open(os.path.join(root, x["crop"])) as im:
            return im.copy()
    except OSError:
        return None
