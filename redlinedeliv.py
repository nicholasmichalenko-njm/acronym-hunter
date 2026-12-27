"""A redline is a deliverable (4.354.0, RL-A, open item 275; Nicholas 2026-12-26: "Redlined docs are almost always
deliverable fyi"). take: the copy to send becomes the file of the document's Redline We Return by itself, the newest
standing in for the one before, which stays in the Redlines folder; the customer's document stays named as its source.
look: what Submission Check says about that file. The tracked copy, for our team, is never taken. A redline whose
deliverable was taken off is exported the same way. Rules only (No AI); nothing leaves the PC; no Qt."""
import os

from counted import s as _pl


def take(rec, doc_id, made, who=None):
    """The copy just made is the deliverable's file. Returns the names of the deliverables that took it."""
    import deliverables as DL
    import delivnext as DN
    if made.get("kind", "plain") != "plain":
        return []
    out = []
    for d in DL.items(rec):
        if d.get("doc_id") == doc_id and DN.kind_key(d) == "redline":
            d["file"] = made["path"]; d.pop("our_doc", None); d.pop("file_wanted", None)
            rec.log("deliverable", f"{d['name']}: its file is {os.path.basename(made['path'])}", ref={"deliverable": d["id"]}, who=who)
            out.append(d["name"])
    if out:
        rec.save()
    return out


def look(path, sent):
    """(True when a person need not look, one line) for a redline deliverable's own file. sent: redlinework.sent's answer
    for the document, or None."""
    import redlinesheet as RS
    import redlinewrite as RW
    name, low, last = os.path.basename(path), path.lower(), (sent or {}).get("last") or {}
    out = []
    try:
        held = RS.left(path) if low.endswith(RS.EXCEL) else RW.left(path) if low.endswith((".docx", ".docm")) else []
    except Exception:  # noqa: BLE001
        return False, f"{name} could not be read."
    if held:
        out.append(f"It still holds {_and(held)}.")
    if last.get("path") == name:                             # one of our copies: what its export found
        if sent["stale"]:
            out.append("Redlines were changed after it was made: export it again in Redlining.")
        for key, one, many in (("errors", "formula shows an error because of our numbers", "formulas show an error because of our numbers"),
                               ("leaves_out", "total leaves a changed number out", "totals leave a changed number out"),
                               ("not_placed", "redline is not in it", "redlines are not in it"),
                               ("differences", "difference from the page", "differences from the page")):
            n = last.get(key) or 0
            if n:
                out.append(f"{n} {one if n == 1 else many}.")
    return not out, f"{name} is the copy to send." + (" " + " ".join(out) if out else "")


def none_yet(sent, excel):
    """(is it a fail, one line) for a redline deliverable with no file of its own, or None when Redlining holds nothing."""
    n = (sent or {}).get("rows") or 0
    if n:
        return True, f"{n} redline{_pl(n)} in Redlining and no copy to send yet. Export to {'Excel' if excel else 'Word'} there makes it."
    return (False, "No redline in it yet.") if excel else None


def _and(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
