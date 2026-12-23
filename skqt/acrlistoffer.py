"""Acronyms offers the customer's acronym list it sees on Documents (4.312.0; UF-1, G4): one line under the tab row, one
click to use it, one to say it is not a list. The rules are custlistoffer's. Plain Qt; no AI."""
import custlistoffer as CO
import diag
from .offerline import Offer


def show(main, on):
    """The line, on the Acronyms tabs while a list is offered. Returns how many are."""
    line = getattr(main, "custlist_offer", None)
    got = []
    if on:
        try:
            got = CO.offers(getattr(main, "ws", None))
        except Exception:  # noqa: BLE001  an offer is never worth a page that will not open
            diag.swallowed()
    if line is None:
        if not got:
            return 0
        line = main.custlist_offer = Offer("Use it as the customer's list", lambda: use(main), "Its terms are found in the documents and its meanings "
                                           "come first, for this effort", no=("Not a list", lambda: turn_down(main), "It is not offered again"))
        box = main.page_tabs_box
        lay = box.parentWidget().layout()
        lay.insertWidget(lay.indexOf(box) + 1, line)
    line.got = got
    line.show_text(CO.words(got))
    line.button.setText("Use the newer version" if len(got) == 1 and got[0]["instead"] else "Use it as the customer's list" if len(got) == 1
                        else f"Use all {len(got)}")
    return len(got)


def _done(main):
    from . import acrtopline as TL
    TL.refresh(main)
    show(main, True)


def use(main):
    ap = main.acronym_page
    if ap.session is None:
        return []
    got = ap.client_lists(offers=main.custlist_offer.got)
    diag.activity("customer_list_offer_used", n=len(got or ()))
    if got:
        main.toast("The customer's meanings come first now: " + ", ".join(got))
    _done(main)
    return got


def turn_down(main):
    CO.no(main.ws, main.custlist_offer.got)
    diag.activity("customer_list_offer_no")
    _done(main)
