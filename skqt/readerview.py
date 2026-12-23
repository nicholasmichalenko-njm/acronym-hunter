"""Readers from the linked folder in the window (TR4, 4.163.0; readerfolder): Stationkeeper takes the newest sound
reader the administrator shared, when it opens and on the team library's tick (every two minutes), and says so in the
status line; Settings > The training team > Put back the reader returns to the one before. Nothing leaves the PC."""
import diag
from saydate import day as say_day


def _folder():
    import globalfolder as GF
    import readerfolder as RF
    return RF.where(GF.folder())


def check(w):
    """Take a newer reader from the linked folder, if there is one. Returns what was said ("" when nothing happened)."""
    try:
        import app_gui
        import readerfolder as RF
        man = RF.take(w.config_dir, _folder(), app_gui.install_knowledge_pack)
        if not man:
            return ""
        said = (f"The reader shared on {say_day(man.get('when', ''))} (version {man['version']}) is now in use. "
                "Settings > Put back the reader returns to the one before.")
        w.status(said)
        diag.activity("reader_taken_from_folder", n=man["version"])
        return said
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return ""


def put_back(page):
    """Settings: the reader and knowledge before the last change come back."""
    import app_gui
    what = app_gui.restore_last_knowledge_backup()
    if what:
        diag.activity("knowledge_undone")
    else:
        diag.activity("knowledge_undo_nothing")
    page.host.status(f"Put back the reader from {what}." if what else "There is no earlier reader to put back.")
    return what


def put_back_button(page):
    from . import design as D
    return D.button("Put back the reader", None, lambda: put_back(page), "The reader before the last Knowledge Pack or shared reader")
