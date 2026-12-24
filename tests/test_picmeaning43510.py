"""4.351.0 (SM-B, open item 273): a term's meaning written in a picture. His words 2026-12-24 15:35 MT: "it looks across the doc for
definitions already near the found acronyms or terms in the doc and images". Fictional content."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import acrpropose as SM
import app_gui as A
import picmeaning as PM
import picreadings as PR
import picsure

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def line(x, y, text, conf=0.95, wide=None, high=16):
    return ((x, y, x + (wide or 9 * len(text)), y + high), text, conf, "read")


# two boxes side by side, each label on two lines; the reader's lines come row by row
BOXES = [line(20, 100, "Payload Interface"), line(300, 100, "Mission Relay"), line(69, 120, "Module"), line(331, 120, "Beacon"), line(20, 300, "Notify Team")]
check("a wrapped label is put back together, box by box", [w for w, _c in PM.labels(BOXES)] == ["Payload Interface Module", "Mission Relay Beacon", "Notify Team"], PM.labels(BOXES))
check("a label far below is another label", [w for w, _c in PM.labels([line(20, 100, "Main Bus"), line(20, 150, "Relay")])] == ["Main Bus", "Relay"])
check("a heading in much larger type is another label", len(PM.labels([line(20, 60, "Kestrel Plan", high=40), line(20, 104, "Relay Box")])) == 2)
got = PM.of(BOXES, {"PIM": [], "MRB": [], "PIR": [], "NT": [], "KXQ": []})
check("each meaning is found inside its own label", {t: [r["definition"] for r in v] for t, v in got.items()} == {"PIM": ["Payload Interface Module"], "MRB": ["Mission Relay Beacon"]}, got)
check("... never across two boxes, and two letters get none", "PIR" not in got and "NT" not in got)
check("a label the reader was not sure of gives none", not PM.of([line(20, 100, "Payload Interface"), line(69, 120, "Module", 0.6)], {"PIM": []}))
check("small letters give none", not PM.of([line(20, 100, "payload interface module")], {"PIM": []}))
check("... unless they are a meaning on his lists", bool(PM.of([line(20, 100, "payload interface module")], {"PIM": ["Payload Interface Module"]})))
b = PM.where([r[:3] for r in BOXES], "Payload Interface Module")
check("where: one box around the whole label", b == [(20, 100, 173, 136)], b)
check("... none when no label has it", PM.where([r[:3] for r in BOXES], "Payload Bay") == [])

# the pictures kept with the effort's scan
tmp = tempfile.mkdtemp(); PR.use(tmp); PR.put("p1", BOXES); PR.put("p2", [line(5, 5, "Other Words Here")])
passage = "Typed words on the page.\n" + "\n".join(r[1] for r in BOXES)
check("a passage's picture is known by its lines", [len(x) for x in picsure.pictures(passage, "Typed words on the page.")] == [5], picsure.pictures(passage))
check("... a line that is typed on the page is not a picture's", picsure.pictures("Other Words Here", "Other Words Here") == [])

# in the proposal
SOW, PIC = "Kestrel_SOW.docx (section '1. SCOPE', para 1-9)", "Kestrel_SOW.docx (Body, image 'Picture 1' image1.png)"
TEXTS = [(SOW, "The PIM is moved. The MRB and KGS run. The Kestrel Ground Station is staffed.")]


def run(finds, pics=((PIC, BOXES),), texts=TEXTS):
    return {r["term"]: r for r in SM.rows(finds, SM.sweep(finds, texts, pics))}


def db(*m, **k):
    return dict({"locations": [SOW], "in_db": True, "definitions": list(m)}, **k)


def kinds(r, i=0):
    return [x["kind"] for x in r["meanings"][i]["sources"]]


r = run({"PIM": {"locations": [SOW]}})["PIM"]
src = r["meanings"][0]["sources"][0]
check("only a picture has it: Check Each One, and the row says so", r["group"] == "check" and kinds(r) == ["picture"] and r["note"].startswith(SM.PICTURE), r)
check("... with its place, the label and the words marked", src["where"] == PIC and src["words"] == "Payload Interface Module" and src["marks"] == [(0, 24)] and src["said"] == "Payload Interface Module", src)
r = run({"PIM": db("Payload Interface Module")})["PIM"]
check("the one meaning on a list, and a picture has it: still strong, both named", r["group"] == "strong" and kinds(r) == ["database", "picture"], r)
check("... and the row does not say the documents never have it", r["note"] == SM.DRAWN, r["note"])
r = run({"PIM": db("Program Impact Memo", "Payload Interface Module")})["PIM"]
check("several on his lists: the one a picture has goes first, still to check", r["group"] == "check" and r["meanings"][0]["definition"] == "Payload Interface Module" and r["note"] == SM.PIC_ONE, r)
r = run({"PIM": db("Program Impact Memo")})["PIM"]
check("a picture that says something else: Check Each One", r["group"] == "check" and r["note"] == SM.DISAGREE and len(r["meanings"]) == 2, r)
r = run({"PIM": {"locations": [SOW], "text_defs": [{"definition": "Plan Impact Memo", "where": SOW}]}}, texts=[(SOW, "The Plan Impact Memo (PIM) is sent.")])["PIM"]
check("a meaning written beside the term outranks a picture's phrase", [m["definition"] for m in r["meanings"]] == ["Plan Impact Memo"] and r["group"] == "strong", r)
r = run({"PIM": {"locations": [SOW]}}, texts=[(SOW, "The Payload Interface Module is moved.")])["PIM"]
check("the text and a picture both have the phrase: both named, still to check", r["group"] == "check" and set(kinds(r)) == {"letters", "picture"} and r["note"].startswith(SM.LETTERS), r)
PAGE = "Kestrel_Scan.pdf (p.1)"
r = run({"PIM": {"locations": [PAGE], "text_defs": [{"definition": "Payload Interface Module", "where": PAGE}]}}, pics=(), texts=[(PAGE, "\n")])["PIM"]
check("a meaning beside the term on a scanned page is a picture's reading", kinds(r) == ["picture"] and r["group"] == "check", r)
check("no pictures: as before", run({"PIM": {"locations": [SOW]}}, pics=())["PIM"]["group"] == "none")

# from a file: the words kept with the scan, no picture read again
from docx import Document
from PIL import Image
png = os.path.join(tmp, "pic.png"); Image.new("RGB", (400, 200), "white").save(png)
doc = os.path.join(tmp, "Kestrel_SOW.docx")
D = Document(); D.add_paragraph("The PIM is moved."); D.add_picture(png); D.save(doc)
calls = []
A._ocr_detail = lambda data: (calls.append(1), ("\n".join(r[1] for r in BOXES), BOXES))[1]
PR.use(tempfile.mkdtemp())
A.extract_chunks_from_file(doc, lambda _m: None, 1, 1)
texts, missed = SM.read([("", doc)])
n = len(calls)
pics = PM.read([("", doc)], texts)
check("the picture's readings come with its place", len(pics) == 1 and "image" in pics[0][0] and pics[0][0].startswith("Kestrel_SOW.docx") and len(pics[0][1]) == 5, pics)
check("... with no picture read again", len(calls) == n == 1, calls)
pics = PM.read([("Technical Volume", doc)], SM.read([("Technical Volume", doc)])[0])
check("a draft's picture carries its volume", len(pics) == 1 and "Technical Volume" in pics[0][0], pics)
check("a file that is gone gives none", PM.read([("", doc + "x")], []) == [])
A._OCR_CACHE.clear(); PR.use(tempfile.mkdtemp())
check("nothing kept: nothing is read", PM.read([("", doc)], texts) == [] and len(calls) == n)
PR.use(None)
print(f"PICMEANING 43510 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
