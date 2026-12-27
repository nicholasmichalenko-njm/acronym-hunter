"""What a Quick Part's row does (QP-3, open item 269; his words 2026-12-23: "allowing me to update their appearance or
rename them"): Rename, where it sits in Word, Edit in Word and Save Back, on the row itself.

Edit in Word opens the part as built, on its own, from a working copy kept in the settings folder until it is saved back
or let go, so an edit can be picked up another day. Save Back keeps what was saved in Word as the latest version, in
every set that uses the part; the version before stays in Versions.... Nothing leaves the PC."""
import os, shutil

from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QInputDialog, QVBoxLayout, QWidget

import diag
import parthistory as PH
import partvariant as PV
import wordedit as WE
from . import design as D

FOLDER = "Parts in Word"
MENUS = (("docParts", "Quick Parts"), ("tbls", "Tables"), ("hdrs", "Headers"), ("ftrs", "Footers"), ("coverPg", "Cover Pages"),
         ("txtBox", "Text Boxes"), ("pgNum", "Page Numbers"))
WHERE = {"docParts": "Insert > Quick Parts", "tbls": "Insert > Table > Quick Tables", "hdrs": "Insert > Header", "ftrs": "Insert > Footer",
         "coverPg": "Insert > Cover Page", "txtBox": "Insert > Text Box", "pgNum": "Insert > Page Number"}


def menu_name(gallery):
    return dict(MENUS).get(gallery or "docParts") or __import__("prodquickparts").gallery_name(gallery)


def place_words(lib, it):
    cat, gal = lib.menu_of(it)
    return f"{menu_name(gal)}, {cat or 'no category'}"


# ------------------------------------------------------------------ the copy being edited
def _folder(page, iid):
    return os.path.join(page.cfg(), FOLDER, iid)


def editing(page, iid):
    """The working copy open for this part, or ''."""
    d = _folder(page, iid)
    names = [n for n in sorted(os.listdir(d)) if n.lower().endswith(".docx") and not n.startswith("~$")] if os.path.isdir(d) else []
    return os.path.join(d, names[0]) if names else ""


def let_go(page, iid):
    shutil.rmtree(_folder(page, iid), ignore_errors=True)


# ------------------------------------------------------------------ on the row
def strip(page, iid):
    """The row's buttons: what you do to the part, and under them where it is in Word."""
    it = page.lib.get(iid)
    pid = "q:" + iid
    busy = bool(editing(page, iid))
    w = QWidget(); w.setObjectName("partRow")
    v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0)
    do = [("Rename", lambda: rename(page, pid), "Its name here and in Word"),
          ("Edit in Word", lambda: edit(page, pid), "Opens the copy you are editing" if busy else "Opens it on its own in Word")]
    if busy:
        do.append(("Save Back", lambda: save_back(page, pid), "Keeps what you saved in Word as the latest version"))
    where = [("Word menu: " + place_words(page.lib, it), lambda: word_menu(page, pid),
              f"Where authors find it in Word: {WHERE.get(page.lib.menu_of(it)[1] or 'docParts', 'its own menu')}. Click to change it")]
    for line in (do, where):
        h = QHBoxLayout(); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["l"])
        for text, fn, tip in line:
            b = D.button(text, "ghost", fn, tip); b.setStyleSheet("QPushButton{padding:2px 0;border:none;text-align:left}")
            h.addWidget(b)
        h.addStretch(1)
        v.addLayout(h)
    return w


def _pick(page, pid):
    page.cur = pid
    page.fill_rows(); page.select(pid)


def rename(page, pid, name=None):
    """The part's name, here and in Word, for every version of it."""
    it = page.lib.get(pid[2:])
    old = page.lib.base_of(it)
    if name is None:
        name, ok = QInputDialog.getText(page, "Rename the Quick Part", "Its name, here and in Word:", text=old)
        if not ok:
            return False
    name = " ".join(str(name).split())
    if not name or name == old:
        return False
    if page.lib.name_taken(it["id"], name):
        page.host.status(f"Another Quick Part is named {name}. Pick another name.")
        return False
    ok = page.lib.rename(it["id"], name)
    diag.activity("part_renamed")
    _pick(page, pid)
    page.host.toast(f"{old} is now {page.lib.base_of(page.lib.get(it['id']))}. Templates made from now on have the new name.")
    return ok


def word_menu(page, pid, category=None, gallery=None, run=True):
    """Which of Word's menus lists the part and under which category. category, gallery: the answer (tests)."""
    import libcats as LC
    it = page.lib.get(pid[2:])
    cat, gal = page.lib.menu_of(it)
    if category is None and gallery is None:
        d = QDialog(page); d.setWindowTitle(f"Where {page.lib.base_of(it)} is in Word")
        f = QFormLayout(d)
        g = QComboBox()
        for k, t in MENUS:
            g.addItem(f"{t}  ({WHERE[k]})", k)
        if gal and g.findData(gal) < 0:                 # a menu its file gives that is not among these stays a choice
            g.addItem(menu_name(gal), gal)
        g.setCurrentIndex(max(0, g.findData(gal or "docParts")))
        c = QComboBox(); c.setEditable(True)
        c.addItems([x for x, _t in LC.categories(page.lib, "quickparts") if x != LC.NO_CATEGORY]); c.setCurrentText(cat)
        f.addRow("Menu", g); f.addRow("Category (pick or type)", c)
        b = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); b.accepted.connect(d.accept); b.rejected.connect(d.reject)
        f.addRow(b)
        page.menu_dialog = d
        if not run or d.exec() != QDialog.Accepted:
            return False
        category, gallery = c.currentText(), g.currentData()
    if not page.lib.set_menu(it["id"], category, gallery):
        return False
    diag.activity("part_word_menu")
    page.fill_tabs(); _pick(page, pid)
    page.host.toast(f"In Word: {place_words(page.lib, page.lib.get(it['id']))}. Templates made from now on have it there.")
    return True


def edit(page, pid, opener=None):
    """The part on its own in Word: the copy already being edited, else a new one. Returns its path."""
    it = page.lib.get(pid[2:])
    path = editing(page, it["id"])
    if not path:
        try:
            path = PV.export(page.lib, it, _folder(page, it["id"]))
        except OSError:
            diag.swallowed()
            path = None
        if not path:
            let_go(page, it["id"])
            page.host.status("This part's kept file could not be read, so there is nothing to open. Bring it in again.")
            return ""
    if opener is None and os.environ.get("AH_TEST"):
        opener = lambda _p: None
    if WE.open_in_word(path, opener):
        page.host.status("Open in Word. Change it, save it and close it, then press Save Back on its row.")
    else:
        page.host.status(f"Word could not be opened. Open this file in Word, change it and save it, then press Save Back: {path}")
    diag.activity("part_edit_in_word")
    _pick(page, pid)
    return path


SAID = {"same": "Nothing has been saved in Word yet. Save it there first, then press Save Back.",
        "empty": "The file saved in Word is empty, so the part stays as it was.",
        "missing": "The file could not be read. Save it and close it in Word, then press Save Back again."}


def save_back(page, pid):
    """What was saved in Word becomes the latest version of the part. Returns the new version, or None (and says why)."""
    it = page.lib.get(pid[2:])
    path = editing(page, it["id"])
    if not path:
        page.host.status("This part is not being edited in Word.")
        return None
    if any(os.path.exists(p) for p in WE.lock_names(path)):
        page.host.status("It is still open in Word. Save it and close it there, then press Save Back.")
        return None
    new, st = PV.bring_back(page.lib, it, path, "")
    if st in SAID and (new is None or new["id"] == it["id"]):
        page.host.status(SAID[st])
        return None
    PH.changed(page.lib, it, new, st)
    let_go(page, it["id"])
    diag.activity("part_saved_back")
    page.after_change(new, st, "from Word")
    return new


def drop(page, pid):
    """The copy being edited is let go; the part stays as it was."""
    let_go(page, pid[2:])
    _pick(page, pid)
    page.host.toast("The copy in Word was let go. The part is as it was.")


def draw(page, ids, fn=None):
    """Word draws these parts' pictures in the background."""
    from . import qpjobs

    def done(_pics):
        page.lib.fresh(); page.fill_rows()
    job = qpjobs.draw(page.cfg(), ids, after=done, fn=fn)
    page.host.status("Word is drawing the picture in the background." if job else qpjobs.why_not())
    return job
