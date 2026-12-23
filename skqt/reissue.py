"""Documents: Cancelled and re-issued (4.87.0; the document intake direction, section 2; open items 44 j and 45 a).

Right-click a package's group line on Documents: Cancelled and re-issued... asks one thing, in one small window: the
package it was re-issued as (a name, and its own solicitation number). For the Solicitation, a tick (on) makes that number
the effort's solicitation number, the one value on Customer information and Effort Settings. Mark it cancelled keeps the
package's documents, marked cancelled, and they stop building the matrix (docreissue.py). On a cancelled package's line
the same right-click says Not cancelled, which undoes it. Shown in an effort only. Rules only; nothing leaves the PC."""
from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QVBoxLayout

import diag
import docpackages as DP
import docreissue as DR
from . import design as D


class ReissueDialog(QDialog):
    def __init__(self, page, part):
        super().__init__(page)
        self.page, self.part = page, part
        lib = page.lib
        n = sum(1 for d in DR.docs_of(lib, part) if not d.get("withdrawn"))
        self.setWindowTitle("Cancelled and re-issued")
        self.setMinimumWidth(460)
        v = QVBoxLayout(self)
        v.addWidget(D.label(f"The customer cancelled {part} and issued it again. Its {n} document" + ("" if n == 1 else "s")
                            + " stay in Documents, marked cancelled, and stop building the matrix."))
        f = QFormLayout()
        self.name = QLineEdit(DR.suggest_name(lib, part))
        self.name.setToolTip("The package the new files will be Part of in Add documents")
        f.addRow("Re-issued as", self.name)
        self.number = QLineEdit()
        self.number.setPlaceholderText("Its solicitation number, if it has one")
        self.number.setToolTip("Left out of the files' names when they are matched")
        f.addRow("Solicitation number", self.number)
        v.addLayout(f)
        self.use = QCheckBox("Make it the effort's solicitation number")
        self.use.setChecked(True)
        self.use.setToolTip("The one value in the customer profile and on Effort Settings")
        self.use.setVisible(DR.origin(lib, part) == DP.PACKAGES[0] and page.effort_rec() is not None)
        v.addWidget(self.use)
        self.why = D.label("", "muted")
        v.addWidget(self.why)
        bb = QDialogButtonBox()
        self.ok = bb.addButton("Mark it cancelled", QDialogButtonBox.AcceptRole)
        bb.addButton("Not now", QDialogButtonBox.RejectRole)
        self.ok.setDefault(True)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.name.textChanged.connect(self._check)
        self.number.textChanged.connect(self._check)
        self._check()

    def _check(self):
        name = " ".join(self.name.text().split())
        free = DR.name_free(self.page.lib, name)
        self.ok.setEnabled(free)
        self.why.setText("" if free else ("Name the package it was re-issued as." if not name else f"{name} is already a package: give the re-issue a name of its own."))
        self.use.setEnabled(bool(self.number.text().strip()))

    def values(self):
        return " ".join(self.name.text().split()), " ".join(self.number.text().split()), self.use.isVisible() and self.use.isEnabled() and self.use.isChecked()


def _number_now(page):
    try:
        from . import sharedfacts as SF
        return SF.fact(page.host, "Solicitation number").get("value", "") or ""
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return ""


def cancel(page, part, name=None, number="", use=True):
    """Mark the package. name None: ask in the window. Returns how many documents were marked, or None."""
    lib = page.lib
    if lib is None:
        return None
    if name is None:
        dlg = ReissueDialog(page, part)
        page._reissue = dlg
        if dlg.exec() != QDialog.Accepted:
            return None
        name, number, use = dlg.values()
    else:
        use = use and DR.origin(lib, part) == DP.PACKAGES[0] and bool(number)
    was = _number_now(page) if use else ""
    n = DR.cancel(lib, page.effort_rec(), part, name, number, number_was=was or "")
    if n is None:
        page.host.status(f"{name} is already a package: give the re-issue a name of its own.")
        return None
    if use and number:
        try:
            from . import sharedfacts as SF
            SF.set_fact(page.host, "Solicitation number", number, "typed", replace=True)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    diag.activity("documents_package_cancelled", n=n)
    page.fill()
    page.host.toast(f"{part} cancelled: Add documents now offers {name}")
    return n


def uncancel(page, part):
    lib = page.lib
    m = DR.uncancel(lib, page.effort_rec(), part) if lib is not None else None
    if m is None:
        return False
    if m.get("number") and m.get("number_was") and _number_now(page) == m["number"]:
        try:
            from . import sharedfacts as SF
            SF.set_fact(page.host, "Solicitation number", m["number_was"], "typed", replace=True)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    diag.activity("documents_package_uncancelled", n=1)
    page.fill()
    page.host.toast(f"{part} is not cancelled")
    return True


def group_menu(page, key, at=None, run=True):
    """The right-click on a group line: Cancelled and re-issued..., or Not cancelled on a cancelled package. None for
    Internal, in a program, or with nothing to offer."""
    from PySide6.QtWidgets import QMenu
    lib = page.lib
    part = DR.part_of_group(lib, key) if lib is not None else ""
    if not part or page.effort_rec() is None:
        return None
    m = QMenu(page)
    if DR.is_cancelled(lib, part):
        m.addAction("Not cancelled", lambda: uncancel(page, part))
    else:
        m.addAction("Cancelled and re-issued...", lambda: cancel(page, part))
    page._menu = m
    if run and at is not None:
        m.exec(at)
    return m
