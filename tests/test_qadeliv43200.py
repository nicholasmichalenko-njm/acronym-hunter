"""4.320.0 (QA-1): the questions to the customer as a deliverable, without windows: what the line on the Overview says before they are sent,
once they are sent and when answers come; a question Not Sending holds nothing open; a new question after the set was sent brings
the line back for itself only; "Questions were due" counts the customer questions, not our own open notes; Shred's line
counts those not sent, and one with the customer waits on others. Fictional (Kestrel)."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A  # noqa: F401
import custqa as Q, custqaset as S, donefacts as DF, donelist as DL, effortrec as R, effortstate as ES, docversions as DV, toollists as TL, workrecord as WR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


T = datetime.date(2026, 11, 17)
DAY = lambda n: T + datetime.timedelta(days=n)
ws = W.Workspace(os.path.join(tmp, "Kestrel"), "Kestrel")
rec = R.Record(ws.root)
says = lambda due=None, today=T: S.state(rec, due, today)["says"]

# ---- nothing yet
check("no question and no due date: nothing to show", not S.state(rec, None, T)["show"])
s = S.state(rec, DAY(3), T)
check("a due date and no question yet: it shows, quietly", s["show"] and not s["loud"] and s["says"] == "None written yet, due in 3 days", s)
check("... and is gone once that date passed with none written", not S.state(rec, DAY(-1), T)["show"])

# ---- until sent
ids = [Q.add(rec, f"Question {k}?") for k in range(1, 10)]
for i in ids[:4]:
    Q.update(rec, i, status="Approved")
s = S.state(rec, DAY(3), T)
check("until sent: how many, how many approved, the days left", s["says"] == "9 questions, 4 approved, due in 3 days" and s["loud"], s)
check("... due today, tomorrow, late, and with no date known", (says(T), says(DAY(1)), says(DAY(-2)), says(None))
      == ("9 questions, 4 approved, due today", "9 questions, 4 approved, due tomorrow", "9 questions, 4 approved, were due Nov 15",
          "9 questions, 4 approved, no due date yet"), (says(T), says(DAY(1)), says(DAY(-2)), says(None)))
check("... the deliverable's row: its name, its status and when it is due", S.state(rec, DAY(3), T)["row"]
      == {"name": "Questions to the Customer", "status": "Not sent", "due": DAY(3)}, S.state(rec, DAY(3), T)["row"])

# ---- Not Sending (call c)
check("Not Sending is a status", "Not Sending" in Q.STATUSES)
Q.update(rec, ids[8], status="Not Sending")
check("one marked Not Sending is not counted", says(DAY(3)) == "8 questions, 4 approved, due in 3 days", says(DAY(3)))
check("... and does not go out with an export of every status", ids[8] not in [q["id"] for q in Q.chosen(rec)]
      and [q["id"] for q in Q.chosen(rec, ["Not Sending"])] == [ids[8]])
check("... the summary names it", "1 not sending" in Q.summary(rec), Q.summary(rec))

# ---- the warning (the fault: it counted our own open notes)
rec.add_note("Is the oral presentation in scope?", question=True)
rec.data.setdefault("events", []).append({"id": "e1", "kind": "Questions due", "title": "Questions due", "date": DAY(-2).isoformat()}); rec.save()
st = ES.State(ws, "", None)
late = [x for x in st.past_due(T) if x[0] == "questions"]
check("Questions were due: counts the customer questions not sent", len(late) == 1 and "Nov 15" in late[0][1] and "8 not sent" in late[0][1], late)
rec = R.Record(ws.root)

# ---- Shred's line (call i)
lib = DV.Library(ws.p("documents"))
p = os.path.join(tmp, "Section L.txt"); open(p, "w").write("The Offeror shall describe its approach.")
d, _ = lib.add(p, [{"x": "The Offeror shall describe its approach."}], role="matrix"); lib.save(); TL.add(ws, "shred", [d["id"]])
line = lambda: next(x for x in DL.status("shred", DF.facts("shred", ws), WR.Record(ws))["lines"] if x["line"] == "questions")
check("Shred's line: those not sent are left", line()["left"] == 8 and not line()["wait"] and not line()["done"], line())

# ---- sent
for i in ids[:8]:
    Q.update(rec, i, status="Submitted")
for q in rec.data[Q.KEY]:
    if q.get("submitted"):
        q["submitted"] = DAY(3).isoformat()
rec.save()
s = S.state(rec, DAY(3), DAY(4))
check("sent: one quiet line", s["show"] and not s["loud"] and s["says"] == "Submitted Nov 20, waiting on answers", s)
check("... its row is Submitted", s["row"]["status"] == "Submitted", s["row"])
check("... no warning after the due date", not [x for x in ES.State(ws, "", None).past_due(DAY(9)) if x[0] == "questions"])
check("Shred's line: with the customer, it waits on others", line()["left"] == 0 and line()["wait"] == 8 and not line()["done"]
      and line()["detail"] == "8 with the customer", line())

# ---- a new question after the set was sent (call b)
n = Q.add(rec, "May résumés be in an appendix?")
s = S.state(rec, DAY(8), DAY(4))
check("a new one brings the line back, for it only", s["loud"] and s["says"] == "1 new question, none approved, due in 4 days", s)
Q.update(rec, n, status="Not Sending")

# ---- answers
import qaanswers as QA
Q.update(rec, ids[0], answer="Yes.")
QA.review(rec, "q:" + ids[0], "nothing")                 # 4.321.0: reviewed, so the line is about the rest
s = S.state(rec, DAY(3), DAY(9))
check("some answered", s["says"] == "Submitted Nov 20, 1 of 8 answered", s)
for i in ids[1:8]:
    Q.update(rec, i, answer="No change.")
    QA.review(rec, "q:" + i, "nothing")
s = S.state(rec, DAY(3), DAY(9))
check("all answered: quiet, and Shred's line is done", s["says"] == "All 8 answered" and not s["loud"] and line()["done"], (s, line()))
for q in list(Q.items(rec)):
    Q.update(rec, q["id"], status="Not Sending")
check("every question Not Sending: as none", not S.state(rec, None, T)["show"], S.state(rec, None, T))
n = sum(checks)
print(f"TEST QADELIV 43200 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
