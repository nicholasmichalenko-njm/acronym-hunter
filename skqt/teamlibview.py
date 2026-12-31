"""The team library in the window (4.7.0; teamlib): the tick on opening and every two minutes, what it found said in
the status line, the question for a column taken out of the workbook (asked once), and Settings > The team > Team
library: where the files are, Change..., Open the folder and Open the workbook. Nothing leaves the PC."""
import os

import diag
from . import design as D
from counted import s as _pl

INTERVAL_MS = 120000


def on():
    """The tests turn it on themselves (SK_TEAMLIB_TEST): most of them never look at the team library."""
    return not os.environ.get("AH_TEST") or bool(os.environ.get("SK_TEAMLIB_TEST"))


def install(w):
    from PySide6.QtCore import QTimer
    w.team_timer = QTimer(w, interval=INTERVAL_MS, timeout=lambda: tick(w))
    if on():
        w.team_timer.start()
        QTimer.singleShot(4000, lambda: tick(w))
        QTimer.singleShot(1500, lambda: __import__("skqt.globalview", fromlist=["x"]).at_open(w))   # 4.31.0: a newer version
        QTimer.singleShot(2500, lambda: __import__("skqt.readerview", fromlist=["x"]).check(w))     # TR4: a shared reader


def tick(w, ask=True):
    """Run the team library's tick and the open effort's; say what happened. Returns the said lines."""
    import teamlib as T
    said = []
    if __import__("skqt.offthread", fromlist=["x"]).busy(w):   # 4.375.0: a job under the cover reads the same sets; the next look
        return said
    try:
        try:                                            # 4.10.0: the suggestion rules' counts, before the workbook is written
            T.sync_scores(w.config_dir, w.ws)
        except Exception:  # noqa: BLE001
            diag.swallowed()
        res = T.tick_all(w.config_dir)                  # 4.32.0: the Global sets' workbooks, effort open or not
        said += res.get("said") or []
        if ask and res.get("question"):
            ask_removed(w, res["question"])
        # 4.354.1 (E21): its workbook changes the effort's set too, so it waits, as a capture does (macrotake), while the
        # Formatting page has changes not saved: that page's save would write over what was read
        if w.ws is not None and getattr(w, "effort_path", "") and not getattr(getattr(w, "prodstd_page", None), "dirty", False):
            r = T.effort_tick(w.ws, w.effort_path, w.effort_name)
            if isinstance(r, dict) and r.get("changed"):
                said.append(f"Read from this effort's formatting workbook: {len(r['changed'])} change{_pl(len(r['changed']))}.")
                try:
                    w.changed()
                    pg = w.stack.currentWidget()
                    if pg in (w.styles_page, w.prodstd_page):
                        pg.refresh()
                except Exception:  # noqa: BLE001
                    diag.swallowed()
            elif r == "waiting":
                __import__("skqt.booksend", fromlist=["x"]).wait(w)
                said.append("This effort's formatting workbook is open in Excel: your changes are written when it closes.")
            for pr in (r or {}).get("problems", []) if isinstance(r, dict) else []:
                said.append("This effort's formatting workbook: " + pr)
            if isinstance(r, dict):                     # 4.175.0: the cells that reading could not use
                said += __import__("bookguard").said(r.get("refused"), "This effort's formatting workbook")
            said += T.take_said()                       # 4.56.2: a workbook read first, rows changed in both places
    except Exception:  # noqa: BLE001
        diag.swallowed()
    try:                                                # 4.184.0 (ER4): said once, where the two folders are now
        import app_gui as _A
        said += (getattr(_A, "HOME", None) or {}).pop("said", None) or []
    except Exception:  # noqa: BLE001
        diag.swallowed()
    more = __import__("skqt.globalview", fromlist=["x"]).watch(w)      # 4.31.0: a newer Global Standards version is ready
    if more:
        said.append(more)
    more = __import__("skqt.readerview", fromlist=["x"]).check(w)      # TR4 (4.163.0): a reader shared in the linked folder
    if more:
        said.append(more)
    if said:
        w.status("  ".join(said))
    return said


def ask_removed(w, cols, run=True, answer=None):
    """A property column taken out of the workbook: take it off every row, or keep the values. Asked once."""
    import teamlib as T
    names = ", ".join(f"{k} ({s})" for s, k in cols[:6])
    if answer is None and run and not os.environ.get("AH_TEST"):
        from PySide6.QtWidgets import QMessageBox
        m = QMessageBox(w)
        m.setWindowTitle("A column was taken out of the workbook")
        m.setText(f"The Global Standards workbook no longer has: {names}.")
        m.setInformativeText("Take it off every row of the standard, or keep the values as they are (the column comes back "
                             "on the next write)? You are asked once.")
        drop = m.addButton("Take it off every row", QMessageBox.AcceptRole)
        m.addButton("Keep the values", QMessageBox.RejectRole)
        m.exec()
        answer = "drop" if m.clickedButton() is drop else "keep"
    if answer is None:
        return None
    T.answer_removed(w.config_dir, answer)
    diag.activity("team_book_column_answered")
    return answer


# ------------------------------------------------------------------ Settings > The team > Team library
def card(page):
    """The Settings card. Returns it."""
    from .flow import FlowLayout
    import teamlib as T
    c = D.Card("Global Standards folder", "The Global Standards as files: the values in one Excel workbook (Global "
               "Standards.xlsx) and the Word files beside it (covers, title pages, Quick Parts). Edit them in Excel and Word "
               "or here: the app reads what changed and writes what it changes. Point it at a SharePoint library synced "
               "to each PC so the team shares one.")
    page.tl_where = D.label("", "muted")
    c.body.addWidget(page.tl_where)
    row = FlowLayout(spacing=D.SPACE["s"]); c.body.addLayout(row)      # 4.378.0: a second line where there is no room
    row.addWidget(D.button("Change...", None, lambda: change(page), "Another folder, such as a synced SharePoint library"))
    row.addWidget(D.button("Read it now", None, lambda: read_now(page),
                           "Read what changed in the workbook and the files now, without waiting for the two-minute check"))
    row.addWidget(D.button("Open the folder", None, lambda: _open(T.folder(page.host.config_dir))))
    row.addWidget(D.button("Open the workbook", "primary", lambda: _open(T.book_path(page.host.config_dir)),
                           "Global Standards.xlsx in Excel"))
    row.addStretch(1)
    page.tl_card = c
    fill(page)
    return c


def read_now(page):
    """4.10.0: the two-minute check, now. Says what it read, or that nothing changed."""
    said = tick(page.host)
    if not said:
        page.host.status("The Global Standards folder has no changes since it was last read.")
    fill(page)
    return said


def fill(page):
    import teamlib as T
    try:
        st = T.state(page.host.config_dir)
        bits = [T.folder(page.host.config_dir)]
        if st.get("written"):
            bits.append(f"written {st['written']}")
        if st.get("read"):
            bits.append(f"read {st['read']}")
        if st.get("waiting"):
            bits.append("waiting for Excel to close it")
        page.tl_where.setText("  ·  ".join(bits))
    except Exception:  # noqa: BLE001
        diag.swallowed()


def change(page, path=None):
    """Point the team library at another folder (its files are written there on the next tick)."""
    import app_gui as A
    if path is None:
        from PySide6.QtWidgets import QFileDialog
        path = QFileDialog.getExistingDirectory(page, "The Global Standards folder", "")
        if not path:
            return None
    s = A.load_settings()
    s["team_library"] = path
    A.save_settings(s)
    import teamlib as T
    st = T.state(page.host.config_dir)
    st["book"] = None
    st["dirty"] = not os.path.isfile(os.path.join(path, T.BOOK))
    T._save_state(page.host.config_dir, st)
    fill(page)
    diag.activity("team_library_moved")
    return path


def _open(path):
    if os.environ.get("AH_TEST"):
        return path
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices
    if os.path.exists(path):
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))
    return path
