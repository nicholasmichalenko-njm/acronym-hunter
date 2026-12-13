"""4.187.1 (claude/stationkeeper-overview-direction.md, "Walk 1", OV1): Overview's counts showed nothing on an effort with a
deliverable due date, because the dashboard read every calendar extra as three parts and a deliverable's (or a section's)
has four. Fictional data only (the Kestrel set)."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import effortrec as R, effortstate as ES, workspace as W
import deliverables as DV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


ws = W.Workspace(os.path.join(tmp, "appdata"), "Kestrel"); os.makedirs(ws.root, exist_ok=True)
rec = R.Record(ws.root)
today = datetime.date(2027, 1, 10)
rec.add_task("Book the orals room", owner="Lee Park", due="2027-01-05")
d = DV.add(rec, "Volume I Technical", owner="Dana Ruiz")
DV.update(rec, d["id"] if isinstance(d, dict) else d, due="2027-01-20")
rec.save()

st = ES.State(ws, rec=R.Record(ws.root), lib=None, report=None)
check("a deliverable's due date is on the calendar extras with four parts",
      any(len(x) == 4 for x in st.cal_extra()), st.cal_extra())
try:
    dash = st.dashboard(today); err = ""
except Exception as e:  # noqa: BLE001
    dash, err = None, repr(e)
check("the dashboard is worked out with a four-part extra", dash is not None, err)
check("... and counts the late task", dash is not None and dash["tasks_late"] == 1, dash and dash.get("tasks_late"))
try:
    qd = st.questions_due(today); err = ""
except Exception as e:  # noqa: BLE001
    qd, err = "error", repr(e)
check("questions due is worked out too (none known)", qd is None, err)
try:
    months = ES.status_calendar(st, today=today); err = ""
except Exception as e:  # noqa: BLE001
    months, err = None, repr(e)
check("the status report's calendar is worked out", bool(months), err)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
