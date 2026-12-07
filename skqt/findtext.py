"""The words around a typed find, for the preview (4.134.1: moved out of foundview, which was at its size limit).
A Word find shows its own place in the passage the scan named (wordplace, step F1); other typed text shows the passage
around the first match. Files are only read. Rules only (No AI)."""
import html
import re

from . import design as D
from .whereview import docx_snippet


def _fold(t):
    import app_gui as A
    return A.fold(str(t or "")).casefold()


def typed_html(path, loc, term, para=None, nth=0, info=None):
    """The passage a typed find is in, every match highlighted; None when the term is not in the file's typed text.
    4.134.1 (F1): a Word find shows its own place in the passage the scan named (wordplace); info gets count and k."""
    if path.lower().endswith(".docx"):
        import wordplace as WP
        pl = WP.place(path, loc, term, nth)
        if pl is not None:
            (info if info is not None else {}).update(count=pl["count"], k=pl["k"])
            return WP.html_of(pl, term, D.tokens())
        sn = docx_snippet(path, para, term)
        if sn:
            return sn
    import app_gui as A
    chunks = A.typed_chunks(path)
    where = loc.split(" (", 1)[1].rstrip(")") if " (" in loc else ""
    ft = _fold(term)
    pick = [c for c in chunks if where and where.split(",")[0] in str(c[0])] or list(chunks)
    for _lbl, text in pick:
        k = _fold(text).find(ft)
        if k >= 0:
            a, b = max(0, k - 400), min(len(text), k + len(term) + 400)
            t = D.tokens()
            seg = html.escape(text[a:b])
            seg = re.sub(re.escape(html.escape(text[k:k + len(term)])),
                         lambda m: f"<span style='background:{t['warn_soft']};outline:2px solid {t['warn']};font-weight:700'>{m.group(0)}</span>",
                         seg, flags=re.I)
            return f"<p style='color:{t['muted']}'>{html.escape(str(_lbl))}</p><p>{'...' if a else ''}{seg}{'...' if b < len(text) else ''}</p>"
    return None
