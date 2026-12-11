"""4.178.0 (step DC2 of the Acronyms drafts design; his card P2, 2026-12-11 11:15 MT: "Drafts, one reading per draft"):
a reading is kept against a version of the draft's document. Reading a draft again replaces its reading; a newer
version's reading is added after it; Compare with names drafts as Documents does (Draft 2 of Technical Volume), and a
reading tied to no version on Documents is "An earlier reading" at the end. Checks kept before this step (one per
check) are tied to the version whose file they read, the newest kept when a version has several. Fictional terms only;
standard library checks."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
import acrchecks as AK, docversions as DVS, formats as F, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def snap(at, file, *terms):
    s = AK.snapshot({"use": {t: 1 for t in terms}}, file)
    s["at"] = at
    return s


def effort(name, files):
    """An effort's working folder with one draft document of these (file, added) versions. -> ws, doc id, version ids"""
    ws = W.Workspace(os.path.join(tmp, name), "Kestrel")
    lib = DVS.Library(ws.p("documents")).load()
    d, ids = None, []
    for i, (fn, when) in enumerate(files):
        p = os.path.join(tmp, name + " files", str(i), fn)
        os.makedirs(os.path.dirname(p)); open(p, "w", encoding="utf-8").write(fn + str(i))
        d, v = lib.add(p, [{"x": fn}], doc_id=d["id"] if d else None, doc_name="Kestrel Technical Volume", when=when,
                       who="test", category="ours", save=False)
        ids.append(v["id"])
    d["draft"], d["volume"] = True, "Technical Volume"
    lib.save()
    return ws, d["id"], ids


V = "Technical Volume"
# --- one reading per version -----------------------------------------------------------------------------------------
ws, doc, (v1, v2) = effort("a", [("Tech.docx", "2026-12-01T09:00"), ("Tech rev 2.docx", "2026-12-05T09:00")])
AK.add(ws, V, snap("2026-12-01T10:00:00", "Tech.docx", "KTV", "KSF"), doc=doc, version=v1)
AK.add(ws, V, snap("2026-12-01T11:00:00", "Tech.docx", "KTV", "KSF", "KRX"), doc=doc, version=v1)
h = AK.history(ws, V)
check("a draft read twice has one reading, the newer", len(h) == 1 and sorted(h[0]["terms"]) == ["KRX", "KSF", "KTV"]
      and h[0]["at"] == "2026-12-01T11:00:00", [(c["at"], sorted(c["terms"])) for c in h])
check("the reading names its document and version", h and h[0].get("doc") == doc and h[0].get("version") == v1, h and (h[0].get("doc"), h[0].get("version")))
AK.add(ws, V, snap("2026-12-05T10:00:00", "Tech rev 2.docx", "KTV", "KRX", "KQD"), doc=doc, version=v2)
h = AK.history(ws, V)
check("the next draft's reading comes after it", [c.get("version") for c in h] == [v1, v2], [c.get("version") for c in h])
AK.add(ws, V, snap("2026-12-06T10:00:00", "Tech.docx", "KTV"), doc=doc, version=v1)
h = AK.history(ws, V)
check("an older draft read again keeps its place", [c.get("version") for c in h] == [v1, v2] and sorted(h[0]["terms"]) == ["KTV"],
      [(c.get("version"), sorted(c["terms"])) for c in h])
got = {(r["kind"], r["term"]) for r in AK.compare(ws)}
check("the newest draft is compared with the draft before", got == {(AK.NEW, "KRX"), (AK.NEW, "KQD")}, got)
AK.add(ws, V, snap("2026-12-07T10:00:00", "Tech rev 2.docx", "KTV", "KRX"), doc=doc, version=v2)
got = {(r["kind"], r["term"]) for r in AK.compare(ws)}
check("reading the newest draft again does not compare it with itself", got == {(AK.NEW, "KRX")}, got)
AK.add(ws, "Program Plan", snap("2026-12-07T10:00:00", "Plan.docx", "KPP"))
AK.add(ws, "Program Plan", snap("2026-12-07T11:00:00", "Plan.docx", "KPP"))
check("a reading with no version is added as before", len(AK.history(ws, "Program Plan")) == 2)
check("the file says format 2, as formats.py lists", json.load(open(ws.p(AK.FILE), encoding="utf-8"))["format"] == 2 == AK.FORMAT
      == F.number("acronym checks"))

# --- the words in Compare with ---------------------------------------------------------------------------------------
labels = AK.kept(ws)
says = [s for _at, s in labels]
check("Compare with names a draft as Documents does", "Draft 1 of Technical Volume" in says, says)
check("the newest draft is not offered to compare with itself", not any(s.startswith("Draft 2") for s in says), says)
check("a reading tied to no draft is an earlier reading, at the end", says and says[-1].startswith("An earlier reading, 2026-12-07 10:00:00")
      and "Program Plan" in says[-1], says)
check("which reading a base is: the draft's number", AK.base_name(AK.history(ws, V), "2026-12-06T10:00:00", ws, V) in ("the draft before", "Draft 1"),
      AK.base_name(AK.history(ws, V), "2026-12-06T10:00:00", ws, V))

# --- three drafts: a base picked by its time -------------------------------------------------------------------------
ws3, doc3, (a1, a2, a3) = effort("c", [("T1.docx", "2026-12-01T09:00"), ("T2.docx", "2026-12-02T09:00"), ("T3.docx", "2026-12-03T09:00")])
for at, fn, vid, terms in (("2026-12-01T10:00:00", "T1.docx", a1, ("KTV", "KSF")), ("2026-12-02T10:00:00", "T2.docx", a2, ("KTV",)),
                           ("2026-12-03T10:00:00", "T3.docx", a3, ("KTV", "KQD"))):
    AK.add(ws3, V, snap(at, fn, *terms), doc=doc3, version=vid)
says = [s for _at, s in AK.kept(ws3)]
check("three drafts: Draft 2 and Draft 1 are offered, newest first", says == ["Draft 2 of Technical Volume", "Draft 1 of Technical Volume"], says)
h3 = AK.history(ws3, V)
check("a picked draft is named by its number", AK.base_name(h3, "2026-12-01T10:00:00", ws3, V) == "Draft 1", AK.base_name(h3, "2026-12-01T10:00:00", ws3, V))
gone = [r["said"] for r in AK.compare(ws3, base="2026-12-01T10:00:00") if r["kind"] == AK.GONE]
check("Gone names the draft compared with", gone and gone[0].startswith("In Draft 1,"), gone)

# --- checks kept before this step ------------------------------------------------------------------------------------
ws2, doc2, (w1, w2) = effort("b", [("Tech.docx", "2026-12-01T09:00"), ("Tech.docx", "2026-12-05T09:00")])
old = {"format": 1, "volumes": {V: [snap("2026-11-19T10:00:00", "Tech.docx", "KTV", "KFD"),     # the same name, before Documents had it
                                    snap("2026-11-20T10:00:00", "Old name.docx", "KOL"),
                                    snap("2026-12-01T10:00:00", "Tech.docx", "KTV", "KSF"),
                                    snap("2026-12-02T10:00:00", "Tech.docx", "KTV", "KSF", "KRX"),
                                    snap("2026-12-05T10:00:00", "Tech.docx", "KTV", "KRX", "KQD"),
                                    snap("2026-12-05T11:00:00", "Tech.docx", "KTV", "KQD")],
                        "Loose": [snap("2026-12-01T10:00:00", "Loose.docx", "KLS"), snap("2026-12-02T10:00:00", "Loose.docx", "KLS")]}}
W.write_json(ws2.p(AK.FILE), old)
h = AK.history(ws2, V)
check("old checks: one reading for each version, the newest of each, tied by file name and time; a check made before the version was on Documents stays as it was",
      [(c.get("version"), c["at"]) for c in h] == [(None, "2026-11-19T10:00:00"), (None, "2026-11-20T10:00:00"), (w1, "2026-12-02T10:00:00"), (w2, "2026-12-05T11:00:00")],
      [(c.get("version"), c["at"]) for c in h])
check("old checks: a volume with no draft on Documents keeps every check", len(AK.history(ws2, "Loose")) == 2)
check("old checks: written once in the new shape", json.load(open(ws2.p(AK.FILE), encoding="utf-8"))["format"] == 2)
says = [s for _at, s in AK.kept(ws2)]
check("old checks: Draft 1 is offered, and the reading of a file not on Documents is an earlier reading",
      "Draft 1 of Technical Volume" in says and any(s.startswith("An earlier reading, 2026-11-20 10:00:00") for s in says), says)
before = open(ws2.p(AK.FILE), encoding="utf-8").read()
AK.history(ws2, V)
check("old checks: read again, nothing is written", open(ws2.p(AK.FILE), encoding="utf-8").read() == before)

# --- a first check the Acronym Finder brought, then the same draft read ----------------------------------------------
ws4, doc4, (f1,) = effort("d", [("Tech.docx", "2026-12-01T09:00")])
AK.add(ws4, V, snap("2026-12-01T10:00:00", "Tech.docx", "KTV"))
AK.add(ws4, V, snap("2026-12-01T10:05:00", "Tech.docx", "KTV", "KSF"), doc=doc4, version=f1)
h = AK.history(ws4, V)
check("a reading made before its version was known gives way to the draft's reading", len(h) == 1 and h[0].get("version") == f1
      and sorted(h[0]["terms"]) == ["KSF", "KTV"], h)
AK.replace(ws4, V, 0, snap("2026-12-01T10:06:00", "Tech.docx", "KTV"))
check("a reading made again in its place stays that draft's reading", AK.history(ws4, V)[0].get("version") == f1)

# --- D33 (b): a first check is made again from its own draft's file, by the draft, not by the file's name -----------------
import draftvols as DV
ws5 = W.Workspace(os.path.join(tmp, "e"), "Kestrel")
lib5 = DVS.Library(ws5.p("documents")).load()
paths = {}
for vol in ("Technical Volume", "Management Volume"):
    p5 = os.path.join(tmp, "e files", vol, "Draft.docx")
    os.makedirs(os.path.dirname(p5)); open(p5, "w", encoding="utf-8").write(vol)
    d5, _v = lib5.add(p5, [{"x": vol}], doc_name=vol, who="test", category="ours", save=False)
    d5["draft"], d5["volume"] = True, vol
    paths[vol] = p5
lib5.save()
got = {vol: DV.version_file(ws5, vol, "Draft.docx") for vol in paths}
check("two drafts whose files share a name: each volume's first check is made again from its own file",
      all(got[v] and os.path.samefile(got[v], paths[v]) for v in paths), got)

# 4.179.0 (DC3): the file is read once and kept until it changes, on this PC or from another
import json as _json
h_a = AK.history(ws4, V)
check("the readings are kept between asks: the file is not read again", AK._load(ws4) is AK._load(ws4))
h_a.append({"file": "not a reading"})
check("... and a list handed out can change without changing what is kept", len(AK.history(ws4, V)) == len(h_a) - 1)
p4 = AK._path(ws4)
d4 = _json.load(open(p4, encoding="utf-8"))
d4["volumes"]["From another PC"] = [{"file": "x.docx", "at": "2026-12-09T09:00:00", "terms": {}}]
_json.dump(d4, open(p4, "w", encoding="utf-8"))
check("... a file another PC changed is read again", "From another PC" in AK.volumes(ws4))
n4 = len(AK.history(ws4, V))
AK.add(ws4, V, dict(AK.history(ws4, V)[-1], at="2026-12-10T10:00:00"), doc="", version="")
check("... and a reading added here shows at once", len(AK.history(ws4, V)) in (n4, n4 + 1) and
      AK.history(ws4, V)[-1].get("at") == "2026-12-10T10:00:00", AK.history(ws4, V)[-1].get("at"))

n = sum(checks)
print(f"TEST READINGS 41780 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
