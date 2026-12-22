"""Graphics Review's editions (claude/stationkeeper-roles-direction.md; his words of 2026-12-21 17:33 MT: the separate
review app is "just the author edition ... it doesn't give them the option to change their type of user. All the
unique things that come with being a graphic designer should remain in the app version").

    full    both sides, roles picked in the window (GR1 as built; the tests' window)
    author  Graphics_Review_<ver>.zip (4.286.0, GI-B): everyone is an Author: no Edit roles, no People and roles, and
            Reviewing as never switches to a Designer. Upload, mark up, comment, thumbs-up and decide; no resolving a
            thread and no new version (grmodel refuses both for an Author)
    app     inside Stationkeeper (4.285.0, GI-A): the open effort only, the person at this PC, their role from
            Stationkeeper (Graphic designer, Production, Proposal Manager and Admin are the Designer side); Review Packs
            go out and come back into the open effort"""
import grmodel as M

DESIGNER, AUTHOR = "Designer", "Author"


def role_wanted(win):
    """The role the window holds the person to, or None (full: their pick)."""
    if win.edition == "author":
        return AUTHOR
    if win.edition == "app":
        return DESIGNER if win.designer else AUTHOR
    return None


def fix_role(win):
    """Hold the person at this PC to their edition's role in the open effort. True when it changed."""
    want = role_wanted(win)
    if want is None or M.role_of(win.st, win.me) == want and M.person(win.st, win.me):
        return False
    M.add_person(win.st, win.me)["role"] = want
    return True


def _drop(menu, *texts):
    for a in list(menu.actions()):
        if a.text() in texts or (a.menu() is not None and a.menu().title() in texts):
            menu.removeAction(a)


def apply(win):
    if win.edition == "full":
        return
    mb = win.menuBar()
    menus = {a.text(): a.menu() for a in mb.actions() if a.menu() is not None}
    _drop(menus["File"], "Edit roles...")
    _drop(menus["Edit"], "People and roles...")
    win.people_roles = lambda: None
    if win.edition == "author":
        fill = win._fill_people

        def people():                                     # no Designer to switch to, no People and roles
            fill()
            m = win.person_menu
            for a in list(m.actions()):
                name = a.text().rsplit("  (", 1)[0]
                if a.text() == "People and roles..." or (a.isCheckable() and M.role_of(win.st, name) == DESIGNER):
                    m.removeAction(a)
        win.person_menu.aboutToShow.disconnect()
        win.person_menu.aboutToShow.connect(people)
        switch = win.switch_person

        def switch_person(name):
            if M.role_of(win.st, name) == DESIGNER:
                win.statusBar().showMessage("Graphics Review here is for authors; a designer reviews in Stationkeeper.", 6000)
                return
            switch(name)
            if fix_role(win):
                win.save(); win.refresh()
        win.switch_person = switch_person
        return
    # app: the open effort and the person at this PC only
    win.effort_btn.hide()
    for lab in win.findChildren(type(win.saved)):
        if lab.objectName() == "title":
            lab.hide()
    win.person_btn.setMenu(None); win.person_btn.setEnabled(False)
    win.person_btn.setToolTip("You, in your role in Stationkeeper")
    _drop(menus["File"], "New effort...", "Switch effort", "Close", "Open an old review file...")
    _drop(menus["Edit"], "Rename effort...")
    view = menus["View"]
    for a in list(view.actions()):
        if a.menu() is not None:                          # View > Size is Stationkeeper's own (Settings)
            view.removeAction(a)
    import_pack = win.store.import_pack
    win.store.import_pack = lambda path, into=None: import_pack(path, into=win.eid)
