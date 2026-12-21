"""4.96.0 offscreen: keep part of a find as the term (Nicholas 2026-11-24 15:41: "I need to be able to also split an item
found even though the item found isn't wrong"; claude/stationkeeper-acronyms-keep-part-of-a-find-direction-2026-11-24.md).
On the card of a part found inside a longer find, Keep only (K) keeps the part and ties the find as written to it, so it
is not offered again; the same pattern (the same letters, a hyphen and a number) is asked once, Yes (Enter) or Just this
one, and the answer holds on later scans; the card of a longer find has Keep part of it..., which shows its pieces; Undo
takes it all back; a draft that writes the find uses the part. Invented terms, fictional file."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB, acrkeepbar as KB, acrmove as MV
import acrkeep as KP
import acrpages as AG
import acrfix as F
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- 0. the rules, with no window
check("a find as its pieces: letters, marks and numbers, each its own", [p[0] for p in KP.pieces("QVRA-8")] == ["QVRA", "-", "8"]
      and [p[0] for p in KP.pieces("FY27")] == ["FY", "27"] and [p[3] for p in KP.pieces("QVRA-8")] == [True, False, True])   # SF5: a number can be picked
check("... a find with a part to keep, and one without", KP.can_keep("QVRA-8") and KP.can_keep("FY27") and KP.can_keep("ITs")
      and not KP.can_keep("Q") and not KP.can_keep("12"))       # SF6 (4.167.4): one piece too, the part typed
check("... the letters in front are picked first", KP.part_of("QVRA-8", KP.lead("QVRA-8")) == "QVRA"
      and KP.part_of("MRTV-STD-7000", KP.lead("MRTV-STD-7000")) == "MRTV-STD" and KP.part_of("QVRA-8", []) == ""
      and KP.part_of("FY27", [0]) == "FY" and KP.part_of("FY27", [1]) == "")
check("SF5: T2 of T2MDS by its pieces, or typed", KP.part_of("T2MDS", [0, 1]) == "T2" and KP.typed_part("T2MDS", "T2") == "T2"
      and KP.typed_part("ITs", "IT") == "IT" and KP.typed_part("T2MDS", "T3") == "" and KP.typed_part("T2MDS", "2") == "" and KP.typed_part("T2MDS", "T2MDS") == "")
check("... the pattern is the part, a hyphen and a number, nothing wider", KP.patterned("QVRA-8", "QVRA") and KP.patterned("QVRA-120", "QVRA")
      and not KP.patterned("QVRA-8A", "QVRA") and not KP.patterned("FY27", "FY") and not KP.patterned("XQVRA-8", "QVRA"))

A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)


def make(name, heads):
    d = docx.Document()
    for h, text in heads:
        d.add_heading(h, 1); d.add_paragraph(text)
    p = os.path.join(tmp, name); d.save(p)
    return p


SOW = make("Kestrel_Keep_SOW.docx", [
    ("1. SCOPE", "The contractor shall install the QVRA-8 unit beside the rack. Each QVRA-12 and QVRA-3 shall be tested."),
    ("2. DELIVERY", "The QVRA-8 unit ships with one ZTLM-4 cable and one ZTLM-9 cable under the FY27 plan.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan([SOW])
said = []
w.status = lambda text, *a, **k: said.append(str(text))


def labels(bar):
    return [b.text() for b in bar.findChildren(QPushButton) if not b.isHidden() and b.text() != "Pin to the right"] if bar is not None else []


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term, n=0):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[n:n + 1]); app.processEvents()
    return op.bar


def state(t):
    return AG.state_of(s.results.get(t) or {})


def undo_text():
    return op.undo_lab.text()


check("the scan finds the longer finds and the letters in front, each to decide (as before)",
      all(state(t) == "decide" for t in ("QVRA", "QVRA-8", "QVRA-12", "QVRA-3", "ZTLM", "ZTLM-4", "ZTLM-9", "FY27")), sorted(s.results))

# ---- 1. Keep only, on the card of a part found inside a longer find
P1 = show("SCOPE")
b = pick("QVRA")
labs = labels(b)
check("the card of QVRA inside QVRA-8 has Keep only QVRA with its key, after Keep QVRA too", b is not None and b.kind == "partial"
      and labs[:3] == ["Use QVRA-8", "Keep QVRA too", "Keep only QVRA"] and labs[3:5] == ["Not a term", "Skip"], labs)
check("... and says what it does when the pointer rests on it", "not offered again" in b.b_only.toolTip() and "QVRA-8" in b.b_only.toolTip())
before = (dict(s.forms), dict(s.rules_extra))
check("K is the card's key", SB.key(op, "K") is True)
app.processEvents()
labs = labels(op.bar)
q = [x.text() for x in op.bar.keep_w.findChildren(type(D.label("")))] if getattr(op.bar, "keep_w", None) is not None else []
check("the same pattern is asked once, on the card, before anything changes: Yes (Enter) and Just this one",
      any("Also keep QVRA from QVRA-3, QVRA-12 (2 more places)?" in x for x in q) and "Yes" in labs and "Just this one" in labs
      and (dict(s.forms), dict(s.rules_extra)) == before, (q, labs))
check("... Esc closes the question and nothing is changed; the card's own keys are back", SB.key(op, "Escape") is True
      and getattr(op.bar, "keep_w", 1) is None and (dict(s.forms), dict(s.rules_extra)) == before and "K" in op.bar.keys and state("QVRA-8") == "decide")
SB.key(op, "K"); app.processEvents()
SB.key(op, "enter"); app.processEvents()
check("Yes: QVRA-8 and the others of the pattern are tied to QVRA and not offered again", all(s.forms.get(t) == "QVRA" for t in ("QVRA-8", "QVRA-12", "QVRA-3"))
      and all(state(t) == "tied" for t in ("QVRA-8", "QVRA-12", "QVRA-3")), (s.forms, [state(t) for t in ("QVRA-8", "QVRA-12", "QVRA-3")]))
check("... the answer is kept with the effort, beside the joined-term answers", (s.rules_extra.get("keep") or {}).get("QVRA") == {"tail": "-#", "all": True}, s.rules_extra)
check("... QVRA itself is still a find to decide, with every place it is written", state("QVRA") == "decide" and len(s.results["QVRA"]["locations"]) == 2)
b = op.bar
check("... its card opens where the find was, to decide like any find, and says how it is written here", b is not None and b.kind == "decide"
      and b.terms == ["QVRA"] and "Add to effort list" in labels(b)
      and any("Found here as QVRA-3, QVRA-8, QVRA-12." in x.text() for x in b.findChildren(type(D.label("")))), (b.kind if b else None, labels(b)))
check("... the longer finds are not finds on the page any more; QVRA has their spots", not [x for x in op.items if x.get("term") in ("QVRA-8", "QVRA-12", "QVRA-3")]
      and len([x for x in op.items if x.get("term") == "QVRA" and not x.get("whole")]) == 3, [(x.get("term"), bool(x.get("whole"))) for x in op.items])
check("... one line with Undo says what happened", "QVRA is kept from QVRA-8" in undo_text() and "not offered again" in undo_text()
      and "QVRA-3, QVRA-12" in undo_text() and "Undo" in undo_text(), undo_text())
pg = {p["key"]: p for p in op.shown_pages()}
check("... the page counts one find to decide for them, not four", pg[P1]["terms"].get("QVRA") == "decide" and pg[P1]["terms"].get("QVRA-8") == "tied"
      and pg[P1]["to_decide"] == sum(1 for v in pg[P1]["terms"].values() if v == "decide"), pg[P1])

# ---- 2. Undo
op.undo_last(); app.processEvents()
check("Undo takes it all back: nothing tied, no answer kept, each find to decide again", not s.forms and not s.rules_extra.get("keep")
      and all(state(t) == "decide" for t in ("QVRA", "QVRA-8", "QVRA-12", "QVRA-3")), (s.forms, s.rules_extra))
check("... and the card of QVRA inside QVRA-8 is back", op.bar is not None and op.bar.kind == "partial" and "Keep only QVRA" in labels(op.bar), labels(op.bar))

# ---- 3. again, then decide the part; a later scan
SB.key(op, "K"); app.processEvents(); SB.key(op, "enter"); app.processEvents()
SB.key(op, "enter"); app.processEvents(); op.wait(); app.processEvents()
check("Enter on QVRA's card adds it to the effort list", state("QVRA") == "list" and "QVRA" in s.effort.rows, state("QVRA"))
check("... the tied finds are never rows of their own in the list", not any(t in s.effort.rows for t in ("QVRA-8", "QVRA-12", "QVRA-3")))
SOW2 = make("Kestrel_Keep_Amendment.docx", [("1. CHANGES", "Add one QVRA-15 unit and one QVRA-8 unit. The MRTV-2 spare is deleted.")])
s = scan([SOW, SOW2])
check("a later scan: a new find of the pattern (QVRA-15) reads as QVRA and is not offered", s.forms.get("QVRA-15") == "QVRA" and state("QVRA-15") == "tied"
      and state("QVRA-8") == "tied", (s.forms, state("QVRA-15")))
check("... a find of another term's pattern is still a find to decide", state("MRTV-2") == "decide" and "MRTV-2" not in s.forms)
show("CHANGES")
check("... on the new page QVRA has the spots, in the list", [x.get("term") for x in op.items if str(x.get("term")).startswith("QVRA")] == ["QVRA", "QVRA"]
      and not any(x.get("whole") for x in op.items if x.get("term") == "QVRA"), [(x.get("term"), bool(x.get("whole"))) for x in op.items])

# ---- 4. Just this one
show("DELIVERY")
b = pick("ZTLM")
check("ZTLM inside ZTLM-4: Keep only ZTLM", b is not None and b.kind == "partial" and "Keep only ZTLM" in labels(b), labels(b))
SB.key(op, "K"); app.processEvents()
op.bar.keep_one.click(); app.processEvents()
check("Just this one: only ZTLM-4 is tied; ZTLM-9 stays a find to decide", s.forms.get("ZTLM-4") == "ZTLM" and "ZTLM-9" not in s.forms
      and state("ZTLM-9") == "decide", s.forms)
check("... the answer is kept, so it is not asked again for ZTLM", s.rules_extra["keep"].get("ZTLM") == {"tail": "-#", "all": False} and KP.answer(s, "ZTLM") is False)
b = pick("ZTLM", 1)
check("... ZTLM inside ZTLM-9 still has its own card", b is not None and b.kind == "partial" and "Keep only ZTLM" in labels(b), (b.kind if b else None, labels(b)))
SB.key(op, "K"); app.processEvents()
check("... Keep only there asks nothing and ties ZTLM-9 alone", s.forms.get("ZTLM-9") == "ZTLM" and getattr(op.bar, "keep_w", None) is None, s.forms)

# ---- 5. Keep part of it..., on the card of a longer find
b = pick("FY27")
check("the card of FY27 has Keep part of it...", b is not None and b.kind == "decide" and KB.PART in labels(b), labels(b))
check("SF6: a find of one piece has it too (the part typed)", KB.PART in labels(pick("DELIVERY") or op.bar) if pick("DELIVERY") is not None else True)
b = pick("FY27")
next(x for x in b.findChildren(QPushButton) if x.text() == KB.PART).click(); app.processEvents()
check("it shows the find as its pieces, the letters in front picked, and Enter keeps them", sorted(b.piece_btns) == [0, 1] and b.piece_btns[0].text() == "FY" and not b.piece_btns[1].isChecked()
      and b.piece_btns[0].isChecked() and b.keep_main.text() == "Keep FY" and b.keep_main.isEnabled(), b.keep_main.text())
b.piece_btns[0].click(); app.processEvents()
check("... with nothing picked there is nothing to keep", not b.keep_main.isEnabled() and "Pick the part" in b.keep_says.text())
b.piece_btns[0].click(); app.processEvents()
SB.key(op, "enter"); app.processEvents()
check("Enter: FY27 is tied to FY, with no question (no hyphen and number)", s.forms.get("FY27") == "FY" and state("FY27") == "tied" and "FY" not in s.rules_extra.get("keep", {}),
      (s.forms, s.rules_extra))
b = op.bar
check("... FY is a find to decide on the spot where FY27 is written, and its card says so", state("FY") == "decide" and b is not None and b.kind == "decide"
      and b.terms == ["FY"] and any("Found here as FY27." in x.text() for x in b.findChildren(type(D.label("")))), (b.terms if b else None))
op.undo_last(); app.processEvents()
check("... Undo: FY27 is its own find again and FY is gone with it", "FY27" not in s.forms and state("FY27") == "decide" and "FY" not in s.results, s.forms)
b = pick("FY27")                                   # SF5 (4.167.4): a number can be picked, and the part can be typed
next(x for x in b.findChildren(QPushButton) if x.text() == KB.PART).click(); app.processEvents()
b.piece_btns[1].click(); app.processEvents()
check("SF5: the number is a piece to pick (FY and 27 make the whole: nothing to keep)", not b.keep_main.isEnabled())
b.keep_typed.setText("FY2"); app.processEvents()
check("SF5: a typed part is kept as typed", b.keep_main.text() == "Keep FY2" and b.keep_main.isEnabled(), b.keep_main.text())
b.keep_typed.setText("FX"); app.processEvents()
check("SF5: a typed part not in the find is refused, and says why", not b.keep_main.isEnabled() and "not a part of FY27" in b.keep_says.text(),
      b.keep_says.text())
KB.close(op, b); app.processEvents()

# ---- 6. our drafts: the find as written is a use of the part
draft = make("Kestrel_Volume_I.docx", [("1. APPROACH", "We install the QVRA-8 first. The Quarter Vane Relay Assembly (QVRA) is tested, then the QVRA-15 and the MRTV-2.")])
rep = F.check(draft, [("QVRA", "Quarter Vane Relay Assembly")], KP.reads(s))
kinds = {(x["term"], x["kind"]) for x in rep["findings"]}
check("a draft that writes QVRA-8 before QVRA is spelled out: QVRA is used before it is spelled out", ("QVRA", "before") in kinds and rep["use"].get("QVRA") == 3, (kinds, rep["use"]))
check("... QVRA-8 and QVRA-15 are not said as terms missing from the list; MRTV-2 still is", ("QVRA-8", "unlisted") not in kinds and ("QVRA-15", "unlisted") not in kinds
      and ("MRTV-2", "unlisted") in kinds, kinds)
rep0 = F.check(draft, [("QVRA", "Quarter Vane Relay Assembly")])
k0 = {(x["term"], x["kind"]) for x in rep0["findings"]}
check("... without the effort's answers: QVRA# (written when QVRA was added, 4.275.0 DN-A) leaves QVRA-8 out; MRTV-2 still said",
      "QVRA#" in {r["term"] for r in __import__("exclusionlists").read()["Acronyms, Abbreviations, Units"]}
      and ("QVRA-8", "unlisted") not in k0 and ("MRTV-2", "unlisted") in k0, k0)

# ---- 7. kept with the effort across a close and reopen
s.save()
import acrsession as AS
kept = (dict(s.forms), dict(s.rules_extra.get("keep") or {}))
w.close_effort(); app.processEvents()
w.open_effort("Kestrel"); w.go("acronyms"); app.processEvents()
s2 = w.acronym_page.session
check("closed and opened again: the ties and the answers are there", (dict(s2.forms), dict(s2.rules_extra.get("keep") or {})) == kept, (s2.forms, s2.rules_extra))

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
