"""Acronyms in two tabs (3.93.0; claude/stationkeeper-acronyms-two-tabs-3.93.md): On the page (the customer's pages, one
at a time, every find boxed; acrpageview) and The list (the effort's terms, definitions, sources and where each goes;
acrlayout). One set of decisions underneath: a term decided in either tab is decided in both. Each tab has its own
bar with one main button (Next page with finds, 4.56.0: Page done is gone, his answer 10; Add a term). A page opens on On the page while finds are left to decide, else
on The list. Acronym Finder (the tool window) keeps the list with the page beside it. Rules only (No AI)."""
from PySide6.QtWidgets import QHBoxLayout, QStackedWidget, QTabBar, QWidget

import acrpages as AG
import diag
from . import design as D
from .commandbar import CommandBar

TABS = ("On the page", "Everything found")   # 4.26.1: was The list: every find of the scan, with Undecided, Added to effort list, Not a term
EVERY = "Effort list"                     # 4.26.1: was Every term (4.6.0: the Acro List's table, a tab of its own): what was added


def install(page, v):
    from .acrpageview import OnPage
    page.list_only = True                                  # until acrlayout puts the page beside the list (4.26.1)
    page.onpage = OnPage(page)
    page.tabs = QTabBar(); page.tabs.setDrawBase(False); page.tabs.setExpanding(False)
    for name in TABS:
        page.tabs.addTab(name)
    ob = CommandBar(page)
    page.on_bar = ob
    page.b_rescan = ob.add("Scan again", lambda: page.scan_again(),       # 4.29.3: one click reads the same files again
                           "Read the same files again: what you decided is kept, and what the reader finds now is counted again")
    page.b_nextpage = ob.primary("Next page with finds", lambda: page.onpage.next_page(),
                                 "The next page with finds to decide, with its first find selected")
    page.show_not_act = ob.more("Show Not a term", lambda: _show_not(page), checkable=True)
    page.bars = QStackedWidget()
    page.bars.addWidget(ob); page.bars.addWidget(page.bar)
    page.head_w = QWidget()
    head = QHBoxLayout(page.head_w); head.setContentsMargins(0, 0, 0, 0); head.setSpacing(D.SPACE["m"])
    head.addWidget(page.tabs); head.addWidget(page.progress, 1); head.addWidget(page.b_cancel); head.addWidget(page.bars)
    page.tab_stack = QStackedWidget()
    page.tab_stack.addWidget(page.onpage); page.tab_stack.addWidget(page.list_w)
    v.insertWidget(0, page.head_w)
    v.insertWidget(1, page.tab_stack, 1)
    page.tabs.currentChanged.connect(lambda i: switch(page, i))
    page.tab_set = False
    page.show_in_list = lambda t: show_in_list(page, t)
    page.show_on_page = lambda t: show_on_page(page, t)
    from . import acrkeys as AK
    AK.install(page)                                      # 4.281.0: no key until one is set in Settings


def switch(page, i):
    if getattr(page, "one_view", False) and i == 1:       # 4.212.0 (AM3): Decide is one view, the list beside the page
        i = 0
    from . import acrmargin as MG
    MG.gutter(page.onpage, i == 0 and not getattr(page, "tool", False))      # 4.56.0: the card's margin on On the page only
    page.tab_stack.setCurrentIndex(i)
    page.bars.setCurrentIndex(i)
    from . import acrfast as AF
    AF.flush(page)                                        # 4.30.3: what was decided is written before another tab reads it
    if i != 0 and getattr(page, "list_stale", False):
        page.fill()                                       # the list was left unbuilt while On the page was showing
    if i == 0:
        page.onpage.follow()                              # 4.26.1: the document open in Shred
        page.onpage.fill()
    elif i == 2 and getattr(page, "every", None) is not None:
        page.every.refresh()
    diag.activity("acronym_tab", n=i)
    return i


def after_fill(page):
    """After the list is filled: the tabs show once there is anything; the first time, the tab to start on."""
    s = page.session
    has = bool(s and s.results) or page.worker is not None or bool(getattr(getattr(page, "every", None), "terms", None))
    page.head_w.setVisible(has)
    page.tab_stack.setVisible(has)
    if getattr(page, "tool", False):
        return None
    if s is not None and s.results and not page.tab_set:
        page.tab_set = True
        left = AG.totals(__import__("acrdoubt").adjust_pages(s, AG.pages(s.results)))["to_decide"] or getattr(page, "one_view", False)
        if page.tabs.currentIndex() != (0 if left else 1):
            page.tabs.setCurrentIndex(0 if left else 1)      # switch() fills the page
            return page.tabs.currentIndex()
    if page.tabs.currentIndex() == 0 and has:
        page.onpage.follow()
        page.onpage.fill()
    return page.tabs.currentIndex()


def fold_list(w):
    """4.6.0 (claude/stationkeeper-documents-changes-plan-4.6.md, step 7): the Acro List's table (every term in the effort's
    list, imported ones too, and the lists to submit) is Acros & Abs' third tab, Every term; the Acro List page leaves
    the menu. Its own bar comes with it. go("acrlist") and go("lists") open the tab."""
    page, lp = w.acronym_page, w.acrlist_page
    if getattr(page, "tool", False) or getattr(page, "every", None) is not None:
        return False
    w.stack.removeWidget(lp)
    lp.setObjectName("")
    if lp.layout() is not None:
        lp.layout().setContentsMargins(0, 0, 0, 0)
    page.every = lp
    page.tabs.addTab(EVERY)
    page.tab_stack.addWidget(lp)
    page.bars.addWidget(QWidget())                        # its bar is inside the table's own page
    w.acrlist_folded = True
    return True


def show_every(page):
    """Open Every term (the whole list)."""
    if getattr(page, "every", None) is None:
        return False
    page.tab_set = True
    page.head_w.setVisible(True); page.tab_stack.setVisible(True)
    if page.tabs.currentIndex() != 2:
        page.tabs.setCurrentIndex(2)
    else:
        switch(page, 2)
    return True


def tool(page):
    """Acronym Finder: no tabs; the list with the page beside it, as before."""
    page.list_only = False
    from . import acrmargin as MG
    MG.gutter(page.onpage, False)
    page.tabs.setVisible(False)
    page.tabs.setCurrentIndex(1)
    page.tab_stack.setCurrentIndex(1); page.bars.setCurrentIndex(1)
    page.mid.setVisible(True)
    from .acrlayout import DOUBT, KEEP_COLS
    page.show_box.removeItem(page.show_box.findData(DOUBT))     # 4.350.0: a place is held only in an effort
    for c in range(page.table.columnCount()):
        page.table.setColumnHidden(c, c not in KEEP_COLS)
    if getattr(page, "split", None) is not None:
        page.split.setSizes([300, 1200])


def show_in_list(page, t):
    if getattr(page, "one_view", False):                  # 4.212.0 (AM3): the list is beside the page
        page.f_search.clear(); page.f_status.setCurrentIndex(0); page.fill()
        return page.select(t)
    page.tabs.setCurrentIndex(1)
    page.f_search.clear()
    page.f_status.setCurrentIndex(0)
    page.f_pics.setChecked(False)
    page.fill()
    return page.select(t)


def show_on_page(page, t):
    page.tabs.setCurrentIndex(0)
    return page.onpage.show_term(t)


def show_place(page, loc):
    page.tabs.setCurrentIndex(0)
    return page.onpage.go(AG.place_of(loc))


def _show_not(page):
    return page.onpage.set_show_not(page.show_not_act.isChecked())
