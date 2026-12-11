"""The first check of a draft that came from the Acronym Finder, read again as a draft's check (4.169.2).

His words, 2026-12-10 10:41 MT: "I added the draft of the effort. Now how would I see the differences in finds across
the drafts for acronyms". A job saved from the Finder as one of our drafts is kept as that draft's first check (DM1,
4.168.2). The Finder's check holds every find of its scan; a draft's check (acrchecks.snapshot) holds the list's terms
and the terms not in the list, with each first use. Compared with each other, the same file showed about thirty terms
as Gone. So the first time the drafts are read, a Finder's check is made again as a draft's check, from the file it
was made from (kept in Documents), and takes its place with its own time.

finder_made(snap) -> True for a check the Finder made ("by": "finder"; one kept before 4.169.2 has no first use at all)
repair(ws, volumes, check_file) -> [volume] whose first check was made again; check_file(path) -> a draft's report
wanted(ws, volume) -> the file to make it again from, or ""; put(ws, volume, report, path) (4.176.0: the reader's two halves)
A check whose file is no longer on this PC is left as it is. Rules only (No AI); nothing leaves the PC."""
import os

BY = "finder"


def finder_made(snap):
    if not isinstance(snap, dict) or not snap.get("terms"):
        return False
    if snap.get("by") == BY:
        return True
    return ("by" not in snap and not snap.get("figure_info") and not snap.get("unread")
            and all(not e.get("para") and not e.get("head") and not e.get("spelled_as") for e in snap["terms"].values()))


def wanted(ws, volume):
    """4.176.0 (DC1): the file a volume's first check is to be made again from (the Finder made it and its file is on
    this PC), or ""."""
    import acrchecks as AK
    import draftvols as DV
    h = AK.history(ws, volume)
    if not h or not finder_made(h[0]):
        return ""
    path = DV.version_file(ws, volume, h[0].get("file") or "")
    return path if path and os.path.isfile(path) else ""


def put(ws, volume, rep, path):
    """The first check made again from rep (a draft's report of path), in its place with its own time."""
    import acrchecks as AK
    h = AK.history(ws, volume)
    if rep is None or not h or not finder_made(h[0]):
        return False
    snap = AK.snapshot(rep, path)
    snap["at"] = h[0].get("at") or snap["at"]
    return AK.replace(ws, volume, 0, snap)


def repair(ws, volumes, check_file):
    done = []
    for v in volumes:
        path = wanted(ws, v)
        if not path:
            continue
        try:
            rep = check_file(path)
        except Exception:  # noqa: BLE001  a file that can no longer be read: the Finder's check stays
            import diag
            diag.swallowed()
            rep = None
        if put(ws, v, rep, path):
            done.append(v)
    return done
