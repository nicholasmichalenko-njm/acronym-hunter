"""The bar on every screen, made smaller (3.75.0, claude/stationkeeper-simplify-decisions-2026-11-06.md decision 5):
the title with its job sentence, Undo and Note stay; Find a sentence shows on the
screens that hold sentences; the effort is switched from the effort's card at the top of the menu (the effort box is
gone from the bar); Saved sits in the status line; the mode shows only until it is set."""
from PySide6.QtWidgets import QMenu

SENTENCES = {"assign", "structpass", "comppass", "delivpass", "subpass", "sort", "matrix", "evalcrit", "read", "library", "docs", "shredacc",
             "compare", "impact", "requirements"}


def simplify(w):
    # 4.27.2 (Nicholas's recording 07:05): the button opens the note (4.330.0: Add a Note); Undo is Ctrl+Z, with a line at
    # the foot and History (skqt/undoline). 4.103.0: Issue or idea is gone; Note this (Ctrl+Shift+F) takes its place
    __import__("skqt.undoline", fromlist=["x"]).install(w)
    w.effort_box.setVisible(False)
    w.statusBar().addPermanentWidget(w.saved)
    from . import datummark                                   # 4.47.0: a newer Global version, said on every page
    datummark.install(w)
    orig = w.show_mode_chip

    def show_mode_chip():
        orig()
        w.mode_chip.setVisible(not mode_set())
    w.show_mode_chip = show_mode_chip
    show_mode_chip()


def mode_set():
    try:
        import workmode as WM
        from .modes import mode
        return mode() in WM.NAMES
    except Exception:  # noqa: BLE001
        return True


def on_page(w, step):
    w.search.setVisible(step in SENTENCES)


def effort_menu(w):
    """The switcher at the top of the menu (3.96.0). 4.294.0 (PB-A; his card "Menu top and empty Overview", 2026-12-22):
    the Overview of what is open, both starts, the efforts under Efforts, the programs under Programs, then the list page
    and My Work."""
    from . import starteffort as SE
    from .programsview import new_program
    m = QMenu(w)
    now = w.effort_name if w.ws is not None else ""            # 4.375.0: a closed effort keeps its name
    if now:
        m.addAction("Overview", lambda: w.go("overview"))
    import unfiled as UF                                       # 4.27.2: Unfiled is a list under Quick tools, not an effort to switch to
    others = [w.effort_box.itemText(i) for i in range(w.effort_box.count())
              if w.effort_box.itemText(i) and w.effort_box.itemText(i) not in (now, UF.NAME)]
    progs = [n for n in others if (w.efforts.get(n) or {}).get("program")]     # 4.50.0: the programs after the efforts
    m.addSeparator()
    m.addAction("Start an effort...", lambda: SE.start_dialog(w))         # 4.378.0 (D113): the window that takes files
    m.addAction("Start a program...", lambda: new_program(w))
    for head, group in (("Efforts", [n for n in others if n not in progs][:15]), ("Programs", progs[:15])):
        if group:
            m.addSeparator()
            m.addAction(head).setEnabled(False)                # a heading as a grey line: Windows shows no text on a section
        for name in group:
            m.addAction("Switch to " + name, lambda n=name: switch(w, n))
    m.addSeparator()
    m.addAction("Efforts and Programs", lambda: w.go("efforts"))
    import menufocus as MF
    from .modes import settings
    if "mywork" not in MF.hidden(settings()):                  # My Work is set aside for now
        m.addAction("My Work", lambda: w.go("mywork"))
    return m                                                   # 4.27.2: Quick tools is at the bottom of the menu


def switch(w, name):
    i = [w.effort_box.itemText(k) for k in range(w.effort_box.count())].index(name)
    w.effort_box.setCurrentIndex(i)
    w.effort_box.activated.emit(i)
