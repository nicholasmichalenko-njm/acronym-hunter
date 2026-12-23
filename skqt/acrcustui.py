"""The customer's acronym lists for the open effort: the Customer's lists... dialog of the Acronyms page (2.67.0; moved
out of skqt/acronympage.py in 4.183.0). A list is kept with the effort and, from 4.183.0 (ER3), is a tab of the
effort's workbook whose name starts "Customer list": adding a list here writes its tab once; removing one takes its
tab out; a list whose tab was taken out in Excel is held, and stays in use, until it is removed here or its tab is
put back (effortbookacr). Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QVBoxLayout

import app_gui as A
import diag
from . import design as D


def client_lists(self, add_paths=None, paste=None, remove=None, run=True, offers=None):
    """The customer's acronym lists for this effort. add_paths, paste (name, text), remove (index) act at once (tests).
    offers (4.312.0, G4): documents custlistoffer found, taken with one click; a newer version takes the older one's place."""
    import datetime as DT
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QInputDialog, QListWidget
    s = self.session
    if s is None:
        return None
    lists = list(s.client_lists)

    def stamp():
        return DT.datetime.now().strftime("%Y-%m-%d %H:%M")

    def save(note):
        s.set_client_lists(lists)
        s.ws.set("client_lists", lists)
        diag.activity("client_lists_changed", n=len(lists))
        __import__("skqt.acrlate", fromlist=["x"]).apply(self, note)      # 4.167.4 (SF3): applies at once

    def add_files(paths):
        got = []
        for p in paths:
            try:
                rows = A.parse_client_list(p)
            except Exception:
                A.log_error("Client list could not be read", ext=os.path.splitext(p)[1].lower())
                rows = []
            if rows:
                lists.append({"name": os.path.basename(p), "rows": [list(r) for r in rows], "added": stamp()})
                got.append(f"{os.path.basename(p)} ({len(rows)})")
        if got:
            save("Added: " + ", ".join(got))
        else:
            self.host.status("No acronym and definition pairs were found. Lists work best as two columns: acronym, definition.")
        return got

    def take(offers):
        got, none = [], []
        for o in offers:
            try:
                rows = A.parse_client_list(o["path"])
            except Exception:  # noqa: BLE001
                A.log_error("Client list could not be read", ext=os.path.splitext(o["path"])[1].lower())
                rows = []
            if not rows:
                none.append(o["name"])
                continue
            name = os.path.basename(o["path"])
            old = next((x for x in lists if o["instead"] and x.get("name") == o["instead"]), None)
            if old is not None:
                lists.remove(old)
                __import__("effortbookacr").removed(s.ws, old)
            lists.append({"name": name, "rows": [list(r) for r in rows], "added": stamp(), "version": o["version"]})
            got.append(f"{name} ({len(rows)})")
        if got:
            save("Added: " + ", ".join(got))
        if none:
            self.host.status("No acronyms with meanings were found in " + ", ".join(none) + ".")
        return got

    def add_text(name, text):
        rows = A.parse_client_text(text)
        if rows:
            lists.append({"name": name or f"Pasted list {stamp()}", "rows": rows, "added": stamp()})
            save(f"Added: {lists[-1]['name']} ({len(rows)})")
        return rows
    if offers is not None:
        return take(offers)
    if add_paths is not None:
        return add_files(add_paths)
    if paste is not None:
        return add_text(*paste)
    def dropped(gone):                                   # 4.183.0 (ER3): its tab leaves the effort's workbook with it
        __import__("effortbookacr").removed(s.ws, gone)
        save(f"Removed {gone['name']}")
        return gone
    if remove is not None:
        return dropped(lists.pop(remove))
    dlg = QDialog(self); dlg.setWindowTitle("Customer's lists"); dlg.setMinimumSize(680, 460)
    v = QVBoxLayout(dlg)
    v.addWidget(D.label("Acronym lists from the customer (an RFP's acronym list, for example). Their terms are found in your documents "
                        "even when the database does not hold them, and the customer's definition comes first. Kept with this effort.", "muted"))
    lw = QListWidget(); v.addWidget(lw, 1)

    def fill():
        lw.clear()
        for x in lists:
            held = "   Its tab was taken out of the effort's workbook" if x.get("held") else ""
            lw.addItem(f"{x['name']}   ({len(x['rows'])} acronyms, added {x.get('added', '')}){held}")
    fill()
    row = QHBoxLayout()

    def do_add():
        exts = " ".join("*" + e for e in sorted(A.CLIENT_IMAGE_EXTS))
        paths, _ = QFileDialog.getOpenFileNames(dlg, "Add customer acronym lists", "",
                                                f"Acronym lists (*.csv *.tsv *.txt *.xlsx *.docx *.pdf);;Pictures of a list ({exts})")
        if paths:
            add_files(paths); fill()

    def do_paste():
        text, ok = QInputDialog.getMultiLineText(dlg, "Paste or type the customer's terms",
                                                 "One per line: ACR - definition, ACR: definition, or rows copied from Excel or Word:")
        if ok and text.strip():
            add_text("", text); fill()

    def do_view():
        i = lw.currentRow()
        if i >= 0:
            QInputDialog.getMultiLineText(dlg, lists[i]["name"], "Terms:", "\n".join(f"{t}\t{d}" for t, d in lists[i]["rows"]))

    def do_remove():
        i = lw.currentRow()
        if i >= 0:
            dropped(lists.pop(i)); fill()

    def do_back():
        i = lw.currentRow()
        if i >= 0 and lists[i].get("held"):
            lists[i] = __import__("effortbookacr").put_back(s.ws, lists[i])
            s.ws.set("client_lists", lists); s.client_lists = lists; fill()
    for text, kind, fn in (("Add list...", "primary", do_add), ("Paste or type...", None, do_paste), ("View terms", None, do_view),
                           ("Put its tab back", None, do_back), ("Remove", "danger", do_remove)):
        row.addWidget(D.button(text, kind, fn))
    row.addStretch(1)
    v.addLayout(row)
    bb = QDialogButtonBox(QDialogButtonBox.Close); bb.rejected.connect(dlg.reject); v.addWidget(bb)
    if run:
        dlg.exec()
    return dlg
