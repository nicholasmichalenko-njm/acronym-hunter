"""Settings > Company logo (2.88.0 Branding; its own module since 4.24.0, split from brandview; 4.202.0: a line saying
where the logo goes in the program files, and the dark and light files): the company logos at the top of the menu.
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout
import branding as BR
import diag
from . import design as D


def where_text(folder=None):
    """4.202.0 (his ask 2026-12-16: "a line in the settings of the app that tells me where to put it in the app files")."""
    return ("To add your logo, put a PNG named logo_01.png in this folder of Stationkeeper's program files, then restart "
            f"Stationkeeper:\n{folder or BR.logo_folder()}\n"
            "For a logo made for the dark look, name it logo_01_dark.png; for the light look, logo_01_light.png. "
            "logo_01.png is used in both. Up to 600 pixels wide and high; a square logo fills the space. Up to three logos, "
            "logo_01 to logo_03. Graphics Review reads the same names in its own program files.")


class BrandingCard(D.Card):
    """Settings > Company logo: the logos at the top of the menu (up to three, in order) and where to put them."""

    def __init__(self, host):
        super().__init__("Company logo", "Your company logo at the top of the menu. A logo is optional.")
        self.host = host
        self.row = QHBoxLayout(); self.row.setSpacing(D.SPACE["m"]); self.body.addLayout(self.row)
        self.where = self.add(D.label("")); self.where.setWordWrap(True)          # 4.202.0: where the logo goes (his ask)
        self.where.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.note = self.add(D.label("", "muted")); self.note.setWordWrap(True)
        self.refresh()
        D._RESTYLE.add(self)

    def retheme(self):                                # light or dark changed: that look's logo
        self.refresh()

    def refresh(self):
        while self.row.count():
            it = self.row.takeAt(0)
            if it.widget() is not None:
                it.widget().setParent(None)
        paths = BR.logos(self.host.config_dir, D.is_dark())
        t = D.tokens()
        for p in paths:
            box = QFrame(); bg = t["rail"] if BR.on_dark(p) else "#FFFFFF"           # as on the menu
            box.setStyleSheet(f"QFrame{{background:{bg};border:1px solid {t['border']};border-radius:8px;}}")
            bv = QVBoxLayout(box); bv.setContentsMargins(8, 8, 8, 8)
            lab = QLabel(); lab.setPixmap(QPixmap(p).scaled(160, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            lab.setAlignment(Qt.AlignCenter); lab.setStyleSheet("border:none;"); bv.addWidget(lab)
            self.row.addWidget(box)
        self.row.addStretch(1)
        import teampack as TP
        lk = TP.locks(self.host.config_dir).get("logos")
        self.locked = bool(lk)
        for b in self.findChildren(QPushButton):
            if b.text() in ("<", ">", "Remove", "Add logo..."):
                b.setEnabled(not lk)
        self.where.setText(where_text())
        self.note.setText(f"Set by the Global defaults {lk}." if lk and not BR.baked_logos() else "")
        self.note.setVisible(bool(self.note.text()))

    def changed(self):
        self.refresh()
        self.host.rail_brand.refresh()

    def add_logo(self, path=None):
        import teampack as TP
        if TP.locked(self.host.config_dir, "logos"):
            self.host.status("The Global defaults set the logos. They change when new Global defaults come.")
            return False
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, "Company logo", "", "Pictures (*.png *.jpg *.jpeg *.bmp *.gif)")
        if not path:
            return False
        try:
            BR.add_logo(self.host.config_dir, path)
        except ValueError as e:
            self.host.status(f"At most {BR.LOGO_MAX} logos: remove one first." if "most" in str(e) else "That file is not a picture.")
            return False
        except Exception:
            diag.swallowed()
            self.host.status("That picture could not be read. Try a PNG or JPG.")
            return False
        diag.activity("qt_logo_added")
        self.changed()
        return True

    def remove(self, p):
        if not getattr(self, "locked", False):
            BR.remove_logo(self.host.config_dir, p)
        self.changed()

    def move(self, p, step):
        if not getattr(self, "locked", False):
            BR.move_logo(self.host.config_dir, p, step)
        self.changed()
