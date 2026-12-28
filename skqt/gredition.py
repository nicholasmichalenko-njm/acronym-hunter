"""Graphics Review's editions (claude/stationkeeper-roles-direction.md; his words of 2026-12-21 17:33 MT: the separate
review app is "just the author edition ... it doesn't give them the option to change their type of user. All the
unique things that come with being a graphic designer should remain in the app version").

    full    both sides, roles picked in the window (GR1 as built; the tests' window)
    author  Graphics_Review_Authors_<ver>.zip (4.286.0, GI-B): everyone is an Author: no Edit roles, no People and roles, and
            Reviewing as never switches to a Designer. Upload, mark up, comment, thumbs-up and decide; no resolving a
            thread and no new version (grmodel refuses both for an Author)
    app     inside Stationkeeper (4.285.0, GI-A): the open effort only, the person at this PC, their role from
            Stationkeeper (Graphic designer, Production, Proposal Manager and Admin are the Designer side); Review Packs
            go out and come back into the open effort"""
import json

import grjoin as J
import grmodel as M
import grstore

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


HELP_AUTHOR = """<h3>How Graphics Review works</h3>
<ol>
<li><b>Open the Review Pack</b> you were sent: File &gt; Open a Review Pack, or drop it on the window. Or pick an
effort at the top left, or make one: File &gt; New effort.</li>
<li><b>Upload pictures</b> with the plus beside FILES, or drop them on the window.</li>
<li><b>Mark up</b>: pick a tool above the picture and draw. Drag a mark's edge to move it; hover for its trash can.</li>
<li><b>Talk it through</b>: every mark has a thread in Comments. Post replies; press the thumbs-up to say you saw one.</li>
<li><b>Decide</b> with the three buttons above the picture. After that you can still reply to comments. To mark it up
again, use Undo Decision in the file's three-dot menu.</li>
<li><b>Check the last round</b>: your comments still open on an earlier version show on the newest one. Press Fixed or
Not Fixed. Above the picture, the version before, Slide and What Changed compare the two; the outlines are a guide only.</li>
<li><b>Send it back</b>: Send Review, at the top right, saves your Review Pack in a folder you pick once, such as one you
share with the designer. Its arrow changes the folder. The designer resolves threads and uploads new versions in
Stationkeeper; open their next pack to see them.</li>
</ol>"""
HELP_APP = """<h3>How Graphics Review works</h3>
<ol>
<li>This is the open effort's review. You review under your name in Stationkeeper.</li>
<li><b>Upload pictures</b> with the plus beside FILES, or drop them here.</li>
<li><b>Mark up</b>: pick a tool above the picture and draw. Every mark has a thread in Comments.</li>
<li><b>Designers</b> (Graphic designer, Production, the proposal manager, Admin) resolve a thread from its menu and
upload a new version on the file's card. Earlier versions are locked.</li>
<li><b>Check the last round</b>: comments still open on an earlier version show on the newest one. Whoever
opened a comment, or a designer, presses Fixed or Not Fixed. Above the picture, the version before, Slide and What Changed compare the two; the outlines are a guide only.</li>
<li><b>Decide</b> with the three buttons above the picture; your decision closes the picture for you only.</li>
<li><b>Reviewers</b>: Send Review, at the top right, saves the Review Pack for them in a folder you pick once, such as one
you share. Its arrow changes the folder; File &gt; Open a Review Pack brings
what they send back into this effort.</li>
</ol>"""


def _help(win, text):
    from . import grdialogs as GD
    for a in win.menuBar().actions():
        if a.text() == "Help" and a.menu() is not None:
            first = a.menu().actions()[0]
            first.triggered.disconnect()
            first.triggered.connect(lambda _=False: GD.show_help(win, text, "How Graphics Review works"))
    win.help_text = text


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
        _help(win, HELP_AUTHOR)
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
    _help(win, HELP_APP)
    import_pack = win.store.import_pack

    def into_open(path, into=None):
        """A pack goes into the open effort; one from another effort is merged only when the person says so (review)."""
        pid, pname = win.store.pack_effort(path)
        here = win.st["effort"]["name"]
        if pid and pid != win.eid and pname.casefold() != here.casefold():
            from . import grdialogs as D
            if D.ask(win, "Open a Review Pack", "This Review Pack is from the effort %s, not %s. Merge its pictures, "
                     "marks and comments into %s?" % (pname or "with no name", here, here),
                     ["Merge into " + here, "Cancel"]) is None:
                raise grstore.NotAPack("it is from the effort %s, so it was left out" % (pname or "with no name"))
        return import_pack(path, into=win.eid)
    win.store.import_pack = into_open
    shared(win.store, win.me)


def shared(store, me=None):
    """The effort's folder is shared by every PC that opens the effort (review): before each save, what another PC
    saved since this one last read or wrote is folded in, as a Review Pack's would be; an unreadable file is never
    saved over. store.folded: (what came in, the state it came from), for the window to tell (4.323.0)."""
    load, save, last = store.load, store.save, {}

    def mark(st):
        return json.dumps(st, sort_keys=True, ensure_ascii=False) if st is not None else None

    def load_noting(eid):
        st = load(eid)
        try:
            last[eid] = mark(store.read_saved(eid))
        except OSError:                                   # unreadable: save_merged refuses to write over it
            last[eid] = None
        return st

    def save_merged(eid, st):
        disk = store.read_saved(eid)
        if disk is not None and mark(disk) != last.get(eid):
            before = M.clone(st)
            J.merge(st, disk, sender="", me=me)
            store.folded = (J.news(before, st, disk), disk)
        save(eid, st)
        last[eid] = mark(store.read_saved(eid))
    store.load, store.save = load_noting, save_merged
