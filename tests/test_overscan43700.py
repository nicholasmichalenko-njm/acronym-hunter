"""4.370.0 (item 302, MO-3): a solicitation that is a scanned PDF, nothing shredded: read through the picture reader, and
what matches closely is Look At, saying it was read from a picture. The reader is stood in for. Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["AH_TEST"] = "1"; os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
from PIL import Image, ImageDraw
import docversions as DV
import matrixover as MO
import ocrpdf
import overrows as OR
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


SAYS = ["3.1 Cranes", "The Contractor shall install three gantry crones at the north quay.", "The Contractor shall treat stormwater runoff before discharge.",
        "The Contractor shall furnish a two year warranty."]
ROWS = [{"n": 2, "text": "The Contractor shall install three gantry cranes at the north quay."}, {"n": 3, "text": "The Contractor shall treat stormwater runoff before discharge."}]
im = Image.new("RGB", (1700, 2200), "white"); dr = ImageDraw.Draw(im)
for k, t in enumerate(SAYS):
    dr.text((200, 200 + 90 * k), t, fill="black")
pdf = os.path.join(tmp, "Port scan.pdf"); im.save(pdf, resolution=200)
ocrpdf.ocr_lines = lambda _im: [(200, 200 + 90 * k, 1500, 240 + 90 * k, t, 0.9) for k, t in enumerate(SAYS)]
check("the PDF is a picture", list(ocrpdf.scanned_pages(pdf)) in ([0], [1]), ocrpdf.scanned_pages(pdf))


class WS:
    root = tmp
    def p(self, x): return os.path.join(tmp, "ws", x)
    def __init__(self): self.d = {}
    def get(self, k, no=None): return self.d.get(k, no)
    def set(self, k, v): self.d[k] = v


ws = WS(); os.makedirs(ws.p("documents"))
lib = DV.Library(ws.p("documents")).load(); lib.add(pdf, [{"x": t} for t in SAYS], role="matrix"); lib.save()
sol = OR.solicitation(ws)
check("read, with nothing said to have failed", not sol.failed and sol.files == ["Port scan.pdf"], (sol.failed, sol.files))
must = [p for p in sol.passages if p["kind"] == "must"]
check("its requirements, known to be from a picture", len(must) == 3 and all(p["picture"] for p in must), [(p["text"], p["picture"]) for p in sol.passages])


class No:
    def get(self, p, r): return ""
    def about(self, p): return False
    def adds(self, p): return False


o = MO.Over(sol.passages, ROWS, No())
got = [(o.state(p["id"]), (o.links(p["id"]) or [{"why": ""}])[0]["why"]) for p in must]
check("a word misread: Look At, and it says why", got[0][0] == "look" and "picture" in got[0][1], got)
check("read word for word: Found", got[1][0] == "ok", got)
check("what no row has is Not Found", got[2][0] == "no", got)

# ---- which documents are the solicitation: not ones kept only to look at, taken off Shred's list, or no longer in force
import toollists as TL
def add(name, text, role="matrix"):
    import docx
    q = os.path.join(tmp, name); x = docx.Document(); x.add_paragraph(text); x.save(q)
    return lib.add(q, [{"x": text}], role=role)[0]
add("Kept.docx", "The Contractor shall paint the fence."); add("Look.docx", "The Contractor shall wax the floor.", "reference")
off = add("Off.docx", "The Contractor shall wash the windows."); gone = add("Gone.docx", "The Contractor shall sweep the yard.")
gone["withdrawn"] = {"why": "cancelled"}; TL.take_out(ws, "shred", off["id"])
png = os.path.join(tmp, "Photo of page.png"); im.save(png); lib.add(png, [{"x": SAYS[1]}], role="matrix"); lib.save()
sol = OR.solicitation(ws)
check("only the customer's documents in force", sorted(sol.files) == ["Kept.docx", "Photo of page.png", "Port scan.pdf"], (sol.files, sol.failed))
print(f"OVER SCAN {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
