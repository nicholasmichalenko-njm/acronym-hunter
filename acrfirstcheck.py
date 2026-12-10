"""The first check of a draft that came from the Acronym Finder, read again as a draft's check (4.169.2).

His words, 2026-12-10 10:41 MT: "I added the draft of the effort. Now how would I see the differences in finds across
the drafts for acronyms". A job saved from the Finder as one of our drafts is kept as that draft's first check (DM1,
4.168.2). The Finder's check holds every find of its scan; a draft's check (acrchecks.snapshot) holds the list's terms
and the terms not in the list, with each first use. Compared with each other, the same file showed about thirty terms
as Gone. So the first time the drafts are read, a Finder's check is made again as a draft's check, from the file it
was made from (kept in Documents), and takes its place with its own time.

finder_made(snap) -> True for a check the Finder made ("by": "finder"; one kept before 4.169.2 has no first use at all)
repair(ws, volumes, check_file) -> [volume] whose first check was made again; check_file(path) -> a draft's report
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


def repair(ws, volumes, check_file):
    import acrchecks as AK
    import draftvols as DV
    done = []
    for v in volumes:
        h = AK.history(ws, v)
        if not h or not finder_made(h[0]):
            continue
        path = DV.version_file(ws, v, h[0].get("file") or "")
        if not path or not os.path.isfile(path):
            continue
        try:
            rep = check_file(path)
        except Exception:  # noqa: BLE001  a file that can no longer be read: the Finder's check stays
            import diag
            diag.swallowed()
            rep = None
        if rep is None:
            continue
        snap = AK.snapshot(rep, path)
        snap["at"] = h[0].get("at") or snap["at"]
        if AK.replace(ws, v, 0, snap):
            done.append(v)
    return done
