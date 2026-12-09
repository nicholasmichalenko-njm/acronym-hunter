"""4.168.3 offscreen (PB1; Nicholas 2026-12-09 11:26 MT: "some images are pngs which makes them unreadable. Can the
background of the preview be black to accommodate images without backgrounds. Advise on other ways to handle it if
not"). A picture with see-through parts is shown on a background that contrasts with its ink, chosen by itself: dark
ink on white, light ink on black. A small button on the picture changes it by hand (white, black, squares) and the
choice holds for every preview. A picture with no see-through parts is shown as before, with no button."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication
from skqt import design as D
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); D.apply(app)
from skqt import foundview as FV, picback as PB


def pic(ink, clear=True):
    im = QImage(200, 120, QImage.Format_ARGB32)
    im.fill(Qt.transparent if clear else QColor("#888888"))
    p = QPainter(im); p.setPen(QColor(ink)); p.setBrush(QColor(ink)); p.drawRect(20, 20, 120, 30); p.end()
    return im


v = FV.PicView(); v.resize(400, 300); v.show()
bg = lambda view: view.backgroundBrush().color().name().lower()
v.set_picture(pic("#101010", clear=False), [])
check("a picture with no see-through parts: the background as before, and no button", bg(v) == PB.PLAIN.lower() and v.pb_button.isHidden(), bg(v))
v.set_picture(pic("#101010"), [])
check("dark ink on a see-through picture: a white background, by itself", bg(v) == "#ffffff" and not v.pb_button.isHidden(), bg(v))
check("... the button says what is in use", v.pb_button.text() == "Background: automatic", v.pb_button.text())
v.set_picture(pic("#f4f4f4"), [])
check("light ink: a black background, by itself", bg(v) == "#000000", bg(v))
v.pb_button.click()
check("a press: white, whatever the ink", bg(v) == "#ffffff" and v.pb_button.text() == "Background: white", (bg(v), v.pb_button.text()))
v.pb_button.click()
check("again: black", bg(v) == "#000000" and v.pb_button.text() == "Background: black")
v.pb_button.click()
check("again: squares, so see-through parts can be told from white or black ones", v.backgroundBrush().style() == Qt.TexturePattern
      and v.pb_button.text() == "Background: squares", v.backgroundBrush().style())
v2 = FV.PicView(); v2.resize(400, 300); v2.show()
v2.set_picture(pic("#101010"), [])
check("the choice holds in every preview", v2.backgroundBrush().style() == Qt.TexturePattern and v2.pb_button.text() == "Background: squares")
v.pb_button.click()
check("again: back to automatic", v.pb_button.text() == "Background: automatic" and bg(v) == "#000000", (v.pb_button.text(), bg(v)))
check("the hover text says what it is for", "see-through" in v.pb_button.toolTip(), v.pb_button.toolTip())
from PIL import Image
q = FV._qimage(Image.new("RGBA", (40, 20), (0, 0, 0, 0)))
check("a see-through picture keeps its see-through parts on the way to the preview (they were painted black before)",
      q.hasAlphaChannel() and q.pixelColor(5, 5).alpha() == 0 and PB.clear_parts(q), (q.format(), q.pixelColor(5, 5).alpha()))
q = FV._qimage(Image.new("RGB", (40, 20), (10, 20, 30)))
check("... a picture with none is as before", not q.hasAlphaChannel() and q.pixelColor(5, 5).name() == "#0a141e", q.pixelColor(5, 5).name())
check("the four choices, in order", PB.MODES == ("automatic", "white", "black", "squares"))
n = sum(checks)
print(f"QT PICBACK 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
