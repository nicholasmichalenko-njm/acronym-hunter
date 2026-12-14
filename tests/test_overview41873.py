"""4.187.3 (claude/stationkeeper-overview-direction.md, "Walk 1", OV5; his "Start OV5", 2026-12-13 18:39 MT): a topic's
kind (Topic, Action, Decision) is set and kept in the app and in the workbook; the calendar names a review, orals, a
milestone and other dates by their own kind, not Meeting; Questions due shows once when the calendar has it and
Customer information holds the same day. Fictional data only (the Kestrel set)."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import effortbook as EB, effortcal as EC, effortrec as R, effortstate as ES, meetings as MT, overview as OV, workspace as W
import custinfo as CI

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


d = os.path.join(tmp, "one"); os.makedirs(d)
LST = os.path.join(d, "Kestrel_Effort_List.xlsx")
ws = W.Workspace(os.path.join(d, "appdata"), "Kestrel"); os.makedirs(ws.root, exist_ok=True)
rec = R.Record(ws.root)
m1 = MT.add_meeting(rec, "Kickoff", "2026-12-16")
rec = R.Record(ws.root)

# ------------------------------------------------------------------ a topic's kind
check("the kinds a topic can be: Topic, Action, Decision", MT.KINDS == ("Topic", "Action", "Decision"))
ta = MT.add_topic(rec, m1, "Send the outline to the authors", kind="Action")
td = MT.add_topic(R.Record(ws.root), m1, "We bid as prime", kind="Decision")
tt = MT.add_topic(R.Record(ws.root), m1, "Who signs the forms")
tx = MT.add_topic(R.Record(ws.root), m1, "Something odd", kind="Maybe")
rec = R.Record(ws.root)
check("a topic added with its kind keeps it", MT.topic(rec, m1, ta)["kind"] == "Action" and MT.topic(rec, m1, td)["kind"] == "Decision")
check("... with none it is a Topic, and a word not on the list is a Topic", MT.topic(rec, m1, tt)["kind"] == "Topic"
      and MT.topic(rec, m1, tx)["kind"] == "Topic")
check("a topic's kind can be changed", MT.update_topic(rec, m1, tt, kind="Decision") and MT.topic(R.Record(ws.root), m1, tt)["kind"] == "Decision")
check("... and not to a word off the list", MT.update_topic(R.Record(ws.root), m1, tt, kind="Later") and MT.topic(R.Record(ws.root), m1, tt)["kind"] == "Decision")
BOOK = EB.book_path(LST, "Kestrel")
n = 0
while n < 6 and EB.tick(ws, LST, "Kestrel", who="pat") is not None:
    n += 1
wb = openpyxl.load_workbook(BOOK); rs = list(wb["Topics"].iter_rows(values_only=True)); wb.close()
rows = {r[rs[0].index("Topic")]: r[rs[0].index("Kind")] for r in rs[1:]}
check("the workbook shows each topic's kind as the app set it", rows.get("Send the outline to the authors") == "Action"
      and rows.get("We bid as prime") == "Decision" and rows.get("Who signs the forms") == "Decision", rows)

# ------------------------------------------------------------------ the calendar's words
rec = R.Record(ws.root)
for kind, title, day in (("Review", "Red team review", "2027-01-05"), ("Orals", "Orals rehearsal", "2027-01-11"),
                         ("Milestone", "Outline frozen", "2026-12-23"), ("Other", "Badge pickup", "2026-12-21"),
                         ("Meeting", "Weekly sync", "2026-12-22")):
    EC.add_entry(rec, kind=kind, date=day, title=title)
    rec = R.Record(ws.root)
today = datetime.date(2026, 12, 14)
got = {t.split(" (")[0]: w for _d, _wh, w, t in OV.dates(rec.calendar(), today)}
check("Overview's dates name a review, orals, a milestone and other by their kind",
      got.get("Red team review") == "Review" and got.get("Orals rehearsal") == "Orals" and got.get("Outline frozen") == "Milestone"
      and got.get("Badge pickup") == "Other" and got.get("Weekly sync") == "Meeting", got)

# ------------------------------------------------------------------ Questions due once
CI.set_fact(rec, "Questions due", "2026-12-18", who="Pat Lee", replace=True)
rec = R.Record(ws.root)
ex = ES.cal_extra_of(rec, [])
check("with no calendar entry, Customer information's Questions due is on the calendar", [x[1] for x in ex] == ["questions"], ex)
EC.add_entry(rec, kind="Questions due", date="2026-12-18", title="Questions to the Contracting Officer")
rec = R.Record(ws.root)
ex = ES.cal_extra_of(rec, [])
cal = rec.calendar(extra=ex)
q = [t for k, t in cal.get(datetime.date(2026, 12, 18), []) if k == "questions"]
check("with a calendar entry on the same day, Questions due shows once", q == ["Questions to the Contracting Officer"], q)
EC.add_entry(rec, kind="Questions due", date="2026-12-11", title="Early questions")
rec = R.Record(ws.root)
for e in list(rec.data["events"]):
    if e["title"] == "Questions to the Contracting Officer":
        EC.remove_event(rec, e["id"]); rec = R.Record(ws.root)
ex = ES.cal_extra_of(rec, [])
check("... an entry on another day leaves the fact's day shown", [x[0] for x in ex if x[1] == "questions"] == [datetime.date(2026, 12, 18)], ex)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
