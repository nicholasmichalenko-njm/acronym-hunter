"""4.125.1 (a fix to 4.125.0, AC5 of claude/stationkeeper-acronyms-direction.md): two volumes whose drafts have the same
file name never share a check on the Submission Check's Figures and meanings line, and a graphic's kept check shows only on
its own Graphics row and version. Fictional content (Kestrel)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import acrchecks as AK, acrgraphic as AGR, finalcheck as FC

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def snap(vol, only_fig):
    rep = {"use": {"KGS": 1}, "first_at": {"KGS": {"para": 2, "head": "1.1"}},
           "figures": {"use": {only_fig: 1} if only_fig else {}, "where": {only_fig: ["Figure 2-1"]} if only_fig else {},
                       "unread": [], "info": {}}}
    return dict(AK.snapshot(rep, os.path.join("C:\\efforts", vol, "Draft.docx")), volume=vol)


one, two = snap("Volume 1", "KDL"), snap("Volume 2", "")
ctx = {"acr_checks": {"Draft.docx": [one, two]}, "acr_listed": {"KGS": "Kestrel Ground Segment", "KDL": "Kestrel Data Link"}}
docx = os.path.join("C:\\efforts", "Volume 2", "Draft.docx")
ln = FC.acr_figure_lines(docx, ctx, "Volume 2")[0]
check("Volume 2 reads its own check, not Volume 1's", ln["status"] == FC.PASS and "KDL" not in ln["detail"], ln)
ln = FC.acr_figure_lines(os.path.join("C:\\efforts", "Volume 1", "Draft.docx"), ctx, "Volume 1")[0]
check("Volume 1 reads its own check (KDL only in a figure)", ln["status"] == FC.FAIL and "KDL" in ln["detail"], ln)
ln = FC.acr_figure_lines(docx, ctx, "Vol 2 Technical")[0]
check("two checks of that file name and no volume of this name: a person looks, nothing is lent",
      ln["status"] == FC.HUMAN and "Two volumes" in ln["detail"], ln)
ln = FC.acr_figure_lines(docx, dict(ctx, acr_checks={"Draft.docx": [two]}), "Vol 2 Technical")[0]
check("one check of that file name: it is the volume's", ln["status"] == FC.PASS, ln)
ln = FC.acr_figure_lines(docx, dict(ctx, acr_checks={"Draft.docx": two}), "Volume 2")[0]
check("4.125.0's form (one check by file name) still reads", ln["status"] == FC.PASS, ln)


class WS(dict):
    def set(self, k, v):
        self[k] = v


ws = WS()
r = {"file": "ground_segment.pptx", "at": "2026-12-05T10:00:00", "how": "exact", "terms": {"KZQ": 1},
     "not_listed": ["KZQ"], "differ": [], "unread": False}
AGR.keep(ws, r, "doc:a1", "2")
got = AGR.kept(ws)
row = {"kind": "file", "id": "doc:a1", "file": "ground_segment.pptx", "version": "2"}
check("its own row and version show the check", AGR.for_row(got, row) and AGR.for_row(got, row)["not_listed"] == ["KZQ"])
check("a newer version says an earlier one was checked", AGR.for_row(got, dict(row, version="3")) == "earlier")
check("another file of the same name shows nothing", AGR.for_row(got, dict(row, id="doc:b7")) is None)
check("a file renamed on its row shows nothing", AGR.for_row(got, dict(row, file="ground_segment_v2.pptx")) is None)
check("still found by its file name for reading", got.get("ground_segment.pptx", {}).get("not_listed") == ["KZQ"])

print(f"ACR SAME 41251 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
