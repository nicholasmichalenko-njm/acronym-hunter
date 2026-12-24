"""4.330.0 (NT-1, open item 259): one list of notes. The old inbox is carried in; a note has a name, who, when and topics;
one that nobody has sorted waits under To Sort; topics are Global or the effort's own, and one taken away stays on the
notes that have it. Fictional (Kestrel)."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import effortrec as R
import noteslist as NB
import notetopics as NT
import quicknote as QN

ok = bad = 0


def check(what, cond, got=""):
    global ok, bad
    ok, bad = ok + bool(cond), bad + (not cond)
    print(("  ok    " if cond else "  FAIL  ") + what + ("" if cond else f"  {got!r}"))


tmp = tempfile.mkdtemp()
eff, cfg = os.path.join(tmp, "Kestrel"), os.path.join(tmp, "cfg")
os.makedirs(eff)
with open(os.path.join(eff, "record.json"), "w", encoding="utf-8") as f:
    json.dump({"v": 1, "inbox": [{"id": "old1", "text": "Badges take ten days", "at": "2026-11-02T09:15", "by": "R. Diaz", "tags": ""}],
               "notes": [{"id": "n1", "at": "2026-11-01T08:00", "who": "A. Lee", "on": "effort", "on_id": "", "label": "", "text": "Kickoff is Monday",
                          "question": False, "resolved": "", "stage": ""}]}, f)

# ---- the old inbox comes in
rec = R.Record(eff)
w = NB.waiting(rec)
check("a note from Notes to Sort is carried in and waits", [(n["id"], n["who"], n["at"], n["text"]) for n in w]
      == [("old1", "R. Diaz", "2026-11-02T09:15", "Badges take ten days")], w)
check("... and the older notes are the rest, not waiting", [n["id"] for n in NB.rest(rec)] == ["n1"])
rec.save(); rec = R.Record(eff)
check("saved and read again, it is there once", [n["id"] for n in rec.data["notes"]].count("old1") == 1 and not rec.data.get("inbox"))
rec.data["inbox"] = [{"id": "old1", "text": "Badges take ten days", "at": "2026-11-02T09:15", "by": "R. Diaz"}]; rec.save(); rec = R.Record(eff)
check("an older version's copy of it does not come in twice", [n["id"] for n in rec.data["notes"]].count("old1") == 1)

# ---- a note, its name
nid = NB.add(rec, "Gate 3 is closed on Fridays, so the site visit starts at Gate 1. Bring two IDs.\nParking is by the hangar.", who="R. Diaz")
n = NB.get(rec, nid)
check("Save alone is enough: it waits", nid in [x["id"] for x in NB.waiting(rec)] and n["who"] == "R. Diaz" and n["at"])
check("no name typed: its first words", NB.name_of(n) == "Gate 3 is closed on Fridays, so the site visit...", NB.name_of(n))
check("a short note's name is the note", NB.name_of({"text": "Bring two IDs."}) == "Bring two IDs.")
check("nothing but blank lines is no note", NB.add(rec, " \n ") is None)
check("a name typed is the name", NB.edit(rec, nid, name="  Site visit   call ") and NB.name_of(NB.get(rec, nid)) == "Site visit call")
check("emptied, the name is the first words again", NB.edit(rec, nid, name="") and NB.name_of(NB.get(rec, nid)).startswith("Gate 3"))
NB.edit(rec, nid, name="Site visit call")
check("the words can be changed, never to nothing", NB.edit(rec, nid, text="Gate 3 is closed on Fridays.") and not NB.edit(rec, nid, text="  ")
      and NB.get(rec, nid)["text"] == "Gate 3 is closed on Fridays.")
check("Keep as a Note: it no longer waits", NB.file(rec, nid) and nid not in [x["id"] for x in NB.waiting(rec)] and nid in [x["id"] for x in NB.rest(rec)])
check("quicknote's own calls still work, on the same list", QN.add(rec, "Later") and any(x["text"] == "Later" for x in QN.inbox(rec)))

# ---- topics
g = NT.shared(cfg)
check("six Global topics to start", [t["name"] for t in g] == ["Customer", "Technical", "Management", "Price", "Submission", "Risk"], g)
check("each has its own color", len({t["color"] for t in g}) == 6)
own = NT.add_own(rec, "Site Visit", "#7C3AED")
check("an effort adds its own", [t["name"] for t in NT.offered(rec, cfg)][-1] == "Site Visit" and own)
check("a name in use is not added twice", NT.add_own(rec, "customer", "#000000", cfg) is None and NT.add_shared(cfg, "RISK") is None)
cust = NT.find(rec, cfg, "Customer")["id"]
NB.edit(rec, nid, topics=[own, cust, own, "no such"], config_dir=cfg)
check("a note has several topics, each once; one nobody has is left out", NB.get(rec, nid)["topics"] == [own, cust], NB.get(rec, nid).get("topics"))
check("the first gives the note its color", NT.color_of(rec, cfg, NB.get(rec, nid)) == "#7C3AED")
NT.change_shared(cfg, cust, name="Client Side", color="#111111")
other = os.path.join(tmp, "Osprey"); os.makedirs(other); r2 = R.Record(other); m = NB.add(r2, "x", topics=[cust], config_dir=cfg)
check("a Global topic renamed is renamed in every effort", [t["name"] for t in NT.of(rec, cfg, NB.get(rec, nid))] == ["Site Visit", "Client Side"]
      and NT.of(r2, cfg, NB.get(r2, m))[0]["name"] == "Client Side")
NT.remove_shared(cfg, cust)
check("removed: no longer offered, still on the notes that have it", cust not in [t["id"] for t in NT.offered(rec, cfg)]
      and [t["name"] for t in NT.of(rec, cfg, NB.get(rec, nid))] == ["Site Visit", "Client Side"])
NT.remove_own(rec, own)
check("... the effort's own too", own not in [t["id"] for t in NT.offered(rec, cfg)] and NT.of(rec, cfg, NB.get(rec, nid))[0]["name"] == "Site Visit")
back = NT.add_shared(cfg, "Client Side", "#222222")
check("added again under the same name, it is the same topic", back == cust and len([t for t in NT.shared(cfg) if t["name"] == "Client Side"]) == 1)
ours = NT.add_shared(cfg, "Range Safety"); NB.edit(rec, nid, topics=[own, cust, ours], config_dir=cfg)
far = NT.of(R.Record(eff), os.path.join(tmp, "another PC"), NB.get(rec, nid))
check("on a PC without that Global list the note still names its topics", [t["name"] for t in far] == ["Site Visit", "Customer", "Range Safety"], far)
check("a damaged list falls back to the six", (open(os.path.join(cfg, NT.FILE), "w").write("{") and len(NT.shared(cfg)) == 6))
os.remove(os.path.join(cfg, NT.FILE))

# ---- find and filter
rec = R.Record(eff)
check("Find looks in the words, the name, who and the topics", all([x["id"] for x in NB.find(rec, NB.rest(rec), q, cfg)] == [nid] for q in ("fridays gate", "SITE VISIT", "diaz")), "")
check("by person", [x["id"] for x in NB.only(rec, rec.data["notes"], who="A. Lee")] == ["n1"])
check("by topic", [x["id"] for x in NB.only(rec, rec.data["notes"], topic=own)] == [nid])
check("by date", [x["id"] for x in NB.only(rec, rec.data["notes"], first="2026-11-01", last="2026-11-01")] == ["n1"])
gr = NB.groups(rec, NB.rest(rec), "topic", cfg)
check("grouped by topic: a note is under each of its topics, and No Topic is last", [(k, [x["id"] for x in xs]) for k, xs in gr][-1] == ("No Topic", ["n1"])
      and nid in [x["id"] for x in dict(gr)["Site Visit"]], [(k, [x["id"] for x in xs]) for k, xs in gr])
check("grouped by person", [k for k, _x in NB.groups(rec, NB.rest(rec), "person", cfg)] == ["A. Lee", "R. Diaz"])
check("newest first when not grouped", [x["id"] for x in NB.rest(rec)][:2] == [nid, "n1"])
check("deleted, it is gone", NB.delete(rec, "n1") and NB.get(rec, "n1") is None and not NB.delete(rec, "n1"))

# ---- the effort workbook's Notes tab
import effortbooktabs as TB
NT.HERE = cfg; NT.change_shared(cfg, "customer", name="Client Side")
tab, ctx = TB.BY_KEY["notes"], TB.context()
rec = R.Record(eff); QN.send(rec, "Which gate?", "question", name="Gate", topics=["customer", own2 := NT.add_own(rec, "Badges")])
x = next(i for i in tab.items(rec, ctx) if i["text"] == "Which gate?")
check("a note's row says its name, topics and where it went", (x["name"], x["topics"], x["filled"]) == ("Gate", "Client Side, Badges", ["Open Question"]), x)
check("the columns", [c for c in tab.cols if c in ("Name", "Topics", "Sent To")] == ["Name", "Topics", "Sent To"] and len(tab.cells(x, ctx)) == len(tab.cols))
y, wrong = tab.parse({"Note": "Typed in Excel", "Name": "From Excel", "Topics": "client side; Parking, badges", "Sent To": "typed over"}, ctx)
tab.add(rec, dict(y, id="xl1"), "A. Lee", ctx); m = NB.get(rec, "xl1")
check("a row typed in Excel is a note with its name and topics; a new topic is the effort's own", not wrong and m["name"] == "From Excel"
      and [t["name"] for t in NT.of(rec, None, m)] == ["Client Side", "Parking", "Badges"] and "Parking" in [t["name"] for t in NT.own(rec)], m)
check("Sent To is the app's: what is typed there is not read", not NB.get(rec, "xl1").get("question") and tab.items(rec, ctx)[-1]["filled"] == [""])
tab.change(rec, dict(tab.items(rec, ctx)[-1], topics="", name=""), ["topics", "name"], "A. Lee", ctx)
check("emptied there, they are empty here", not m["topics"] and not m["name"])
r2 = os.path.join(tmp, "cfg2"); keep = NT.add_shared(r2, "Range Safety", "#112233")
mine = NT.add_own(rec, "Badging", "", r2)
check("an effort's own topic can't take a Global topic's name", not NT.change_own(rec, mine, name="range safety", config_dir=r2)
      and NT.change_own(rec, mine, name="Gate Passes", config_dir=r2), (mine, NT.own(rec), NT.shared(r2)))
NT.remove_shared(r2, keep); NT.add_shared(r2, "Range Safety")
check("a topic taken away and added again has its color back", NT.find(rec, r2, "Range Safety")["color"] == "#112233")
r3 = os.path.join(tmp, "cfg4"); first = NT.add_shared(r3, "Orals"); NT.remove_shared(r3, first); live = NT.add_shared(r3, "Demos")
NT.change_shared(r3, live, name="Orals")                                # a live topic takes the name of one taken away
check("a name a live topic has is not added again, though a removed one had it first", NT.add_shared(r3, "orals") is None
      and [t["id"] for t in NT.shared(r3) if t["name"].casefold() == "orals"] == [live], NT.shared(r3))
for what in ("{ not json", "[]"):
    with open(os.path.join(r2, NT.FILE), "w", encoding="utf-8") as f:
        f.write(what)
    check(f"a Global topics file that can't be read is never written over ({what})", NT.add_shared(r2, "New One") is None and not NT.change_shared(r2, "risk", name="Risks")
          and not NT.remove_shared(r2, "risk") and open(os.path.join(r2, NT.FILE), encoding="utf-8").read() == what and not NT.writable(r2))
check("... the six are still offered, and with no file yet the first change makes one", len(NT.shared(r2)) == 6 and NT.writable(os.path.join(tmp, "cfg3")) and NT.add_shared(os.path.join(tmp, "cfg3"), "First"))
import effortbookfile as BF, formats as FM
check("the workbook's format has a new number", BF.FORMAT == 3 == FM.FORMATS["effort record workbook"][2])
print(f"{'PASS' if not bad else 'FAIL'}: {ok}/{ok + bad}")
sys.exit(1 if bad else 0)
