"""4.331.0 (NT-2, open item 259): all or part of a note is sent to one place or several. The note stays as it is and lists
where it went; each place says who added it and from which note; a send can be taken back or sent again. Only what is sent
to a section reaches the matrix, the setup document and the author's packet. Fictional (Kestrel)."""
import datetime
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import custqa as CQ
import deliverables as DL
import effortrec as R
import noteslist as NB
import notesend as NS
import quicknote as QN
import sendto as ST
import walloftruth as WT

ok = bad = 0


def check(what, cond, got=""):
    global ok, bad
    ok, bad = ok + bool(cond), bad + (not cond)
    print(("  ok    " if cond else "  FAIL  ") + what + ("" if cond else f"  {got!r}"))


eff = os.path.join(tempfile.mkdtemp(), "Kestrel"); os.makedirs(eff)
rec = R.Record(eff)
TODAY = f"{datetime.date.today():%b} {datetime.date.today().day}"
WORDS = "Badges take ten days. The hangar holds 142 cleared staff.\nCan two people share a badge? Order the badges."
nid = NB.add(rec, WORDS, name="Site visit call", who="A. Lee")
sent = lambda: [e["place"]["kind"] for e in NS.of_note(rec, nid)]

# ---- a section
s1 = NS.send(rec, nid, "section:3.1 Access", "Badges take ten days.", who="R. Diaz")
n = NB.get(rec, nid)
check("sent to a section, the note is as it was and no longer waits", s1 and n["text"] == WORDS and n["on"] == "effort" and not n.get("sort"), n)
check("it says who added it, from which note, and when", NS.source(rec, ST.get(rec, s1)) == f"From Site visit call, added by R. Diaz, {TODAY}", NS.source(rec, ST.get(rec, s1)))
check("the section has the part that was sent, not the whole note", [(x["text"], x["nid"]) for x in NS.by_section(rec)["3.1 Access"]] == [("Badges take ten days.", nid)])
check("the same words are not sent there twice", NS.send(rec, nid, "section:3.1 Access", "Badges take ten days.") == s1 and len(NS.of_note(rec, nid)) == 1)
NS.send(rec, nid, "section:3.2 Safety"); check("a note goes to several sections", sorted(NS.by_section(rec)) == ["3.1 Access", "3.2 Safety"])
ST.relabel(rec, {"3.2 Safety": "3.4 Safety"}); check("a section renumbered keeps it", sorted(NS.by_section(rec)) == ["3.1 Access", "3.4 Safety"])
ST.relabel(rec, {"3.4 Safety": ""})
check("a section taken out: no section has it, and the note still says where it went", sorted(NS.by_section(rec)) == ["3.1 Access"]
      and any("3.4 Safety" in w for _k, w in QN.placed(rec, n)), QN.placed(rec, n))

# ---- the submission checklist, customer Q&A, tasks, our own question, a deliverable
c = NS.send(rec, nid, "checklist", "Badges take ten days.", who="R. Diaz")
check("a checklist line has its words and its source", [(x["id"], x["text"]) for x in NS.checklist(rec)] == [(c, "Badges take ten days.")] and "Site visit call" in NS.checklist(rec)[0]["line"])
q = NS.send(rec, nid, "custqa", "Can two people share a badge?", who="R. Diaz"); item = CQ.items(rec)[-1]
check("a question for the customer is a draft, and says its note on the line that is never exported", item["question"] == "Can two people share a badge?"
      and item["status"] == "Draft" and "Site visit call" in item["note"], item)
t = NS.send(rec, nid, "task", "Order the badges", who="R. Diaz"); task = rec.data["tasks"][-1]
check("a task", task["title"] == "Order the badges" and "Site visit call" in task["notes"], task)
long = NS.send(rec, nid, "task"); task2 = rec.data["tasks"][-1]
check("a long note as a task: a short title, all the words in its notes", len(task2["title"]) <= 60 and "142 cleared staff" in task2["notes"], task2)
did = DL.add(rec, "Volume I", "Volume"); d1 = NS.send(rec, nid, "deliverable:" + did, "Badges take ten days.", who="R. Diaz")
check("a deliverable's discussion has it, with its source", any("Badges take ten days." in e["text"] and "Site visit call" in e["text"] for e in DL.get(rec, did)["discussion"]))
qs = NS.send(rec, nid, "question"); check("an open question for us: the note itself is the question", n["question"] and not n["resolved"])
check("each kind is listed once for the note, in words", len([k for k, _w in QN.placed(rec, n) if k == "question"]) == 1
      and {k for k, _w in QN.placed(rec, n)} == {"section", "checklist", "custqa", "task", "deliverable", "question"}, QN.placed(rec, n))
check("a place nobody knows takes nothing", NS.send(rec, nid, "moon") is None and NS.send(rec, "no such", "task") is None and NS.send(rec, nid, "deliverable:none") is None)

# ---- the wall
pre = NS.prefill(rec, nid, "The hangar holds 142 cleared staff.", who="R. Diaz")
check("a fact opens the wall's form with the words in it, its source the note", pre["value"] == "The hangar holds 142 cleared staff."
      and pre["label"] == "" and pre["source"] == f"From Site visit call, added by R. Diaz, {TODAY}", pre)
check("... and nothing is on the wall yet", not WT.items(rec) and "truth" not in sent())
tid = WT.add(rec, "Cleared staff", "142", "Number", source=pre["source"]); w = NS.truth(rec, nid, tid, "The hangar holds 142 cleared staff.", who="R. Diaz")
check("saved, the note says so", w and "truth" in sent())

# ---- changed since, send again
check("nothing changed since", not any(NS.changed(rec, e) for e in NS.of_note(rec, nid)))
NB.edit(rec, nid, text=WORDS.replace("ten days", "twelve days"))
by = {e["id"]: NS.changed(rec, e) for e in NS.of_note(rec, nid)}
check("the note changed: what was sent did not, and only what no longer matches is marked", by[s1] and by[c] and not by[q] and not by[w] and by[long]
      and NS.by_section(rec)["3.1 Access"][0]["text"] == "Badges take ten days.", by)
s2 = NS.again(rec, s1, "Badges take twelve days.", who="R. Diaz")
check("sent again: the new words, once", [x["text"] for x in NS.by_section(rec)["3.1 Access"]] == ["Badges take twelve days."] and ST.get(rec, s1) is None and not NS.changed(rec, ST.get(rec, s2)))
long2 = NS.again(rec, long, who="R. Diaz")
check("a whole note sent again takes its words now", "twelve days" in rec.data["tasks"][-1]["notes"] and len(rec.data["tasks"]) == 2 and long2)

# ---- take back
check("taken back: the section no longer has it", NS.take_back(rec, s2) == "gone" and "3.1 Access" not in NS.by_section(rec))
check("... a question nobody touched goes", NS.take_back(rec, q) == "gone" and not CQ.items(rec))
rec.update_task(rec.data["tasks"][0]["id"], owner="A. Lee")
check("... a task somebody has taken up stays", NS.take_back(rec, t) == "stays" and rec.data["tasks"][0]["title"] == "Order the badges" and ST.get(rec, t) is None)
check("... the deliverable's line goes", NS.take_back(rec, d1) == "gone" and not DL.get(rec, did)["discussion"])
check("... our question is a note again", NS.take_back(rec, qs) == "gone" and not NB.get(rec, nid)["question"])
WT.update(rec, tid, value="150")
check("... a fact changed on the wall stays there", NS.take_back(rec, w) == "stays" and WT.get(rec, tid)["value"] == "150")
check("taking back twice does nothing", NS.take_back(rec, w) == "")

# ---- a deleted note
NB.edit(rec, nid, name="Site visit, second call"); keep = NS.send(rec, nid, "section:3.1 Access", who="R. Diaz")
NB.edit(rec, nid, name="Badge call"); check("a renamed note is named as it is now", NS.source(rec, ST.get(rec, keep)).startswith("From Badge call,"))
NB.delete(rec, nid); rec = R.Record(eff)
check("deleted: what was sent stays, with the note's name", [x["line"] for x in NS.by_section(rec)["3.1 Access"]] == [f"From Badge call, added by R. Diaz, {TODAY}"], NS.by_section(rec))

# ---- where a section's notes show
import kickoff as KO
import matrixdesign as MD
import qaanswers as QA
import sectionnotes as SN
import setupdoc as SD
line = NS.lines(rec)["3.1 Access"][0]
check("one line for a cell, whatever the note's lines", line.startswith("From Badge call, added by R. Diaz, ") and "\n" not in line and "share a badge?" in line, line)
check("a row brought back from Excel is matched without it", QA.own_words("Badge every visitor.\n" + line) == "Badge every visitor.")
check("the section's own panel lists it; the note is gone, so there is none to open", [(c["key"], c["nid"]) for c in SN.context(rec, "3.1 Access")] == [("sent:" + keep, "")], SN.context(rec, "3.1 Access"))
bins = SD.review_bins(eff)
check("the setup document is given it", bins["notes"] == NS.lines(rec), bins)
inside = NB.add(rec, "Ours only: the price is thin", who="A. Lee"); rec.add_note("Pointed here before", on="section", on_id="3.1 Access", label="3.1 Access")
check("what was not sent never gets there", "Ours only" not in str(SD.review_bins(eff)["notes"]) and "Pointed here" not in str(SD.review_bins(eff)["notes"]))
import compliance as C
from docx import Document
M = C.Matrix(os.path.join(eff, "m.xlsx")); M.outline = C.parse_outline("1 Access\n1.1 Badges\n1.2 Gates\n1.3 Parking")
labs = [C.outline_label(o) for o in M.outline]
for i, text, at in (("R1", "The offeror shall badge every visitor.", labs[1]), ("R2", "The offeror shall log each badge.", labs[1]), ("R3", "The offeror shall staff the gates.", labs[2])):
    M.items.append({"id": i, "text": text, "section": "L.4", "decision": "Keep", "map": at, "lm": "L", "file": "RFP.pdf", "loc": "RFP.pdf (p.3)"})
rec = R.Record(eff); g = NB.add(rec, "Gate 3 is closed on Fridays.", name="Site visit call")
for lab in labs[1:]:
    NS.send(rec, g, "section:" + lab, who="R. Diaz")
says = f"From Site visit call, added by R. Diaz, {TODAY}: Gate 3 is closed on Fridays."
ctx = {"notes": NS.lines(rec)}
rows = {r[0]: r for r in MD.rows(M, MD.default(), ctx)[1]}
check("the matrix, a row for each section: its content, then the note on its own line", rows["1.1 Badges"][5].endswith("\n" + says) and "badge every visitor" in rows["1.1 Badges"][5]
      and rows["1.3 Parking"][5] == says, rows)
ds = MD.default("sentences"); at = [c["key"] for c in ds["columns"]].index("text")
cells = [r[at] for r in MD.rows(M, ds, ctx)[1]]
check("a row for each piece: once in each section, an empty section too", [c.count(says) for c in cells] == [1, 0, 1, 1], cells)
check("without the effort's notes the rows are as before", not any(says in str(c) for r in MD.rows(M, ds, {})[1] for c in r))
pack = KO.section_pack(rec, M, labs[1])
check("the author's packet has it", [(x["text"], x["line"]) for x in pack["notes"]] == [("Gate 3 is closed on Fridays.", says.split(": Gate")[0])] and KO.count(pack)["notes"] == 1)
import authorpacket as AP
roles = {"lead": [labs[1]], "with": []}
before = AP.signature(rec, M, "Dana Ruiz", roles); NS.send(rec, NB.add(rec, "Bring two IDs.", name="Gate call"), "section:" + labs[1], who="R. Diaz")
now = AP.signature(rec, M, "Dana Ruiz", roles)
check("a note sent after the packet went out is a reason for the next one, which says so", AP.changes(before, now) == [f"{labs[1]}: the notes for it changed."], AP.changes(before, now))
old = {"due": now["due"], "calls": [], "sections": {labs[1]: {k: v for k, v in now["sections"][labs[1]].items() if k != "notes"}}}
NS.take_back(rec, NS.by_section(rec)[labs[1]][1]["id"]); NS.take_back(rec, NS.by_section(rec)[labs[1]][0]["id"])
check("... a packet from an earlier version is not sent again for nothing", AP.changes(old, AP.signature(rec, M, "Dana Ruiz", roles)) == [])
NS.send(rec, g, "section:" + labs[1], who="R. Diaz")
check("... and so has Everything for this section", dict(KO.panel_groups(pack))["Notes for this section"] == [says])
os.makedirs(os.path.join(eff, "setup")); paths = SD.export(M, os.path.join(eff, "setup"), bins=SD.review_bins(eff)); body = "\n".join(p.text for f in paths for p in Document(f).paragraphs)
check("the setup document has the line in each section, and nothing that was not sent", body.count(says) == 3 and "Ours only" not in body and "Pointed here before" not in body, body)
asked = NB.add(rec, "Who holds the gate key?", name="Gate key", question=True); sid = NS.send(rec, asked, "question", who="R. Diaz")
check("a note that was a question before it was sent is one after it is taken back", NS.take_back(rec, sid) == "gone" and NB.get(rec, asked)["question"])
import deliverables as DL
did = DL.add(rec, "Volume IV", "Volume"); sid = NS.send(rec, asked, "deliverable:" + did, who="R. Diaz"); real = DL.get; DL.get = lambda *a: None
check("sent again to a deliverable that is gone: nothing is taken back", sid and NS.again(rec, sid, who="R. Diaz") is None and ST.get(rec, sid) is not None)
DL.get = real
print(f"{'PASS' if not bad else 'FAIL'}: {ok}/{ok + bad}")
sys.exit(1 if bad else 0)
