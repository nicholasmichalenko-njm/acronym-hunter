"""How a find is labeled now, in words (4.317.0). His words, 2026-12-23 11:45 MT: "the tools that appear near the find dont
clearly allow the user to see if the find is labeled as not text, exclusion for the effrot or for everything". One place
says it for the Quick Bar's label, the Decision Card's State Line and the check on the choice that made it.

of(s, term, key) every label it has, the one that counts first: (key, words, kind). key is the choice's own (notwhy.SAYS),
"add", "review", or "" when no button makes it; kind is its color (cardtiles.KINDS), "list" or "open".
A decision for the effort's list comes first, then an exclusion (the wider one), then Not a term. Rules only (No AI)."""
import acrgone as GO
import acrlater as LT
import acrpages as AG
import acrskip as SK
import app_gui as A
import diag
from . import cardtiles as CT, design as D

EVERY = {"ordinary": "Ordinary word: every effort", "excl_every": "Excluded: every effort"}
OPEN = ("", "To decide", "open")


def _lists(s, t, d):
    """The exclusion list or lists the term is on, the shared one first."""
    import exclusionlists as XL
    out = []
    if XL.where_left_out(t, s) is not None or AG.left_out(d) and not d.get("part_of_word"):
        where = XL.where_left_out(t, s) or (("effort", "") if d.get("excluded_here") else ("every", ""))
        if where[0] == "every":
            k = "ordinary" if where[1] == XL.TERMINOLOGY else "excl_every"
            out.append((k, EVERY[k], "never"))
        if where[0] == "effort" or d.get("excluded_here"):
            out.append(("excl_effort", "Excluded: this effort", "never"))
    if d.get("part_of_word") and SK.is_skipped(d):
        out.append(("inword", f"Part of {d['part_of_word']}: every effort", "here"))
    return out


def _here(s, t, key):
    """Taken out on this page (key: the page's own key): Not text, Misread, or Not a term for the page or the document."""
    got = _picture(s, t, key)
    if got:
        return got
    return [("doc", "Not a term: this document", "here")] if GO.whole(s, t, key) else [("here", "Not a term: this page", "here")]


def _picture(s, t, page=None):
    """Not text or Misread, when that is why the term is Not a term (page: only the samples from that page)."""
    import efftrain as ET
    import notext as NT
    try:
        if any(A.fold(r[0]).strip() == A.fold(t).strip() for r in NT.rows()):
            return [("nottext", "Not text: every effort on this PC", "never")]
        root = ET._root(s)
        kinds = {x.get("kind") for x in (ET.load(root) if root else []) if x.get("read") == t and not x.get("right")
                 and (page is None or x.get("where") == page)}
        if "not text" in kinds:
            return [("nottext", "Not text: this page" if page else "Not text: this effort", "never")]
        if "misread" in kinds:
            return [("misread", "Misread: this page" if page else "Misread: this effort", "never")]
    except OSError:                                       # a list open in Excel: Not a term still says enough
        diag.swallowed()
    return []


def of(s, t, key=None):
    d = (getattr(s, "results", None) or {}).get(t) or {}
    if key and GO.mine(s, t, key):
        return _here(s, t, key)
    st, out = AG.shown_state(d), []
    if key and __import__("acrdoubt").held(s, key, t):       # 4.348.0: on the list, and this place still to decide
        out.append(("", "Skipped here", "here") if __import__("acrskiphere").has(s, key, t) else OPEN)
    elif AG.state_of(d) == "list" and st == "list":
        out.append(("add", "On the effort list", "list"))
    elif st == "tied":
        to = d.get("form_of") or d.get("plural_of") or d.get("part_of")
        how = "A form of" if d.get("form_of") else "Plural of" if d.get("plural_of") else "Part of"
        out.append(("form" if d.get("form_of") else "plural" if d.get("plural_of") else "", f"{how} {to}", "change"))
    out += _lists(s, t, d)
    if AG.state_of(d) == "not":
        out += _picture(s, t)
        if d.get("effort") == "Not a term" or not out:
            out.append(("effort", "Not a term: this effort", "here"))
    if st == "decide":
        reason = LT.reason_of(s, t)
        if reason:
            word = LT.label(reason)[1]
            out.append(("review" if reason == "author" else "", word[:1].upper() + word[1:], "review"))
        elif key and __import__("acrskiphere").has(s, key, t):
            out.append(("", "Skipped here", "here"))
        else:
            out.append(OPEN)
    for m in __import__("acronlyas").left_out_meanings(s, t):
        out.append(("excl_only", f"Excluded only as {m}", "never"))
    return out or [OPEN]


def main(s, t, key=None):
    return of(s, t, key)[0]


def keys(labels):
    """The choices to mark. A find marked Not text is Not a term too: only the reason he pressed is marked."""
    got = {k for k, _w, _c in labels if k}
    return got - {"effort"} if got & {"nottext", "misread"} else got


def on_card(op, f):
    """The labels of the open card's term, read once for each card (a card is drawn again after every decision)."""
    if getattr(f, "labels", None) is None:
        f.labels = of(op.session, f.terms[0], getattr(op, "key", None))
    return f.labels


def mark(op, f):
    """The check on the Decision Card's own choices."""
    now = keys(on_card(op, f))
    for k, b in (getattr(f, "why", None) or {}).items():
        b.set_now(k in now)
    for b in getattr(f, "choices", []) or []:
        b.set_now(b.icon_key in now)
    return now


def colors(kind):
    t = D.tokens()
    if kind == "list":
        return t["ok"], t["ok_soft"]
    if kind == "open":
        return t["text"], t["surface2"]
    return CT.colors(kind)
