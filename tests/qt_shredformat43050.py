"""4.305.0 (SF-3), offscreen: a formatting rule is marked in Shred's menu (no window), with Use and Keep; the effort's
Formatting opens on What the Customer Requires, titled with the effort's name; the matrix has a Formatting group and its
export a Formatting sheet, and none of it is counted or assigned. Fictional (Kestrel)."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "qt_notconfirmed43030.py"), encoding="utf-8").read()
exec(compile(src[:src.index("fmt = [it for it in rows()")], __file__, "exec"))      # the same effort, read the same way
import custreq as CR, effortformat as EFM, goesto as GT
import docversions as DV, openpyxl
from PySide6.QtWidgets import QDialog
QDialog.exec = lambda self: (_ for _ in ()).throw(AssertionError("a window opened"))


def rule(sub):
    return next((x for x in CR.for_ws(cfg, w.ws, pg.R.M) if x["subject"] == sub), None)


fmt = [it for it in rows() if FT.only(it["text"])]
for it in fmt:
    pg.sg = dict(pg.sg or {}); pg.sg[it["id"]] = dict(SG.suggest(pg.R.M, it), state="shown")
font = next(x for x in fmt if ("Format", "Font") in [r[:2] for r in FT.find(x["text"])])
marg = next(x for x in fmt if "margins" in x["text"])
EFM.set_value(cfg, w.ws, "body_size", 11)

# ------------------------------------------------------------------ the menu
pg.select(font["id"]); settle(); f = bar()
shown = " ".join(x.text() for x in f.fmt_lines)
check("the rule is read into its parts, beside what Kestrel uses", "Body text" in shown and "12-point" in shown and "Kestrel uses now" in shown and "11 pt" in shown, shown)
check("not met: Use and Keep, and no plain Confirm", f.use is not None and f.use.text().startswith("Use 12 pt") and f.use.text().endswith("for Kestrel")
      and f.keep is not None and f.keep.text().startswith("Keep 11 pt") and f.keep.text().endswith("Flag It") and f.take is None,
      (f.use and f.use.text(), f.keep and f.keep.text()))
from skqt import comppass as CP
CP.enter(pg); settle()
check("Enter does not choose for him", rule("Font") is None and EFM.get(cfg, w.ws, "body_size")["shown"] == 11)
f = bar(); f.keep.click(); settle()
check("Keep: the rule is filed, not met, and 11 stays", rule("Font")["status"] == CR.NOT_MET and EFM.get(cfg, w.ws, "body_size")["shown"] == 11, rule("Font"))
pg.select(font["id"]); settle(); f = bar()
check("marked: it says so, and Use is still there", f.goes_to.text() == "Goes to: Formatting" and f.use is not None and f.keep is None and f.unmark is not None
      and f.options["format"].isChecked() and f.show.text() == "Show in Formatting")
f.use.click(); settle(); pg.select(font["id"]); settle(); f = bar()
check("Use: Kestrel takes 12 pt, and it is met", EFM.get(cfg, w.ws, "body_size")["shown"] == 12 and rule("Font")["status"] == CR.MET and f.use is None)
f.unmark.click(); settle()
check("Take the Mark Off: the rule goes, the value stays", rule("Font") is None and EFM.get(cfg, w.ws, "body_size")["shown"] == 12
      and CM.marks(pg.R.M).get(font["id"]) != GT.FORMATTING and "format" not in (pg.marks.get(font["id"]) or []))
pg.select(marg["id"]); settle(); f = bar()
check("a rule already met has one button, Confirm", f.take is not None and f.take.text() == "Confirm" and f.use is None and f.keep is None)
check("... and Enter takes it", CP.enter(pg) and rule("Margins")["status"] == CR.MET)
settle()
other = next(x for x in rows() if not FT.find(x["text"]) and not CM.kinds_of(x))
pg.select(other["id"]); settle(); bar()
check("a sentence with no value asks in the menu, with no window", SM.pick(pg, "format") == "ask")
settle(); f = pg.sel_bar
f.fmt_what.setCurrentIndex(f.fmt_what.findData("Line spacing")); f.fmt_value.setText("double-spaced"); CP.enter(pg); settle()
check("... Enter files what was typed, from that piece", rule("Line spacing") and rule("Line spacing")["sid"] == other["id"] and pg._fmt_ask is None, rule("Line spacing"))
pg.select(font["id"]); settle(); SM.pick(pg, "format"); settle()
check("the option picked by hand files it and changes no value", rule("Font") is not None and EFM.get(cfg, w.ws, "body_size")["shown"] == 12)

# ------------------------------------------------------------------ the effort's Formatting page
DV.Library(w.ws.p("documents")).add(PDFS[0], DV.snapshot("Section_L_print.pdf", A.typed_chunks(PDFS[0])), doc_name="Section L", who="tester")
EFM.set_value(cfg, w.ws, "body_size", 11)
w.rail_go("prodstd"); settle(); ep = w.effortfmt_page
check("Formatting in the menu opens the effort's page, titled Kestrel Formatting", w.stack.currentWidget() is ep and w.page_title.text() == "Kestrel Formatting"
      and w.step_btns["prodstd"].isChecked(), w.page_title.text())
check("the bar names the Global set Kestrel starts from (4.333.0)", w.std_bar.isVisible() and w.std_bar.b_from.text() == "Starts from the Global set Efforts" and w.std_bar.side() == "effort")
sts = [x["status"] for x in ep.cr_rows]
check("it opens on What the Customer Requires, what is not met first", ep.cr_card.isVisible() and ep.cr_card.mapTo(ep, ep.cr_card.rect().topLeft()).y() < 160
      and sts == sorted(sts, key=CR.ORDER.get) and sts[0] == CR.NOT_MET and CR.READ in sts, sts)
tb = ep.cr_table
check("the columns fit their words and the page scrolls, not the table", all(tb.columnWidth(c) > 60 for c in (0, 2, 4, 5)) and tb.columnWidth(5) < 420
      and tb.height() >= tb.verticalHeader().length(), [tb.columnWidth(c) for c in range(6)])
check("the count line", re.match(r"\d+ rules found\. 2 not met\. \d+ read, not confirmed\.", ep.cr_count.text()), ep.cr_count.text())
k = rule("Font")["key"]; ep.cr_buttons[k]["use"].click(); settle()
check("Use on a row sets the value and settles it", EFM.get(cfg, w.ws, "body_size")["shown"] == 12 and next(x for x in ep.cr_rows if x["key"] == k)["status"] == CR.MET
      and not ep.cr_buttons[k])
r = next(x for x in ep.cr_rows if x["status"] == CR.READ)
b = ep.cr_buttons[r["key"]]; (b.get("confirm") or b.get("keep")).click(); settle()
check("Confirm on a row the app read", next(x for x in ep.cr_rows if x["key"] == r["key"])["status"] != CR.READ)
from skqt.custreqview import show_piece
check("From opens the sentence in Shred", show_piece(ep, font["id"]) and w.stack.currentWidget() is pg and pg.selected()[0]["id"] == font["id"])
w.rail_go("prodstd"); settle(); w.std_bar.open_from(); settle()
check("that link opens the Global set's Formatting", w.stack.currentWidget() is w.pages["setfmt"] and w.std_bar.side() == "shared")
w.std_bar.open_tab("styles"); settle(); w.std_bar.open_tab("prodstd"); settle()
check("... and it stays there while the set is in view", w.stack.currentWidget() is w.pages["setfmt"] and w.std_bar.side() == "shared")
w.rail_go("prodstd"); settle()
check("... and the menu's Formatting is Kestrel's again", w.stack.currentWidget() is ep and w.std_bar.side() == "effort")

# ------------------------------------------------------------------ the matrix
before = pg.R.M.counts()
w.go("matrix"); settle(); mp = w.matrix_page
n = len(mp.fmt_rows)
check("the matrix has a Formatting group", mp.fmt_table.isVisible() and n == mp.fmt_table.rowCount() >= 4 and "None of these is a section to write" in mp.fmt_note.text())
check("... none of it is a piece, a count or a row of the matrix", pg.R.M.counts() == before and not any(x.get("id") == font["id"] for x in mp._shown)
      and not CM.kinds_of(item(font["id"])))
out = os.path.join(tmp, "m.xlsx"); res = mp.export(out)
wb = openpyxl.load_workbook(out)
sh = wb["Formatting"]
check("the export has them on a sheet of their own", sh.max_row == n + 2 and [c.value for c in sh[2]][:4] == ["From", "Rule", "The effort uses", "Status"]
      and not any("Kestrel uses" in str(c.value) for c in wb["Compliance Matrix"][4]))
import matrixversions as MV
check("... and bringing the workbook back reads no change from it", not (MV.compare(pg.R.M, out, mp.d, w.effort_path) or {}).get("changes"))
mp.opened = None
from skqt import matrixformat as MF
MF.opened(mp, 0, 1); settle()
check("a rule opens Formatting", w.stack.currentWidget() is ep)

print(f"QT SHRED FORMAT {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
