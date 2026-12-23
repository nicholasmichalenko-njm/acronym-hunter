"""Settings > Roles > Each role's tools (4.283.0, PR-A; claude/stationkeeper-roles-direction.md): pick a role and tick
the menu entries it opens. The version ships each role's defaults; what the team changes is kept in the Global
Standards folder (roleaccess.ROLES_FILE), so a save reaches every PC that reads it. Add role... makes a role of the
team's own. Admin opens every tool and has no ticks. Tools a role does not open stay in the menu, greyed, and say who
they are for (each person can hide them)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QGridLayout, QInputDialog, QMessageBox

import diag
import roleaccess as RA
from . import design as D

# the rows: a menu entry (or the standards pages, or the Training Library, on Settings) and its name on the card
ROWS = (("home", "Overview (its first tab always opens)"), ("library", "Documents"), ("assign", "Shred"),
        ("acronyms", "Acronyms"), ("techedit", "Technical Editing"), ("graphicsreview", "Graphics Review"),
        ("drafts", "Drafts"), ("redline", "Redlining"), ("deliverables", "Submit"), ("standards", "Standards pages"),
        ("training", "Training library (Settings)"))


def pages_of(row):
    """The pages one row turns on or off: every page in the menu that lights that entry (and is not always open)."""
    from .menudef import RAIL_OF, STANDARDS
    out = []
    for k in RA.MENU:
        if k in RA.ALWAYS:
            continue
        e = RAIL_OF.get(k, k)
        if (row == "standards" and e in STANDARDS) or e == row:
            out.append(k)
    return out


class RoleToolsCard(D.Card):
    def __init__(self, host):
        super().__init__("Each role's tools", "Tick what each role opens. This version comes with a list for every role; "
                         "what you change is saved in the Global Standards folder, so every PC that reads it gets it at "
                         "once. Tools a role does not open stay in the menu, greyed.",
                         actions=[D.button("Add role...", None, lambda: self.add_role()),
                                  D.button("Remove role", "ghost", lambda: self.remove_role()),
                                  D.button("Back to this version's list", "ghost", lambda: self.reset())])
        self.host = host
        self.add_btn, self.remove_btn, self.reset_btn = self.actions_row_buttons()
        self.role = QComboBox(); self.role.setAccessibleName("Role")
        self.role.currentTextChanged.connect(lambda _t: self.fill_ticks())
        self.add(self.role)
        grid = QGridLayout(); grid.setHorizontalSpacing(D.SPACE["l"]); self.body.addLayout(grid)
        self.ticks = {}
        for i, (key, name) in enumerate(ROWS):
            cb = QCheckBox(name); cb.setTristate(False)
            cb.clicked.connect(lambda on, k=key: self.tick(k, on))
            grid.addWidget(cb, i // 2, i % 2)
            self.ticks[key] = cb
        self.note = self.add(D.label("", "muted")); self.note.setWordWrap(True)

    def actions_row_buttons(self):
        from PySide6.QtWidgets import QPushButton
        found = {b.text(): b for b in self.findChildren(QPushButton)}
        return found.get("Add role..."), found.get("Remove role"), found.get("Back to this version's list")

    # ---------------------------------------------------------------- filling
    def fill(self):
        RA.apply(self.host.config_dir)
        cur = self.role.currentText() or self.host.profile()[0]
        self.role.blockSignals(True)
        self.role.clear(); self.role.addItems(list(RA.profiles()))
        self.role.setCurrentText(cur if cur in RA.profiles() else RA.PM)
        self.role.blockSignals(False)
        self.fill_ticks()

    def editable(self):
        """Whether the lists can be changed here now (4.284.0, PR-B: not while the admin's lock holds)."""
        import rolelock as RL
        return not RL.held(self.host.config_dir)

    def fill_ticks(self):
        prof = self.role.currentText()
        if not prof:
            return
        tools = RA.tools_of(prof) or set()
        every = prof in RA.EVERY_TOOL
        can = self.editable()
        for key, cb in self.ticks.items():
            pages = pages_of(key)
            on = sum(1 for p in pages if p in tools)
            cb.setTristate(0 < on < len(pages))
            cb.setCheckState(Qt.Checked if every or (pages and on == len(pages)) else
                             Qt.PartiallyChecked if on else Qt.Unchecked)
            cb.setEnabled(can and not every and bool(pages))
            if 0 < on < len(pages):
                cb.setToolTip("Some of its pages: " + ", ".join(p for p in pages if p in tools))
            else:
                cb.setToolTip("")
        if self.add_btn:
            self.add_btn.setEnabled(can)
        if self.remove_btn:
            self.remove_btn.setEnabled(can and RA.is_added(prof))
        if self.reset_btn:
            self.reset_btn.setEnabled(can and not RA.is_added(prof) and RA.changed(prof))
        if every:
            self.note.setText(f"{prof} opens every tool; there is nothing to tick.")
        elif RA.is_added(prof):
            self.note.setText(f"{prof} is a role your team added.")
        elif RA.changed(prof):
            self.note.setText(f"Your team has changed {prof}'s list. Back to this version's list undoes that.")
        else:
            self.note.setText(f"{prof} has this version's list.")
        if not can:
            self.note.setText(self.note.text() + " Kept in place by the admin: Admin unlock... below to change it.")

    # ---------------------------------------------------------------- changes
    def tick(self, key, on):
        """A row ticked or cleared: all its pages on or off for the role picked (a part-ticked row turns all on)."""
        prof = self.role.currentText()
        if not self.editable() or prof in RA.EVERY_TOOL:
            return self.fill_ticks()
        tools = set(RA.tools_of(prof) or ())
        pages = set(pages_of(key))
        tools = tools | pages if on else tools - pages
        RA.set_tools(self.host.config_dir, prof, tools)
        diag.activity("qt_role_tools_set")
        self.fill_ticks()
        self.host.refresh_access()
        return RA.tools_of(prof)

    def add_role(self, name=None, like=None):
        if not self.editable():
            return None
        if name is None:
            name, ok = QInputDialog.getText(self, "Add role", "The new role's name:")
            if not ok:
                return None
        try:
            made = RA.add_role(self.host.config_dir, name, like if like is not None else RA.AUTHOR)
        except ValueError as e:
            self.host.status(str(e))
            return None
        diag.activity("qt_role_added")
        self.fill(); self.role.setCurrentText(made)
        self.host.toast(f"{made} added, starting with the Author's tools")
        return made

    def remove_role(self, answer=None):
        prof = self.role.currentText()
        if not self.editable() or not RA.is_added(prof):
            return False
        if answer is None:
            answer = QMessageBox.question(self, "Remove role", f"Remove the role {prof}? People who have it get the "
                                          "Proposal Manager's tools (every tool) until their role is changed.") == QMessageBox.Yes
        if not answer:
            return False
        RA.remove_role(self.host.config_dir, prof)
        diag.activity("qt_role_removed")
        self.role.setCurrentText(RA.PM); self.fill()
        self.host.refresh_access()
        return True

    def reset(self):
        prof = self.role.currentText()
        if not self.editable() or RA.is_added(prof):
            return None
        RA.reset(self.host.config_dir, prof)
        self.fill_ticks()
        self.host.refresh_access()
        return RA.tools_of(prof)
