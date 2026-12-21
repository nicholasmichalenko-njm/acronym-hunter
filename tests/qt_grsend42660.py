"""GS2 (4.266.0, open item 211), offscreen: Send to Graphics Review. The words Copy Review marked Misspelled in pictures
are written as a Review Pack named for the effort: one picture per graphic, each word boxed with a comment ("Spelling:
Telemtry > Telemetry"), drawn by "Stationkeeper spelling check". Graphics Review opens it with File > Open a Review Pack
and shows each mark on its word; sending the same words again adds nothing twice; a chart's word (no picture) is left
out and said. From Copy Review, the right-click on a figure's word sends them. The picture reader is a stand-in.
Fictional (Kestrel)."""
import hashlib, io, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
os.environ["SK_REVIEW_HOME"] = os.path.join(tmp, "review home")
import app_gui as A
import figspell as FSP, grmodel as M, grsend, grstore
from PIL import Image, ImageDraw
from PySide6.QtWidgets import QApplication, QMessageBox

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


READ = {}


def fake_detail(data):
    r = READ.get(hashlib.sha1(data).hexdigest(), [])
    return "\n".join(t for _b, t, _c, _h in r), r


A._ocr_detail = fake_detail
A._ocr_raw = lambda b: fake_detail(b)[0]


def picture(n, readings):
    im = Image.new("RGB", (400, 120 + n), "white"); ImageDraw.Draw(im).text((10, 10), f"Kestrel figure {n}", fill="black")
    b = io.BytesIO(); im.save(b, "PNG")
    READ[hashlib.sha1(b.getvalue()).hexdigest()] = readings
    return b.getvalue()


P1 = picture(1, [((20, 30, 220, 50), "Telemtry Downlink", 0.95, "read"), ((20, 70, 220, 90), "Telemtry Uplink", 0.95, "read")])
P2 = picture(2, [((20, 30, 260, 50), "Ranging Recievr Array", 0.94, "read")])
figs = [{"label": "Figure 2-1. Kestrel ground view", "how": "picture", "text": "", "para": 3, "data": P1, "ext": ".png"},
        {"label": "Figure 2-2. Kestrel ranging", "how": "picture", "text": "", "para": 5, "data": P2, "ext": ".png"},
        {"label": "Chart chart1.xml", "how": "exact", "text": "Pwoer margin", "para": 7}]
found = FSP.findings(FSP.check(figs, fixes={}))
by = {f["hit"]: f for f in found}
check("the figures' words to send", {"Telemtry", "Recievr", "Pwoer"} <= set(by), sorted(by))
pack = os.path.join(tmp, "out.skrpack")
got = grsend.write("Kestrel Flight Test", [by["Telemtry"], by["Recievr"], by["Pwoer"]], pack)
check("one picture per graphic, each place of a word boxed", got["pictures"] == 2 and got["marks"] == 3, got)
check("a chart's word has no picture to box: left out and counted", got["left_out"] == 1, got)
check("the pack is named for the effort, from the spelling check",
      os.path.basename(grsend.pack_path(tmp, "Kestrel Flight Test")).startswith("Kestrel Flight Test - Review Pack - Stationkeeper spelling check - "))

app = QApplication([])
import graphicsreview_main as G  # noqa: E402
from skqt import grdialogs as D, grwin  # noqa: E402
G.dark(app)
QMessageBox.information = staticmethod(lambda *a, **k: None)
D.tell = lambda *a, **k: None
store = grstore.Store(os.path.join(tmp, "designer"))
store.set_me("Riley Quill")
w = grwin.ReviewWindow(store); w.show(); app.processEvents()
eid = w.open_pack(pack); app.processEvents()
check("Graphics Review opens the pack as the effort of the same name", eid and w.st["effort"]["name"] == "Kestrel Flight Test"
      and len(w.st["pics"]) == 2)
pic = next(p for p in w.st["pics"] if p["name"].startswith("Figure 2-1"))
v = M.newest(pic)
check("... two boxes on the first picture, by the spelling check", len(v["marks"]) == 2 and all(m["kind"] == "box"
      and m["by"] == grsend.BY for m in v["marks"]))
check("... each box on its word", all(m["geom"][0] <= 20 + 1 and m["geom"][0] + m["geom"][2] >= 70 and m["geom"][1] <= y
                                      and m["geom"][1] + m["geom"][3] >= y + 20 for m, y in zip(sorted(v["marks"], key=lambda m: m["geom"][1]), (30, 70))),
      [m["geom"] for m in v["marks"]])
check("... with its comment", v["marks"][0]["comments"][0]["text"] == "Spelling: Telemtry > Telemetry. Fix it in the graphic's source file.",
      v["marks"][0]["comments"])
w.pick_picture(pic["id"]); app.processEvents()
check("... and the window draws the marks on the picture", len(w.canvas.items) == 2, len(w.canvas.items))
again = os.path.join(tmp, "again.skrpack")
grsend.write("Kestrel Flight Test", [by["Telemtry"], by["Recievr"]], again)
_eid, counts = store.import_pack(again)
check("sending the same words again adds nothing twice", counts["pics"] == 0 and counts["marks"] == 0 and counts["comments"] == 0, counts)
w.close()

# ---- from Copy Review: right-click a figure's word
from skqt import design as SD  # noqa: E402
from skqt.mainwin import MainWindow  # noqa: E402
import unfiled as UF  # noqa: E402
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
mw = MainWindow(app, cfg, A.APP_VERSION); mw.resize(1400, 900); mw.show(); app.processEvents()
mw.work_on(UF.NAME); mw.rail_go("techedit"); app.processEvents()
pg = mw.techedit_page
pg.show_figure_findings(found, "the draft"); app.processEvents()
row = next(i for i in range(pg.t.rowCount()) if pg.t.item(i, 2).text() == "Telemtry")
pg.t.selectRow(row); app.processEvents()
m = pg.row_menu(None)
acts = {a.text(): a for a in m.actions()}
check("right-click a figure's word: Send to Graphics Review...", "Send to Graphics Review..." in acts and not acts["Send to Graphics Review..."].isEnabled())
check("... nothing marked Misspelled: nothing sent", pg.send_to_review(os.path.join(tmp, "none.skrpack")) is None)
pg.mark("Accepted")
sent = pg.send_to_review(os.path.join(tmp, "from copy review.skrpack"))
check("... the words marked Misspelled are sent", sent and sent["marks"] == 2 and sent["pictures"] == 1, sent)
mw.close()
n = sum(checks)
print(f"QT GRSEND 4266 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
