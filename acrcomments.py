"""4.215.0 (CM1; Nicholas 2026-12-17 12:40 MT: "I need to be able to toggle if comments are to be included or not in a
acronym search"). Whether the acronym scan counts what is written in comments: Word's comment balloons and Excel's
cell comments. The reader still reads them and keeps them with the scan's saved text (Why is a term missing? can say a
term was only in comments); only the matching leaves them out, so a saved scan that is matched again follows the box. Kept on this PC (settings
"acr_read_comments"), for every effort and the Acronym Finder. Off unless ticked: comments are reviewers' notes that
never ship with the document. The Word macros' Acronym Quick Check reads the document's main text only, never its
comments, so it needs no box."""
import re

KEY = "acr_read_comments"
LABEL = "Include comments"
TIP = ("Also find acronyms written in Word comments and Excel cell comments. Off: comments are left out of the list, "
       "the counts and first use. Kept on this PC")
_LABEL = re.compile(r"\(Comments\b|\([^()]* comments\)")


def is_comment(label):
    """True for a place read from comments: Word "(Comments)" (and a picture in a comment), Excel "(Sheet1 comments)"."""
    return bool(_LABEL.search(label or ""))


def reading():
    """True when the scan counts comments (the box is ticked)."""
    try:
        import app_gui
        return bool((app_gui.load_settings() or {}).get(KEY, False))
    except Exception:  # noqa: BLE001  no settings file yet
        return False


def set_reading(on):
    import app_gui
    st = app_gui.load_settings() or {}
    st[KEY] = bool(on)
    app_gui.save_settings(st)
    return bool(on)


def keep(chunks, on=None):
    """The chunks the matching counts: all of them, or all but the comments when Include comments is not ticked."""
    if reading() if on is None else on:
        return chunks
    return [c for c in chunks if not is_comment(c[0])]
