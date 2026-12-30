"""Save the golden files for this version (3.38.1): what a user of this version saves, so every later version can be
tested to open it with no lost work (tests/test_golden.py). Fictional content only (the Kestrel effort).

    python tools/make_golden.py 3.38           writes tests/golden/3.38/ (refuses to overwrite one that exists)

Writes:
  Kestrel.skpkg                 an effort package: the Effort List, the effort's saved work (settings with its formatting,
                                response type and rules it departs from; its record with a due date, a note and a task)
  config/production_standards.json, config/rules.json, config/suggestion_rules.json, config/template_library/...
                                the global standards with an effort type, style roles and Used on; an own rule and a rule
                                turned off; a phrase rule; a saved matrix view
  Team.skdata                   a Stationkeeper Data file carrying the standards
  expect.json                   what the test must find in each, written from the values above
Keep one set per minor version. Never put real data here."""
import json, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def make(version, out_root=None):
    out = os.path.join(out_root or os.path.join(ROOT, "tests", "golden"), version)
    if os.path.exists(out):
        raise SystemExit(f"{out} already exists: golden files are never rewritten")
    tmp = tempfile.mkdtemp()
    os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
    import app_gui as A  # noqa: F401  (the engine first, as the program does)
    import effort as E, effortpkg as P, effortrec as R, matrixdesign as MD, prodrules as PRL, rulebook as RB
    import suggestrules as SR, teamdata as TD, workspace as W
    cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
    # the global standards
    data = PRL.load(cfg)
    data.setdefault("effort_types", []).append({"id": "kestrel_rfi", "name": "Kestrel RFI", "profiles": [data["types"][0]["id"]],
                                                "default_profile": data["types"][0]["id"], "response_type": "RFI"})
    data["company"]["style_roles"] = {"a_number": "AA A Number", "restriction": "AA Restriction"}
    data["company"].setdefault("style_defs", {})["AA Title Page Name"] = {"type": "paragraph", "used_on": "Title page", "size": 20}
    data["company"]["variables"]["body_font"] = "Georgia"
    extra = {}
    try:                                                  # 3.42.0: a footer built as a table (Rule 7's, with the team's line)
        import hfbuild as HB
        data["company"].setdefault("hf_layouts", {}).setdefault("body", {})["footer"] = HB.r7_footer(line2="Kestrel standard line")
        extra["hf_cells"] = {"part": "body", "line2": "Kestrel standard line"}
    except ImportError:
        pass
    try:                                                  # 3.45.0: a section's contents and its own page setup
        import sectioncontents as SC
        SC.set_items(data["company"], "body", [{"kind": "placeholder", "title": "Executive Summary", "pages": 2}])
        cover = next(p for p in data["company"]["pagination"]["parts"] if p.get("key") == "cover")
        cover["setup"] = "portrait"
        extra["sections"] = {"part": "body", "title": "Executive Summary", "setup_part": "cover", "setup": "portrait"}
    except (ImportError, StopIteration, KeyError):
        pass
    if "team_line" in (data["company"].get("variables") or {}):   # 3.48.0: Rule 7's team line from the variables; a Quick Part kept as built
        data["company"]["variables"]["team_line"] = "Kestrel Systems proprietary"
        data["company"].setdefault("quick_parts", {"one_gallery": True, "entries": []})["entries"].append(
            {"name": "Kestrel Callout", "category": "05 Callouts", "source": "qp_kestrel.dotx", "as_built": True})
        extra["team_line"] = {"words": "Kestrel Systems proprietary", "qp": "Kestrel Callout"}
    try:                                                  # 3.52.0: a profile's volumes and an RFP limit, inside its effort type
        import effortprofiles as EPF
        e0 = data["effort_types"][0]
        p0 = e0["profiles"][0]
        EPF.set_volumes(data, e0["id"], p0, ["Volume I Kestrel Technical", "Volume II Kestrel Management"])
        EPF.set_limit(data, e0["id"], p0, "table", 10)
        extra["profile"] = {"eid": e0["id"], "pid": p0, "volumes": ["Volume I Kestrel Technical", "Volume II Kestrel Management"],
                            "table_min": 10}
    except ImportError:
        pass
    PRL.save(cfg, data)
    try:                                                  # 3.49.0: the standards as library items; a Draft item for one effort type
        import libconvert as CV, libcats as LC, templatelib as TL
        CV.convert(cfg)
        lib = TL.Library(cfg)
        it, _s = lib.add("style", "AA Kestrel Draft Style", {"type": "paragraph", "font": "Georgia", "size": 13})
        it["status"] = "draft"; lib.save()
        LC.set_effort_types(lib, [it["id"]], ["kestrel_rfi"])
        extra["library"] = {"draft": "AA Kestrel Draft Style", "effort_type": "kestrel_rfi", "converted": True}
        if hasattr(LC, "categories"):                     # 3.50.0: a Quick Part in its own category, its pages typed
            q, _s = lib.add("quickpart", "AA Kestrel Callout", {"entry": "AA Kestrel Callout", "category": "05 Callouts",
                                                                 "gallery": "docParts", "source": "qp_kestrel.dotx"})
            lib.set_pages(q["id"], 2, "typed")
            extra["library"]["quickpart"] = {"name": "AA Kestrel Callout", "category": "05 Callouts", "pages": 2}
    except ImportError:
        pass
    RB.add(cfg, "Every graphic has a callout in the text before it appears.", group="Writing")
    RB.set_on(cfg, 12, False)
    SR.add_rule(cfg, None, "proposals are limited to", "L", scope="team", why="page limits are instructions")
    vid = MD.save_view(cfg, "Kestrel outline view", MD.default("outline"))
    # an effort
    eff = os.path.join(tmp, "Kestrel"); os.makedirs(os.path.join(eff, "Customer documents"))
    lst = os.path.join(eff, "Kestrel_Effort_List.xlsx")
    L = E.EffortList(lst, "Kestrel"); L.pending = True; L.save()
    if hasattr(E, "retire"):                              # 4.183.0 (ER3): as an opened effort keeps it, the app's copy
        os.makedirs(W.data_dir_for(lst), exist_ok=True); E.retire(lst)
    dd = W.data_dir_for(lst)
    ws = W.Workspace(dd, "Kestrel")
    ws.set("prod_std", {"effort_type": "kestrel_rfi", "over": {"variables": {"body_size": 11.5}}, "response_type": "RFI",
                        "rules_off": ["2"]})
    rec = R.Record(dd); rec.data["due"] = "2026-12-15 14:00"; rec.data["notes"].append({"text": "Kickoff held", "who": "pm"})
    rec.data["tasks"].append({"id": "t1", "text": "Draft the cover", "owner": "Dana Ruiz", "done": False}); rec.save()
    open(os.path.join(eff, "Customer documents", "Kestrel RFI.txt"), "w").write("The Offeror shall describe its approach.")
    try:                                                  # 3.39.0: a data call and a reviewer comment with its disposition
        import datacalls as DC, dispositions as DP
        rec = R.Record(dd)
        cid = DC.add(rec, "Give the TVAC test history of the bus.", section="1.1 Technical Approach", req="L.4.2",
                     words="150 to 250 words", owner="Dana Ruiz", due="2026-12-01")
        DC.update(rec, cid, answer="Three campaigns, eight cycles each.")
        kid = DP.add(rec, "Red team", "Add the test schedule.", author="G. Park", where="L.4.2 (1.1 Technical Approach)")
        DP.set_disposition(rec, kid, "Reject", reason="It is in Volume III", owner="Dana Ruiz", due="2026-12-02")
        extra.update({"data_call": {"code": "DC-1", "answer": "Three campaigns, eight cycles each.", "status": "Answered"},
                      "comment": {"text": "Add the test schedule.", "disposition": "Reject", "reason": "It is in Volume III"}})
    except ImportError:
        pass
    try:                                                  # 3.46.0: a Draft Status read with each section's status
        import setupread as SRD
        if hasattr(SRD, "section_status"):
            rec = R.Record(dd)
            SRD.keep(rec, {"file": "Volume I Technical.docx", "when": "2026-11-04T06:00", "counts": {"Not started": 1},
                           "removed": 0, "moved": 0, "styles": [], "words": 0,
                           "sections": [{"section": "1.1 Technical Approach", "status": "Not started", "pages": 0, "budget": 2.0,
                                         "removed": [], "moved": []}]})
            extra["draft"] = {"section": "1.1 Technical Approach", "status": "Not started"}
    except ImportError:
        pass
    try:                                                  # 3.41.0: a capture whose source is a meeting
        import excerpts as EX, meetings as MT
        if hasattr(EX, "SOURCES"):
            rec = R.Record(dd)
            mid = MT.add_meeting(rec, "Kickoff", "2026-11-02", participants=["Dana Ruiz"], notes="They worry about schedule risk.")
            EX.add(rec, "hot", [EX.part_from_meeting(MT.get(rec, mid), "They worry about schedule risk.")], source="meeting")
            extra["capture"] = {"text": "They worry about schedule risk.", "source": "meeting"}
    except ImportError:
        pass
    ws.set("techedit_sheet", {"terms": {"web site": "website"}, "off": ["passive"], "skips": [], "words": ["Kestrelnet"],
                              "customer_terms": {}})                    # 3.54.0: the effort's style sheet for Technical Edit
    extra["techedit"] = {"term": ["web site", "website"], "off": "passive", "word": "Kestrelnet"}
    try:                                                  # 3.51.0: an omitted term and a first use set by hand, kept in the acronym results
        import acrsession as AS
        if hasattr(AS.AcronymSession, "set_first_use"):
            s = ws.load_session() or {}
            s.update({"results": {"KTV": {"category": "Acronym", "count": 1, "locations": [], "definitions": [], "excluded": True}},
                      "omitted": {"KTV": "not for this effort"},
                      "first_use_set": {"KLT": {"Volume I Technical.docx": "Volume I Technical.docx (para 4)"}}})
            ws.save_session(s)
            extra["acronyms"] = {"omitted": "KTV", "first_use": ["KLT", "Volume I Technical.docx", "Volume I Technical.docx (para 4)"]}
            try:                                          # 3.76.0: part of a longer term, kept with the effort's scan
                import acrparts  # noqa: F401
                s["parts"] = {"VW": {"whole": "MOC-VW", "places": ["kestrel_design_note.docx (para 2"]}}
                ws.save_session(s)
                extra["parts"] = {"part": "VW", "whole": "MOC-VW"}
            except ImportError:
                pass
    except ImportError:
        pass
    os.makedirs(out)
    man = P.save(os.path.join(out, "Kestrel"), "Kestrel", lst, dd, info={"client": "Fictional Space Office"},
                 customer_dir=os.path.join(eff, "Customer documents"), stage="Author drafts", app_version=version,
                 who="golden", when="2026-11-03T22:00")
    TD.export(cfg, os.path.join(tmp, "Team" + TD.EXT), parts=["standards"])   # never written into a git folder directly
    shutil.copy2(os.path.join(tmp, "Team" + TD.EXT), os.path.join(out, "Team" + TD.EXT))
    try:                                                     # DF1: the folder plan with a type and a color (format 2)
        import folderplan as FPL
        if getattr(FPL, "FORMAT", 1) >= 2:
            fp = FPL.default()
            fp["tree"].insert(1, {"path": "01_Proposal/Pink Team", "role": "", "type": "draft", "color": "pink"})
            FPL.save(cfg, fp)
            extra["folder_plan"] = {"path": "01_Proposal/Pink Team", "type": "draft", "color": "pink"}
    except ImportError:
        pass
    shutil.copytree(cfg, os.path.join(out, "config"), ignore=shutil.ignore_patterns("*.lock", "*.tmp"))
    try:                                                     # 4.7.0: the Company Standards workbook, from the same standards
        import standardsbook as SB, fieldrecipes as FR
        SB.write(os.path.join(out, "Global Standards.xlsx"), PRL.load(cfg)["company"], FR.load(cfg))
        extra["standards_book"] = "Global Standards.xlsx"
    except ImportError:
        pass
    try:                                                     # 4.176 (for DC2): an effort's Documents with one draft of two
        import acrchecks as AK, docversions as DVS           # versions, and its acronym checks as that version kept them
        dw = os.path.join(tmp, "drafts")                     # (one per check: the first draft checked twice)
        lib = DVS.Library(os.path.join(dw, "documents")).load()
        ids, doc = [], None
        for name, when in (("Kestrel Technical Volume.docx", "2026-12-01T09:00"), ("Kestrel Technical Volume rev 2.docx", "2026-12-05T09:00")):
            f = os.path.join(tmp, name)
            open(f, "w", encoding="utf-8").write(name)
            doc, v = lib.add(f, [{"x": "The Kestrel Telemetry Vehicle (KTV) flies."}], doc_id=doc["id"] if doc else None,
                             doc_name="Kestrel Technical Volume", sha=("%064x" % (len(ids) + 1)), when=when, who="golden",
                             category="ours", save=False)
            v.pop("path", None)
            ids.append(v["id"])
        doc["draft"], doc["volume"] = True, "Technical Volume"
        whole = {}
        try:                                                 # 4.193.0 (DV2): a draft of the whole response, and one never asked
            import draftof as DOF
            for nm, vol in (("Kestrel Proposal.docx", DOF.WHOLE), ("Kestrel Notes Draft.docx", None)):
                f = os.path.join(tmp, nm)
                open(f, "w", encoding="utf-8").write(nm)
                dd, _v = lib.add(f, [{"x": nm}], doc_name=nm[:-5], sha=("%064x" % (len(ids) + 10 + len(whole))), when="2026-12-06T09:00",
                                 who="golden", category="ours", save=False)
                _v.pop("path", None)
                dd["draft"] = True
                if vol:
                    dd["volume"] = vol
                whole[nm[:-5]] = DOF.label(vol) or nm[:-5]
        except ImportError:
            pass
        try:                                                 # DF1: a folder's type and color kept with the documents (format 4)
            import foldercolors as FCL
            lib.extra = dict(lib.extra or {}, folder_types={"01_Proposal/Pink Team": "draft"}, **{FCL.KEY: {"01_Proposal": "blue"}})
            extra["folders"] = {"type": ["01_Proposal/Pink Team", "draft"], "color": ["01_Proposal", "blue"]}
        except ImportError:
            pass
        try:                                                 # 4.377.0 (CD-1): our copy of a customer's form (format 5)
            import ourcopy as OCP
            f = os.path.join(tmp, "Kestrel Pricing Form.docx"); open(f, "w", encoding="utf-8").write("blank")
            fd, fv = lib.add(f, [{"x": "Price of each line item:"}], doc_name="Kestrel Pricing Form", sha="%064x" % 40, when="2026-12-07T09:00", who="golden", save=False)
            od, ov = lib.add(f, [{"x": "Price of each line item:"}], doc_name=OCP.OURS + "Kestrel Pricing Form", sha="%064x" % 40, when="2026-12-07T09:01", who="golden",
                             category="ours", role="reference", save=False)
            fv.pop("path", None); ov.pop("path", None)
            od["returns"], od[OCP.KEY] = ["fill"], OCP._made_from(fd, fv)
            extra["our_copy"] = {"theirs": fd["id"], "ours": od["id"], "version": fv["id"], "how": "fill"}
        except ImportError:
            pass
        lib.save()
        ws = W.Workspace(dw, "Kestrel")

        def snap(at, file, terms):
            s = AK.snapshot({"use": {t: 1 for t in terms}}, file)
            s["at"] = at
            return s
        # 4.178.0 on (format 2): a reading names its draft's document and version, as Check the drafts keeps it now
        k = (lambda i: {"doc": doc["id"], "version": ids[i]}) if AK.FORMAT >= 2 else (lambda i: {})
        AK.add(ws, "Technical Volume", snap("2026-12-01T10:00:00", "Kestrel Technical Volume.docx", ["KTV", "KSF"]), **k(0))
        AK.add(ws, "Technical Volume", snap("2026-12-02T10:00:00", "Kestrel Technical Volume.docx", ["KTV", "KSF", "KRX"]), **k(0))
        AK.add(ws, "Technical Volume", snap("2026-12-05T10:00:00", "Kestrel Technical Volume rev 2.docx", ["KTV", "KRX", "KQD"]), **k(1))
        AK.add(ws, "Management Volume", snap("2026-11-20T10:00:00", "Kestrel Management Volume.docx", ["KMO"]))
        os.makedirs(os.path.join(out, "drafts", "documents"))
        shutil.copy2(os.path.join(dw, AK.FILE), os.path.join(out, "drafts", AK.FILE))
        shutil.copy2(lib.index_path, os.path.join(out, "drafts", "documents", "index.json"))
        extra["acronym_checks"] = {"folder": "drafts", "volume": "Technical Volume", "versions": ids, "checks": 3,
                                   "first_terms": ["KRX", "KSF", "KTV"], "newest_terms": ["KQD", "KRX", "KTV"],
                                   "other_volume": "Management Volume", "names": whole}
        try:                                                 # 4.298.0 (BD-A): Copy Review's answers and the job's lines, by draft
            import techanswers as TA, workrecord as WR
            at = {"doc": doc["id"], "name": doc["name"], "draft": ids[0], "label": "Draft 1", "file": "Kestrel Technical Volume.docx",
                  "order": ids, "ids": {}, "loose": "file:kestrel technical volume"}
            f = {"rule": "doubled", "key": "k", "hit": "the the", "para": 0, "sentence": "The KTV lifts the the payload at dawn."}
            TA.place([f], [{"i": 0, "text": f["sentence"]}])
            rec = WR.Record(ws)
            with rec.once():
                rec.answer(at, [TA.answer(f, TA.SKIPPED)], who="golden")
                rec.note("techedit", at, {"spelling": {"left": 0, "accepted": 0, "skipped": 1}}, seen={f["sig"]: 1}, who="golden")
                try:                                         # 4.299.0 (BD-B): a tick by eye, and what an Audit found of the customer's rules
                    import donelist as DN
                    DN.tick(rec, "techedit", "voice", True, at, None, "golden")
                    rec.note("formatting", at, {"customer": {"left": 1, "says": ["Body text is 10 point; the customer asks for 12"], "rules": "x"}}, who="golden")
                    import donefacts as DF               # 4.302.0 (BD-C): Decide's count by document, for the board
                    DF.decided(rec, 3, 12, "golden", {"Kestrel Technical Volume.docx": [1, 5]})
                except ImportError:
                    pass
            shutil.copy2(rec.path, os.path.join(out, "drafts", WR.FILE))
            extra["work_record"] = {"folder": "drafts", "doc": doc["id"], "versions": ids, "sentence": f["sentence"], "hit": f["hit"],
                                    "ticks": "donelist" in sys.modules}
        except ImportError:
            pass
    except ImportError:
        pass
    try:                                                     # 4.188.0 (EL1): Exclusion Lists.xlsx with a row on each tab,
        import exclusionlists as XL                          # and the file of Part of a word rules beside it
        xl = os.path.join(out, "exclusions"); os.makedirs(xl)
        XL.add(XL.ACRONYMS, [{"term": "KQo", "forms": ["Kqo"], "note": "a made-up unit", "added_from": "By hand"}], xl)
        XL.add(XL.TERMINOLOGY, [{"term": "HEREWITH", "note": "a heading word", "added_from": "Kestrel"}], xl)
        import acrskip as SKG
        SKG.add("KT", "KTEST", folder=xl)
        extra["exclusions"] = {"folder": "exclusions", "acronym": "KQo", "forms": ["Kqo"], "word": "HEREWITH", "part": ["KT", "KTEST"]}
    except ImportError:
        pass
    try:                                                     # 4.197.0 (FU4): the first-use answers (format 2) and the Word form's
        import firstusefix as FX                             # answers beside them
        if FX.FORMAT >= 2:
            fu = os.path.join(out, "firstuse", "effort"); os.makedirs(os.path.dirname(fu))   # its Stationkeeper Data beside
            f1 = {"term": "KTV", "definition": "Kestrel Test Vehicle", "kind": "before", "para": 3, "first": (2, 4, 7),
                  "spelled": [], "where": "The KTV flies at dawn.", "edits": [{"para": 3, "context": "The KTV flies at dawn.",
                                                                              "at": 4, "find": "KTV", "replace": "Kestrel Test Vehicle (KTV)"}]}

            class _WS(dict):
                def set(self, k, v):
                    self[k] = v
            ws = _WS()
            FX.answer(ws, "Technical Volume", f1, FX.FIX)
            p = FX.write_shared(fu, ws, "Technical Volume", "Kestrel Technical Volume.docx", [f1])
            with open(FX.word_path(fu), "w", encoding="utf-8") as fh:
                json.dump({"format": 1, "volumes": {"Technical Volume": {"answers": {FX.key(f1): {"answer": "fixed", "at": "2999-01-01 00:00:00"}}}}}, fh)
            extra["first_use"] = {"folder": "firstuse/effort", "file": os.path.relpath(p, out), "volume": "Technical Volume", "key": FX.key(f1)}
    except ImportError:
        pass
    expect = {"version": version, "package": os.path.basename(man["path"]), "effort": "Kestrel", "stage": "Author drafts",
              "prod_std": {"effort_type": "kestrel_rfi", "response_type": "RFI", "rules_off": ["2"], "body_size": 11.5},
              "record": {"due": "2026-12-15 14:00", "note": "Kickoff held", "task": "Draft the cover"},
              "customer_file": "Kestrel RFI.txt",
              "standards": {"effort_type": "Kestrel RFI", "a_number": "AA A Number", "used_on": ["AA Title Page Name", "Title page"],
                            "body_font": "Georgia"},
              "rules": {"own": "Every graphic has a callout in the text before it appears.", "off": "12"},
              "phrase": "proposals are limited to", "matrix_view": "Kestrel outline view", "data_file": "Team" + TD.EXT, **extra}
    with open(os.path.join(out, "expect.json"), "w", encoding="utf-8") as f:
        json.dump(expect, f, indent=1)
    return out, vid


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(make(sys.argv[1])[0])
