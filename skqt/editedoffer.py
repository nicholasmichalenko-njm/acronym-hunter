"""The line on Copy Review that adds the edited copy to Documents as the next draft (4.312.0, G7; editednext.py)."""
import diag
import editednext as EN
from .offerline import Offer


def line(page):
    page.edited_offer = Offer(EN.BUTTON, lambda: file(page), "A copy is kept on Documents as the newest version of the draft, with the changes made in it. "
                              "The file beside the draft stays as it is")
    return page.edited_offer


def show(page):
    ws = getattr(page.host, "ws", None)
    try:
        page.edited_offer.got = EN.waiting(ws, page.draft.currentData()) if ws is not None else None
    except Exception:  # noqa: BLE001  an offer is never worth a page that will not open
        diag.swallowed()
        page.edited_offer.got = None
    return page.edited_offer.show_text(EN.words(page.edited_offer.got))


def file(page):
    """The copy is filed. Copy Review stays on the draft it was reading."""
    from . import draftreader as DRD
    from . import incomingwin as IW
    import draftvols as DVL
    before = IW.newest(page.host.ws)
    try:
        got = EN.file(page.host.ws, page.edited_offer.got)
    except Exception as e:  # noqa: BLE001
        diag.swallowed()
        page.host.status(f"The draft could not be added ({type(e).__name__}). Nothing was changed.")
        return None
    if got is None or got[1] == "other":
        page.host.status("The draft could not be added: the file is gone, or Documents holds it as something else.")
        show(page)
        return None
    try:
        page.host.library_page.refresh()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    DRD.notice(page.host, now=True)
    v = (got[0].get("versions") or [{}])[-1]
    page.host.toast(f"{got[0].get('name', 'The draft')}: {v.get('label') or 'the next draft'} is on Documents."
                    + ("" if DVL.is_deck(page.edited_offer.got["path"]) else " Acronyms offers it to check."))
    diag.activity("edited_copy_filed")
    IW.after_filed(page.host, before)                    # 4.358.0 (ID-1)
    show(page)
    return got
