"""Copy Review on a PowerPoint deck (4.367.0, LD-2; open item 300; techdeck.py reads it). The page is the one Word drafts use: the
findings say their slide, the answers are kept the same way, and what is open goes to PowerPoint with its slide and shape.
Two things differ: the rules that are off for slides are left out, and no edited copy is made here, because a deck's words
are changed in PowerPoint. Rules only; nothing leaves the PC."""
import figspell as FSP
import techdeck as TK
import techedit as T
import techsheet as TS

READS = (".docx",) + TK.DECKS
COPY_TIP = ("The accepted findings as tracked changes, each with a comment, in a dated copy beside the draft; accepted "
            "cross-references go to Word's Apply Cross-reference Fixes")
NO_COPY = "No edited copy is made of a PowerPoint deck. Make the changes in PowerPoint; this list says which slide each one is on."


def reads(path):
    return str(path or "").lower().endswith(READS)


def text(page, path, level, refs):
    """(the text's findings, its paragraphs, the rules read with) of a Word draft or a deck."""
    deck = TK.is_deck(path)
    ep = getattr(page.host, "effort_path", "") or ""
    if ep:                                                # 4.382.0 (NC-1): names kept as right in Word count here too
        TS.take_in_names(page.host.ws, __import__("effortdata").folder(ep))
    sheet = TS.for_review(page.host.config_dir, page.host.ws, deck=deck)
    page.deck = TK.read(path) if deck else None
    if deck:
        return TK.review(page.deck, level, dict(sheet, skips=[]), refs), page.deck["paras"], sheet
    src = T.read(path)
    return T.review(src, level, dict(sheet, skips=[]), refs, path=path), src[0], sheet


def figures(page, path):
    """The figures to check for spelling: a draft's, or a deck's pictures."""
    return FSP.figures(path) if page.deck is None else TK.figures(page.deck, path)


def figure_findings(page, finds):
    return FSP.findings(finds) if page.deck is None else TK.picture_findings(finds, page.deck)


def copy_button(page, accepted):
    path = page.cur if page.found else page.draft.currentData()
    deck = TK.is_deck(path)
    page.b_copy.setEnabled(accepted > 0 and not deck)
    page.b_copy.setToolTip(NO_COPY if deck else COPY_TIP)


def no_copy(page):
    """True, and says why, when the file read is a deck."""
    if not TK.is_deck(page.cur):
        return False
    page.host.status(NO_COPY)
    return True


def left_words(path, n):
    where = "are not pictures, so they stay on this list only" if TK.is_deck(path) else "are in the edited copy's comments only"
    return f"; {n} in charts or SmartArt {where}" if n else ""


