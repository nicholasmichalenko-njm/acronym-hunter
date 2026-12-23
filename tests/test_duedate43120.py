"""4.312.0 (UF-1, G3 of claude/stationkeeper-user-flows.md): one due date everywhere. The date the customer's documents
give is shown as read until a person confirms it; the effort's own date always wins, and a newer date in an amendment is
named beside it. Fictional (Kestrel)."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import docversions as DV
import duedate as DD
import effortrec as R
import effortsummary as ES
import kickoff as KO
import postsub as PS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def S(*lines):
    return [{"s": "", "t": "", "x": x, "l": f"para {i}"} for i, x in enumerate(lines, 1)]


tmp = tempfile.mkdtemp()
root = os.path.join(tmp, "Kestrel"); os.makedirs(root)
f1 = os.path.join(tmp, "rfp.docx"); open(f1, "wb").write(b"one")
f2 = os.path.join(tmp, "rfp2.docx"); open(f2, "wb").write(b"two")

rec = R.Record(root)
x = DD.of(rec)
check("nothing read, nothing set: no date", (x.iso, x.read, x.text, x.date) == ("", False, "", None), x)
check("... and no library is made by looking", not os.path.exists(os.path.join(root, "documents")))

lib = DV.Library(os.path.join(root, "documents")).load()
doc, _v = lib.add(f1, S("Proposals are due no later than January 15, 2027, 2:00 p.m. Mountain Time."), doc_name="Kestrel RFP",
                  when="2026-10-02T09:00")
x = DD.of(rec)
check("the documents' date, marked as read", x.iso == "2027-01-15T14:00" and x.read and x.zone == "MT" and x.date == datetime.date(2027, 1, 15), x)
check("... with the sentence and the document it came from", "Proposals are due" in x.sentence and x.doc == "Kestrel RFP", x)
check("... said as read in words", x.words == "Jan 15, 2027, 2:00 p.m. MT (read, not confirmed)", x.words)
check("the record itself is not written by reading", rec.data["due"] == "")

check("After Submission counts from it", PS.base_date(rec) == datetime.date(2027, 1, 15), PS.base_date(rec))
check("what goes to authors says it was read", KO.dates(rec)[0] == ("Proposal due", "Jan 15, 2027, 2:00 p.m. MT (read, not confirmed)"), KO.dates(rec))

lib.add(f2, S("Proposals are due no later than January 22, 2027, 2:00 p.m. Mountain Time."), doc_id=doc["id"], when="2026-10-14T09:00")
check("an amendment moves the date that was only read", DD.of(rec).iso == "2027-01-22T14:00", DD.of(rec))

rec.set_due("2027-01-15T14:00", "MT")
x = DD.of(rec)
check("a date a person set wins, and is not marked", x.iso == "2027-01-15T14:00" and not x.read and x.words == "Jan 15, 2027, 2:00 p.m. MT", x)
check("... and the date the documents say now is named beside it", x.now_iso == "2027-01-22T14:00" and x.now_words == "Jan 22, 2027, 2:00 p.m. MT", x)
rec.set_due("2027-01-22T14:00", "MT")
check("the same date in both: nothing beside it", DD.of(rec).now_iso == "", DD.of(rec))

rec.set_due("", "")
check("rows already read are used as they are", DD.of(rec, rows=[]).iso == "" and
      DD.of(rec, rows=[{"kind": "Due", "key": "Due | Proposal", "subject": "Proposal", "value": "March 3, 2027", "sentence": "s", "doc": "d"}]).iso.startswith("2027-03-03"))
check("a due date with no year or day the app can read is not a date", DD.of(rec, rows=[{"kind": "Due", "key": "Due | Proposal", "subject": "Proposal",
      "value": "in two weeks", "sentence": "s", "doc": "d"}]).iso == "")
check("a date with no time written keeps no time (5:00 p.m. is not made up)", DD.of(rec, rows=[{"kind": "Due", "key": "Due | Proposal", "subject": "Proposal",
      "value": "March 3, 2027", "sentence": "s", "doc": "d"}]).iso == "2027-03-03")

# the efforts list (Home), which reads each effort without opening it
import effort as E
import workspace as W
path = os.path.join(tmp, "Osprey", "Osprey_Effort_List.xlsx"); os.makedirs(os.path.dirname(path))
L = E.EffortList(path, "Osprey"); L.pending = True; L.save()
droot = W.data_dir_for(path); os.makedirs(droot, exist_ok=True); R.Record(droot).save()
now = datetime.datetime(2027, 1, 5, 9, 0)
check("an effort with no date and no documents says none", ES.summary("Osprey", {"path": path}, now)["days"] is None)
lib2 = DV.Library(os.path.join(droot, "documents")).load()
lib2.add(f1, S("Proposals are due no later than January 15, 2027, 2:00 p.m."), doc_name="Osprey RFP", when="2026-10-02T09:00")
s = ES.summary("Osprey", {"path": path}, now)
check("Home counts the days to the date that was read", s["days"] == 10 and s["due"] == "2027-01-15T14:00", (s["days"], s["due"]))

print(f"{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
