"""4.141.2: the exported acronym list (Nicholas 2026-12-06 23:01 MT): every term added to the effort list is in it, and a
definition nobody picked is blank ("if no definition was picked, I don't want there to be any text that says 2 meaning:
.... 3 meanings:.... Just needs to be blank"). Fictional Kestrel terms only."""
import os, sys, tempfile, types, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AH_TEST"] = "1"
import openpyxl
import acrsay as S
import acrrules as R, effort as E

checks = []
def check(name, ok, got=None):
    checks.append(bool(ok)); print(("ok    " if ok else "FAIL  ") + name + ("" if ok else f"   {got!r}"))

check("a stand-in is blank: several to choose from", S.exported("MULTIPLE (2 meanings) - Choose: Kestrel Alpha OR Kestrel Beta") == ""
      and S.exported("MULTIPLE (3 client meanings) - Choose: A OR B OR C") == "")
check("... none on record, the omit list's mark, a choose status", all(S.exported(x) == "" for x in
      ("[Not in Database — Definition omitted]", "(on the omit list)", "CHOOSE DEFINITION", "No definition on record", "", None)))
check("a real definition is kept as it is", S.exported("Kestrel Ground Station") == "Kestrel Ground Station")
check("every meaning kept (Keep all) is listed", S.exported("MULTIPLE: Kestrel Alpha | Kestrel Beta") == "Kestrel Alpha\nKestrel Beta")   # 4.187.10: each on its own line

tmp = tempfile.mkdtemp()
L = E.EffortList(os.path.join(tmp, "Kestrel_Effort_List.xlsx"), "Kestrel")
L.add_or_update("KGS", Definition="Kestrel Ground Station", Status="In the list")
L.add_or_update("KMT", Definition="MULTIPLE (2 meanings) - Choose: Kestrel Main Tower OR Kestrel Mast", Status="In the list")
L.add_or_update("KNX", Definition="[Not in Database — Definition omitted]", Status="In the list")
L.add_or_update("KAW", Definition="Kestrel Aware", Status="In the list")
L.add_or_update("KZZ", Definition="", Status="Not a term")
fake = types.SimpleNamespace(effort=L, efforts={"Kestrel": {}}, results={"KAW": {"known": True}})
fake._list_rows = types.MethodType(R.AcronymRules._list_rows, fake)
made = R.AcronymRules.export_effort_lists(fake, folder=tmp, scope="whole") or []
xp = [m for m in made if m.endswith(".xlsx")]
ws = openpyxl.load_workbook(xp[0])["Acronym list"] if xp else None
got = {r[0]: r[1] for r in ws.iter_rows(min_row=2, values_only=True)} if ws else {}
check("every term added to the effort list is exported, a known one too; Not a term is not",
      set(got) == {"KGS", "KMT", "KNX", "KAW"}, sorted(got))
check("the Excel list: no pick is blank, a pick is kept",
      not got.get("KMT") and not got.get("KNX") and got.get("KGS") == "Kestrel Ground Station", got)
docx = [m for m in made if m.endswith(".docx")]
xml = zipfile.ZipFile(docx[0]).read("word/document.xml").decode("utf-8") if docx else ""
check("the Word list has no meanings text and no stand-in", xml and "meanings" not in xml and "MULTIPLE" not in xml
      and "Not in Database" not in xml and "Kestrel Ground Station" in xml and ">KMT<" in xml)
check("the saved effort list is not changed", L.rows["KMT"]["Definition"].startswith("MULTIPLE ("))
check("lists to submit (definitions only) leave a stand-in out",
      {r["Term"] for r in fake._list_rows(True)} == {"KGS", "KAW"}, [r["Term"] for r in fake._list_rows(True)])

print(f"\n{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
