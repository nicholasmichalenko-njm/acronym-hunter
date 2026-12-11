"""4.138.0 (FL2, claude/stationkeeper-acronyms-direction.md): a flag in our drafts reaches its section's writer.

Each flag in our drafts goes to the writer of the section its heading names (the Lead, else a Writer) as Fixes in your
section at the top of their next author packet, once; a flag is a reason to send a packet; the next check of that
volume's draft says Fixed in this draft when the flagged words are gone, or Still there, and the Changes tab lists them.
A flag on a customer find goes to nobody's packet. The matrix is stood in for. Fictional (Kestrel) content."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrfix as AFX
import acrflags as FL
import authorpacket as AP
import docxw
import effortrec as RR
import kickoff as KO

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def draft(path, ground_line):
    d = docxw.Doc()
    d.heading("1.1 Technical Approach")
    d.para("Kestrel flies two craft on the same plane.")
    d.heading("1.2 Ground Segment")
    d.para(ground_line)
    d.para("Each site keeps its own passes.")
    d.save(path)


folder = os.path.join(tmp, "Kestrel - app data"); os.makedirs(folder)
rec = RR.Record(folder)
ws = type("WS", (), {"root": folder})()
v4 = os.path.join(tmp, "Kestrel_VolI_draft_v4.docx")
draft(v4, "The KGS links both sites to the KGS operations centre.")
check("the heading a draft's paragraph sits under", AFX.heading_at(v4, 4) == "1.2 Ground Segment", AFX.heading_at(v4, 4))

KO.authors = lambda M: {"Dana Ruiz": {"lead": ["1.2 Ground Segment"], "with": []}, "Lee Park": {"lead": ["1.1 Technical Approach"], "with": ["1.2 Ground Segment"]}}
M = type("M", (), {"outline": []})()
check("the section's writer is its Lead", FL.writer_of(M, "1.2 Ground Segment") == "Dana Ruiz" and FL.writer_of(M, "1.1 Technical Approach") == "Lee Park")
check("... a heading with the same number finds it too", FL.writer_of(M, "1.2 Ground segment and sites") == "Dana Ruiz")

f1 = FL.add(ws, "KGS", "Kestrel_VolI_draft_v4.docx (para 4)", "Not spelled out at first use", "Spell it out here",
            words="The KGS links both sites to the KGS operations centre.", para=4, volume="Volume I", section=AFX.heading_at(v4, 4))
f2 = FL.add(ws, "SOW", "Kestrel_SOW.pdf (p.3)", "Written another way", "The customer writes S.O.W. here")
check("flags for Dana: the one in their section, not the customer's", [f["id"] for f in FL.for_author(rec, M, "Dana Ruiz")] == [f1["id"]]
      and not FL.for_author(rec, M, "Lee Park"))

AP.signature = lambda rec, M, name, roles, packs=None: {"due": "", "sections": {}, "calls": []}
KO.section_pack = lambda rec, M, lab: {"reqs": [], "pages": 0}         # the packet's other parts, stood in for
KO._section = lambda d, pk, role: None
AP.storyboard_task = lambda d, rec, M, lab, pk: None
check("a flag in their section is a reason to send Dana a packet", AP.wanted(rec, M, "Dana Ruiz", {"lead": [], "with": []}))
out = os.path.join(tmp, "packets")
got = AP.send_all(out, rec, M, effort="Kestrel", names=["Dana Ruiz"])
check("Dana's packet is written", len(got) == 1 and os.path.isfile(got[0][1]), got)
xml = zipfile.ZipFile(got[0][1]).read("word/document.xml").decode("utf-8") if got else ""
check("Fixes in your section at the top: the term, what is wrong, the words, the note", "Fixes in your section" in xml
      and xml.index("Fixes in your section") < xml.index("Your assignment") and "Not spelled out at first use" in xml
      and "Spell it out here" in xml and "S.O.W." not in xml, xml[:400])
check("the flag is marked sent to Dana, once", FL.of_term(ws, "KGS")[0].get("sent_to") == "Dana Ruiz" and not FL.for_author(rec, M, "Dana Ruiz"))
got2 = AP.send_all(out, rec, M, effort="Kestrel", names=["Dana Ruiz"])
xml2 = zipfile.ZipFile(got2[0][1]).read("word/document.xml").decode("utf-8") if got2 else ""
check("their next packet does not list it again", "Fixes in your section" not in xml2)

v5 = os.path.join(tmp, "Kestrel_VolI_draft_v5.docx")
draft(v5, "The Kestrel Ground Segment (KGS) links both sites to the KGS operations centre.")
check("the next check of the volume's draft: Fixed in this draft when the flagged words are gone",
      FL.recheck(ws, "Volume I", v5) == 1 and FL.of_term(ws, "KGS")[0]["state"] == FL.FIXED)
FL.recheck(ws, "Volume I", v4)
check("... Still there when they are not", FL.of_term(ws, "KGS")[0]["state"] == FL.STILL)
rows = FL.change_rows(ws)
check("the Changes tab's line: volume, Still there, the term, what was wrong and who it went to", rows == [{"volume": "Volume I", "kind": FL.STILL,
      "term": "KGS", "said": "Not spelled out at first use: Spell it out here (sent to Dana Ruiz)"}], rows)

from PySide6.QtWidgets import QApplication
app = QApplication([])
from skqt import acrchangespage as CP
host = type("H", (), {"ws": ws, "draftacr_page": None})()
pg = CP.AcrChangesPage(host)
import acrchecks as AK
AK.add(ws, "Volume I", AK.snapshot({"use": {"KGS": 2}}, v4))
AK.add(ws, "Volume I", dict(AK.snapshot({"use": {"KGS": 2}}, v5), at="2099-01-01T00:00:00"))      # the draft the flag was looked for in
pg.fill()
heads = [pg.tree.topLevelItem(i).text(0) for i in range(pg.tree.topLevelItemCount())]
check("Changes lists the flag's line under Flags sent to authors (4.179.0: headings by kind, no filter)",
      any(r["kind"] == FL.STILL and r["term"] == "KGS" and r["head"] == "Flags sent to authors" for r in pg.rows)
      and any(h.startswith("Flags sent to authors (") for h in heads) and not hasattr(pg, "f_kind"), (pg.rows, heads))
print(f"QT FLAGPACKET 41380 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
