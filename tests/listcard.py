"""For the older acronym tests (4.212.0, AM3): the term list with its own card beside it, as the Acronym Finder shows it.

From 4.212.0 the effort's Decide shows the term list beside the page, and a click opens the page's card (his comment C5,
2026-12-16). The list's own card (acrcard, the found view, the definitions box) is still the Acronym Finder's, so the
tests written for it put the list back as the Finder has it: the table in its split with the card, and the As a list
view reachable again. Only the tests use this."""


def as_finder_list(ap):
    if not getattr(ap, "one_view", False):
        return ap
    ap.one_view = False
    ap.split.insertWidget(0, ap.table)
    ap.table.itemSelectionChanged.connect(ap.show_detail)
    ap.tabs.setVisible(True)
    from skqt import acrlayout as AL, colpick as CP
    ap.table.col_name, ap.table.col_usual = "headstart_terms2", list(AL.LIST_COLS)
    CP.apply(ap.table, list(AL.LIST_COLS))
    return ap
