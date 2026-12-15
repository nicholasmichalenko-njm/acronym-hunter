"""Make the fictional Kestrel pictures Stationkeeper Review is walked with (GR1): three figures and a second version of
the first, drawn here (never real proposal graphics; the datum-off-GitHub rule). Writes test_samples/review/.

    python tools/make_review_samples.py"""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPen, QPolygonF

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "test_samples", "review")


def canvas(title, band):
    img = QImage(1200, 750, QImage.Format_RGB32); img.fill(QColor("#F8FAFC"))
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
    p.fillRect(0, 0, 1200, 90, QColor(band)); p.setPen(QColor("#FFFFFF"))
    f = QFont("Arial"); f.setPixelSize(40); f.setBold(True); p.setFont(f); p.drawText(QRectF(36, 0, 1100, 90), Qt.AlignVCenter, title)
    f.setPixelSize(20); f.setBold(False); p.setFont(f)
    return img, p


def box(p, x, y, w, h, words, fill="#E2ECF8", edge="#1F5FAD"):
    p.setPen(QPen(QColor(edge), 3)); p.setBrush(QColor(fill)); p.drawRoundedRect(QRectF(x, y, w, h), 12, 12)
    p.setPen(QColor("#0E1A2B")); p.drawText(QRectF(x + 8, y, w - 16, h), Qt.AlignCenter | Qt.TextWordWrap, words)


def arrow(p, a, b, color="#334155"):
    p.setPen(QPen(QColor(color), 3)); p.drawLine(a, b)
    v = b - a; n = (v.x() ** 2 + v.y() ** 2) ** 0.5 or 1; u = QPointF(v.x() / n, v.y() / n); s = QPointF(-u.y(), u.x())
    p.setBrush(QColor(color)); p.drawPolygon(QPolygonF([b, b - u * 18 + s * 8, b - u * 18 - s * 8]))


def flight_path(v2=False):
    img, p = canvas("Figure 1. Kestrel Flight Path" + (" (revised)" if v2 else ""), "#1F5FAD")
    pts = [(120, 560), (330, 330), (600, 260), (870, 330), (1080, 560)]
    for (x, y), name in zip(pts, ("Launch", "Climb", "Survey loop", "Return", "Recovery")):
        box(p, x - 85, y - 40, 170, 80, name, "#DCF3E4" if v2 and name == "Survey loop" else "#E2ECF8")
    for a, b in zip(pts, pts[1:]):
        arrow(p, QPointF(a[0] + (90 if b[0] > a[0] else -90), a[1] - 10), QPointF(b[0] - (90 if b[0] > a[0] else -90), b[1] + 10))
    p.setPen(QColor("#4E5D71"))
    p.drawText(QRectF(60, 660, 1080, 60), Qt.AlignLeft, "Endurance 4.5 hours, ceiling 12,000 ft" if v2 else "Endurance 4 hours, ceiling 10,000 ft (2026)")
    p.end(); return img


def ground_station():
    img, p = canvas("Figure 2. Kestrel Ground Station", "#146C36")
    box(p, 80, 200, 260, 140, "Operator console"); box(p, 470, 200, 260, 140, "Mission planner"); box(p, 860, 200, 260, 140, "Data store")
    box(p, 470, 480, 260, 140, "Antenna and link")
    arrow(p, QPointF(340, 270), QPointF(470, 270)); arrow(p, QPointF(730, 270), QPointF(860, 270)); arrow(p, QPointF(600, 480), QPointF(600, 340))
    p.end(); return img


def schedule():
    img, p = canvas("Figure 3. Kestrel Program Schedule", "#9A4508")
    rows = (("Design", 0, 3), ("Build", 2, 6), ("Test", 5, 8), ("Field trial", 8, 10))
    for i, (name, a, b) in enumerate(rows):
        y = 170 + i * 120
        p.setPen(QColor("#0E1A2B")); p.drawText(QRectF(40, y, 200, 60), Qt.AlignVCenter, name)
        p.setPen(Qt.NoPen); p.setBrush(QColor("#EA580C")); p.drawRoundedRect(QRectF(260 + a * 90, y + 8, (b - a) * 90, 44), 8, 8)
    p.setPen(QColor("#4E5D71"))
    for m in range(11):
        p.drawText(QRectF(245 + m * 90, 660, 40, 30), Qt.AlignCenter, f"M{m}")
    p.end(); return img


def main():
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    os.makedirs(OUT, exist_ok=True)
    for name, img in (("Kestrel_Figure_1_Flight_Path.png", flight_path()), ("Kestrel_Figure_2_Ground_Station.jpg", ground_station()),
                      ("Kestrel_Figure_3_Program_Schedule.png", schedule()), ("Kestrel_Figure_1_Flight_Path_v2.png", flight_path(True))):
        img.save(os.path.join(OUT, name), quality=88 if name.endswith(".jpg") else -1)
        print("written", name)
    return app


if __name__ == "__main__":
    main()
