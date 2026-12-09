"""Step through where a term is used (4.168.3, NU1; Nicholas 2026-12-09 11:29 MT: "the page back and forward buttons
make no sense in the list view where I really just want to see where the item I'm reviewing is used throughout the
document(s)"; 12:58 MT: "knowing where it was found section wise and page wise could be helpful").

install(fv, path_of, copies) turns a preview (foundview.FoundView) into a walk of the term's uses: Previous use and
Next use step through every find, place after place, across the files; the line above says which place of how many
and where (acrwhere.step: "3 of 12: file, section, p. 17"); Page < and > and Previous and Next place are put away,
since the two buttons cover them. Plain Qt; no AI."""
import acrwhere as WH

PREV, NEXT = "Previous use", "Next use"


def page_of(path_of, copies):
    """A Word place's page in words, from Word's page copy when there is one ("" otherwise)."""
    def f(loc):
        try:
            import wordpages as WPG
            name = WH.parts(loc)["file"]
            folder = copies() if callable(copies) else copies
            return WPG.page_label(path_of(name) or "", loc, folder or WPG.pc_folder())
        except Exception:  # noqa: BLE001  the place is still said, without its page
            return ""
    return f


def line(fv):
    n = len(fv.locs)
    if not n or not (0 <= fv.k < n):
        return "No place recorded."
    one = len({WH.parts(x)["file"] for x in fv.locs}) == 1
    return WH.step(fv.k + 1, n, fv.locs[fv.k], getattr(fv, "use_page_of", None), one_file=one)


def install(fv, path_of=None, copies=None):
    fv.locs = WH.in_order(fv.locs)
    fv.use_page_of = page_of(path_of or fv.path_of, copies if copies is not None else fv.copies)
    for b in (fv.b_pprev, fv.b_pnext, fv.b_prev, fv.b_next):
        b.setVisible(False)
    fv.b_fprev.setText(PREV); fv.b_fprev.setToolTip("The use of the term before this one, in this file or the one before")
    fv.b_fnext.setText(NEXT); fv.b_fnext.setToolTip("The next use of the term, in this file or the next")
    shown = fv.show_k

    def show_k():
        r = shown()
        fv.where.setText(line(fv))
        fv.where.setToolTip(fv.locs[fv.k] if 0 <= fv.k < len(fv.locs) else "")
        for b in (fv.b_pprev, fv.b_pnext, fv.b_prev, fv.b_next):
            b.setVisible(False)
        return r
    fv.show_k = show_k
    fv.k, fv.find_k, fv.page_k = 0, 0, None
    fv.show_k()
    return fv
