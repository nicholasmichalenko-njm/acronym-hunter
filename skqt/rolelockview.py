"""Settings > Roles > Admin lock (4.284.0, PR-B; rolelock.py): set a password that keeps each role's tools, the admin
names and the lock itself greyed on every PC that reads the Global Standards folder, until an admin unlocks. In the
app's words the lists are "kept in place by the admin", never "secure"."""
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QMessageBox, QVBoxLayout

import diag
import rolelock as RL
from . import design as D

WHY = ("It keeps the roles' lists in place; it is not security. Anyone who can edit the shared folder, or who downloads "
       "the full app, can get round it. Forgot the password? Remove the file Stationkeeper roles lock.json from the "
       "Global Standards folder and set a new one.")


class AskDialog(QDialog):
    """Admin names and a password (set or change), or a name and the password (unlock)."""

    def __init__(self, parent, title, setting, admins=""):
        super().__init__(parent)
        self.setWindowTitle(title)
        v = QVBoxLayout(self)
        f = QFormLayout(); v.addLayout(f)
        self.who = QLineEdit(admins); self.pw = QLineEdit(); self.pw.setEchoMode(QLineEdit.Password)
        self.pw2 = QLineEdit(); self.pw2.setEchoMode(QLineEdit.Password)
        f.addRow("Admins (names, with commas)" if setting else "Your name", self.who)
        f.addRow("Password", self.pw)
        if setting:
            f.addRow("Password again", self.pw2)
        else:
            self.pw2.hide()
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); v.addWidget(bb)


class AdminLockCard(D.Card):
    def __init__(self, host):
        super().__init__("Admin lock", "Lock each role's tools with a password. Every PC that reads the Global Standards "
                         "folder shows them greyed until an admin unlocks; an unlock lasts until the app closes.",
                         actions=[D.button("Lock with a password...", "primary", lambda: self.set_lock()),
                                  D.button("Admin unlock...", "primary", lambda: self.unlock()),
                                  D.button("Lock again", None, lambda: self.lock_again()),
                                  D.button("Take the lock off", "ghost", lambda: self.take_off())])
        from PySide6.QtWidgets import QPushButton
        b = {x.text(): x for x in self.findChildren(QPushButton)}
        self.set_btn, self.unlock_btn = b["Lock with a password..."], b["Admin unlock..."]
        self.again_btn, self.off_btn = b["Lock again"], b["Take the lock off"]
        self.host = host
        self.state = self.add(D.label("", None)); self.state.setWordWrap(True)
        self.why = self.add(D.label(WHY, "muted")); self.why.setWordWrap(True)

    def cfg(self):
        return self.host.config_dir

    def fill(self):
        c = self.cfg()
        lk, hd = RL.locked(c), RL.held(c)
        who = ", ".join(RL.admins(c))
        self.state.setText("No lock: anyone can change the roles' lists." if not lk else
                           f"Kept in place by the admin ({who}). Admin unlock... to change the lists." if hd else
                           f"Unlocked here until the app closes. Admins: {who}.")
        self.set_btn.setText("Change the password..." if lk else "Lock with a password...")
        self.set_btn.setVisible(not hd); self.unlock_btn.setVisible(hd)
        self.again_btn.setVisible(lk and not hd); self.off_btn.setVisible(lk and not hd)

    def changed(self):
        self.fill()
        tools = getattr(getattr(self.host, "settings_page", None), "role_tools_card", None)
        if tools is not None:
            tools.fill_ticks()

    def set_lock(self, admins=None, password=None, again=None):
        c = self.cfg()
        if RL.held(c):
            return None
        if password is None:
            from .modes import settings
            d = AskDialog(self, "Lock the roles", True, ", ".join(RL.admins(c)) or (settings() or {}).get("my_name", ""))
            if d.exec() != QDialog.Accepted:
                return None
            admins, password, again = d.who.text(), d.pw.text(), d.pw2.text()
        if again is not None and again != password:
            self.host.status("The two passwords differ.")
            return None
        try:
            RL.set_lock(c, password, admins, by=self.host.profile()[0])
        except ValueError as e:
            self.host.status(str(e))
            return None
        diag.activity("qt_roles_locked")
        self.host.toast("The roles are locked with a password (unlocked here until the app closes)")
        self.changed()
        return RL.admins(c)

    def unlock(self, name=None, password=None):
        c = self.cfg()
        if name is None:
            from .modes import settings
            d = AskDialog(self, "Admin unlock", False, (settings() or {}).get("my_name", ""))
            if d.exec() != QDialog.Accepted:
                return None
            name, password = d.who.text(), d.pw.text()
        ok = RL.unlock(c, name, password)
        if ok:
            diag.activity("qt_roles_unlock_ok")
        else:
            diag.activity("qt_roles_unlock_refused")
        self.host.status("Unlocked until the app closes." if ok else "That name and password do not unlock the roles.")
        self.changed()
        return ok

    def lock_again(self):
        RL.lock_again(self.cfg())
        self.changed()

    def take_off(self, answer=None):
        c = self.cfg()
        if RL.held(c):
            return False
        if answer is None:
            answer = QMessageBox.question(self, "Take the lock off", "Take the password off? Every PC that reads the "
                                          "Global Standards folder can then change the roles' lists.") == QMessageBox.Yes
        if not answer:
            return False
        RL.take_off(c)
        diag.activity("qt_roles_lock_off")
        self.changed()
        return True
