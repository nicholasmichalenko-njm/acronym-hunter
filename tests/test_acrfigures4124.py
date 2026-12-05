"""4.124.0 (AC4 of claude/stationkeeper-acronyms-direction.md): what changed inside a figure between two checks of a
volume (terms added or gone, a new figure, a figure gone), a figure whose words could not be read said at every check,
and the Graphics register's rows for our figures with their Acronyms mark filled from the last check (the terms, how many
are not in the list, Could not read). Fictional content (Kestrel)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import acrchecks as AK, graphiclog as GL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def snap(figs, unread=(), text=()):
    rep = {"use": {t: 1 for t in text}, "first_at": {t: {"para": 2, "head": "1.1"} for t in text},
           "figures": {"use": {t: 1 for f in figs.values() for t in f}, "where": {}, "unread": list(unread),
                       "info": {**{lab: {"how": "exact", "hash": "h" + lab} for lab in figs}, **{lab: {"how": "unread", "hash": ""} for lab in unread}}}}
    for lab, ts in figs.items():
        for t in ts:
            rep["figures"]["where"].setdefault(t, []).append(lab)
    return AK.snapshot(rep, "Tech.docx")


a = snap({"Figure 3-2 (G012)": ["KGS", "KPO"], "Figure 3-3": ["KDL"]}, text=["KPO", "KGS", "KDL"])
b = snap({"Figure 3-2 (G012)": ["KGS", "KTV"], "Figure 3-4": ["KRL"]}, unread=["Figure 3-5"], text=["KPO", "KGS", "KDL"])
got = AK.changes(a, b, {"KGS": "Kestrel Ground Segment", "KPO": "Kestrel Program Office"})
fig = {r["term"]: r["said"] for r in got if r["kind"] == AK.FIG_CHANGED}
check("Changed in a figure: terms added and gone, by the figure's name and Graphic ID",
      fig.get("Figure 3-2 (G012)") == "Changed in Figure 3-2 (G012): added KTV; gone KPO.", fig)
check("... a new figure with terms", fig.get("Figure 3-4") == "A new figure, Figure 3-4, uses KRL.", fig)
check("... a figure gone that had terms", fig.get("Figure 3-3") == "Figure 3-3 is no longer in the draft (it used KDL).", fig)
check("Could not read: said by the figure's name", [r["term"] for r in got if r["kind"] == AK.UNREAD] == ["Figure 3-5"], got)
check("... said at a volume's first check too", [r["kind"] for r in AK.changes(None, b) if r["kind"] == AK.UNREAD] == [AK.UNREAD])
check("an unchanged figure says nothing", not [r for r in AK.changes(a, a) if r["kind"] == AK.FIG_CHANGED])
rows = GL.figure_rows({"Volume I": b}, {"KGS", "KPO"})
by = {r["name"]: r for r in rows}
check("the Graphics register lists each figure of our drafts", set(by) == {"Figure 3-2 (G012)", "Figure 3-4", "Figure 3-5"}, sorted(by))
check("... its Acronyms mark from the check: how many not in the list", by["Figure 3-2 (G012)"]["acros"] == "1 not in the list: KTV"
      and by["Figure 3-2 (G012)"]["acros_state"] == "decide", by["Figure 3-2 (G012)"])
check("... Could not read: check by eye", by["Figure 3-5"]["acros"] == "Could not read: check by eye" and not by["Figure 3-5"]["words_ok"])
check("... in our drafts, by volume and draft", by["Figure 3-4"]["where"] == "Volume I (Tech.docx)" and by["Figure 3-4"]["side"] == "ours")
rows = GL.figure_rows({"Volume I": b}, {"KGS", "KTV", "KRL"}, done={by["Figure 3-4"]["keys"][0]})
by = {r["name"]: r for r in rows}
check("... every term in the list: In the list; swept by hand: Swept", by["Figure 3-2 (G012)"]["acros"] == "In the list: KGS, KTV"
      and by["Figure 3-4"]["acros"] == "Swept", by)
check("the register's rows take the figures", any(r["kind"] == "figure" for r in GL.rows(None, figures=rows)))
n = sum(checks)
print(f"ACRONYM FIGURES 4124 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
