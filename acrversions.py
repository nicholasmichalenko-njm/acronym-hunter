"""A new version of one of an Acronym Finder job's files, compared with the one before (QF2, 4.146.0; the acronyms
direction page, "The Acronym Finder window, and no More menu"; Nicholas 2026-12-07 07:22 MT: "I want to be able to see
the differences").

When a file is added to a job that already read files, the window asks what it is: another file for this job, a new
version of one of the job's files, or the start of a separate job. For a new version, the old version's finds are kept
as a snapshot (in acrchecks' shape), the new file is read in its place, and the two are compared with the effort's own
Changes rules (acrchecks.changes): New, Gone, Meanings differ, Only in a figure now, Changed in a figure. The comparison
is kept in the job's folder (finder_changes.json) and shown on the window's Changes tab. A Gone term is taken off only
when the person says so, from its row. Rules only (No AI); nothing leaves the PC.

snapshot(session, name) -> one file's finds; compare(before, after, listed) -> [{"kind", "term", "said"}]
save(root, rec) / load(root) / clear(root); same_name(paths, new) -> the job's file with the new file's name, or ''"""
import datetime, json, os, re

import acrchecks as AK

FILE = "finder_changes.json"
SHOWN = (AK.NEW, AK.GONE, AK.DIFFER, AK.ONLY_FIG, AK.FIG_CHANGED)


def file_of(loc):
    return str(loc or "").split(" (", 1)[0].strip()


def figure_label(loc):
    """A figure's name without its file's name, so the same figure in two versions has the same name."""
    m = re.search(r"\((.*)\)\s*$", str(loc or ""))
    return m.group(1).strip() if m else "the picture"


def snapshot(session, name):
    """The finds of one file of the job (by its file name): for each term, its uses in the text and the figures it is in."""
    import app_gui as A
    want, terms = str(name or "").casefold(), {}
    for t, d in ((getattr(session, "results", None) or {}).items()):
        if str(t).startswith("[") or d.get("file_error"):
            continue
        text, figs = 0, []
        for loc in d.get("locations") or []:
            if not loc or file_of(loc).casefold() != want:
                continue
            if A.loc_kind(loc) == "figure":
                lab = figure_label(loc)
                if lab not in figs:
                    figs.append(lab)
            else:
                text += 1
        if text or figs:
            terms[t] = {"text": text, "figures": figs, "para": 0, "head": "", "spelled_first": True, "spelled_as": []}
    figures = {}
    for t, e in terms.items():
        for lab in e["figures"]:
            figures.setdefault(lab, []).append(t)
    return {"at": datetime.datetime.now().isoformat(timespec="seconds"), "file": os.path.basename(name or ""),
            "terms": terms, "figures": {k: sorted(v) for k, v in figures.items()}, "unread": [], "figure_info": {}}


def compare(before, after, listed=None):
    """The effort's Changes rules on two versions of one file; only the kinds the Finder can tell."""
    return [c for c in AK.changes(before, after, listed or {}) if c["kind"] in SHOWN]


def save(root, rec):
    with open(os.path.join(root, FILE), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    return rec


def load(root):
    try:
        with open(os.path.join(root, FILE), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) and isinstance(d.get("changes"), list) else None


def clear(root):
    try:
        os.remove(os.path.join(root, FILE))
    except OSError:
        pass


def same_name(paths, new):
    """The job's file that has the new file's name (a file read again after it was changed), or ''."""
    b = os.path.basename(new).casefold()
    return next((p for p in paths or [] if os.path.basename(p).casefold() == b), "")
