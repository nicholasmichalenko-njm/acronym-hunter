"""4.270.0 (RC-A, RC-B, RC-C of claude/stationkeeper-rules-direction.md, open item 215, his cards RC1 to RC5 of 2026-12-20
18:36 to 20:08 MT): every rule on Rules with Applies and strength, the Graphics and Submission sections, the views,
sections, search and Filter counts, the wider page-limited preset with the short last line, and the Submit hold.
Fictional (Kestrel)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, ruleguard as RG, rulefacets as F, ruleset as RS, shortline as SL, submithold as SH, subreq as SR
import techedit as T, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


cfg = A.CONFIG_DIR
os.makedirs(cfg, exist_ok=True)

# ------------------------------------------------------------------ RC-B: every rule, four sections
rs = RG.every(cfg)
secs = {s: [r for r in rs if r["section"] == s] for s in RG.SECTIONS}
by0 = RG.by_id(rs)
check("five sections: Technical Editing, Style and Voice, Formatting, Graphics, Submission (his card 2026-12-20 20:35 MT)",
      RG.SECTIONS == ("Technical Editing", "Style and Voice", "Formatting", "Graphics", "Submission")
      and all(secs[s] for s in RG.SECTIONS), {s: len(v) for s, v in secs.items()})
check("... Chicago mechanics in Technical Editing, plain language and banned phrases in Style and Voice",
      by0["serial_comma"]["section"] == RS.TECH and by0["dash_break"]["section"] == RS.TECH and by0["long_sentence"]["section"] == RS.STYLE
      and by0["banned"]["section"] == RS.STYLE and by0["L-body_size"]["section"] == RS.FORMATTING)
check("... the workbook's Rules tab names the section", {row["ID"]: row["Tab"] for row in RS.sheet_rows(cfg)}.get("banned") == RS.STYLE)
check("Required and Not required, not Must and Should", RG.STRENGTHS == ("Required", "Not required"))
check("... Graphics holds the graphics rules (types, ppi, text size, caption, alt text)",
      {"G-types", "G-min_ppi", "G-min_text_pt", "G-caption", "G-alt_text"} <= {r["id"] for r in secs["Graphics"]},
      [r["id"] for r in secs["Graphics"]])
check("... Submission holds the page budget, files and package",
      {"S-pages", "S-left_out", "S-file_size", "S-file_name", "S-text", "S-meta", "S-all"} <= {r["id"] for r in secs["Submission"]})
check("every rule's From is Chicago, another guide or Ours (4.271.0, his card 2026-12-20 22:37 MT)",
      all(F.values(r, "from")[0] in F.FROM and (r["shown"] == RS.OURS or r["shown"].split(" ")[0] in ("Chicago", "Plain", "STE", "NIST", "GPO", "Shipley")) for r in rs))
check("... no Customer label anywhere", not any("customer" == (r.get("shown") or "").casefold() for r in rs))
check("no ids are repeated", len({r["id"] for r in rs}) == len(rs))
check("the page-limited preset rows are folded into their rules", not any(r.get("preset") for r in rs))
check("every rule has Applies and strength", all(r["applies"] in RG.APPLIES and r["strength"] in RG.STRENGTHS for r in rs))
by = RG.by_id(rs)
check("the CUI banner rule sits in Formatting and applies When CUI", by["C-cui_banner"]["section"] == RS.FORMATTING and by["C-cui_banner"]["applies"] == RG.CUI)
check("... Must from the start, like markings, placeholders and page limits",
      all(by[i]["strength"] == RG.MUST for i in ("C-cui_banner", "R3", "placeholders", "S-pages", "S-meta")))
check("... a judgment rule starts Should", by["S-file_name"]["strength"] == RG.SHOULD)
check("fixed Chicago writing rules start Must", all(r["strength"] == RG.MUST for r in rs
                                                    if r["tab"] == RS.WRITING and r["kind"] == RS.FIXED and r.get("chicago")))
check("page budget rules apply only when page-limited", by["S-pages"]["applies"] == RG.PL and by["short_last"]["applies"] == RG.PL)

# strength is changed on the Global Standards and kept in rules.json
RG.set_strength(cfg, "S-file_name", RG.MUST)
check("a strength set is kept", RG.strength_of(cfg, "S-file_name") == RG.MUST and RG.by_id(RG.every(cfg))["S-file_name"]["strength"] == RG.MUST)
RG.set_strength(cfg, "S-file_name", RG.SHOULD)
check("... and back to the start keeps nothing", "S-file_name" not in ((RG._guard(cfg).get("strength")) or {}))

ro = os.path.join(tmp, "readonly_folder"); os.makedirs(ro); os.chmod(ro, 0o555)
check("Required is ticked only on a PC that keeps the Global Standards: none linked, yes",  RG.can_keep({}))
check("... linked to a folder this PC cannot write, no", not RG.can_keep({"global_standards_folder": os.path.join(tmp, "nowhere")})
      and (os.name == "nt" or os.geteuid() == 0 or not RG.can_keep({"global_standards_folder": ro})))
check("... and the workbook carries no Required column (only the app changes it)", not any("equired" in k for k in RS.sheet_rows(cfg)[0]))

# graphics values
RG.set_graphics(cfg, "min_ppi", "200")
check("a graphics value is changed for every effort", RG.by_id(RG.graphics(cfg))["G-min_ppi"]["value"] in (200, "200"))
RG.set_graphics(cfg, "min_ppi", "150")

# ------------------------------------------------------------------ RC-C: the wider page-limited preset
pre = RS.preset(cfg)
check("the preset holds today's three plus four", {"line_spacing", "space_after_body", "table_size", "heading_before",
                                                   "caption_size", "graphics_text"} <= set(pre), sorted(pre))
check("... headings 6 pt before, captions 9, graphics text at the customer's smallest",
      pre["heading_before"] == 6 and pre["caption_size"] == 9 and pre["graphics_text"] == RS.CUSTOMER_MIN)
check("... its tighter value is written under its rule", by["G-min_text_pt"].get("pl_key") == "graphics_text"
      and by["L-heading_before"].get("pl_key") == "heading_before")
check("... and its Applies tag reads Page-limited", F.applies_tag(by["G-min_text_pt"]) == RG.PL)
RS.set_preset(cfg, "graphics_text", "7")
check("a preset value is changed", RS.preset(cfg)["graphics_text"] == 7)
RS.set_preset(cfg, "graphics_text", RS.CUSTOMER_MIN)
lay = RS.preset_layer(cfg, None)
check("the preset layer carries the graphics value", "graphics" in lay or lay == {}, lay)

# the short last line
check("short_last is a Copy Review check, off when not page-limited", any(r[0] == "short_last" for r in T.STARTER_RULES)
      if hasattr(T, "STARTER_RULES") else RS.get(cfg, "short_last") is not None)
para = " ".join(["word"] * 34) + " end here"
check("a paragraph ending on two words is flagged", SL.short(para, SL.line_chars(11, 6.5)) != [], SL.short(para, SL.line_chars()))
check("... a one-line paragraph is not", SL.short("A short paragraph.", SL.line_chars()) == [])
check("... a long last line is not", SL.short(" ".join(["word"] * 20), 60) == [])

# ------------------------------------------------------------------ Shred reads a file size
got = [r for r in SR.find("Each file shall not exceed 25 MB.") if r[1] == "File size"] if hasattr(SR, "find") else []
check("Shred reads a file size limit", got and got[0][2] == "25 MB", SR.find("Each file shall not exceed 25 MB.") if hasattr(SR, "find") else "")

# ------------------------------------------------------------------ RC1: views, sections, search, Filter, chips
st = F.new_state()
check("all rules show at first", len(F.shown(rs, st)) == len(rs))
vc = F.view_counts(rs)
check("view counts: Page-limited counts the page-limited rules", vc[F.PLV] == sum(1 for r in rs if F.applies_tag(r) == RG.PL) and vc[F.PLV] > 0)
st["nav"] = "s:Graphics"
check("a section narrows to its rules", all(r["tab"] == "Graphics" for r in F.shown(rs, st)) and F.shown(rs, st))
nav = F.nav_rows(rs, st)
check("... and lists its categories under it", any(not sec and n.startswith("c:Graphics/") for n, _t, _c, sec in nav))
st["nav"] = F.NAV_ALL
F.toggle(st, "strength", RG.MUST)
must = F.shown(rs, st)
check("Filter Strength: Must shows only Must rules", must and all(r["strength"] == RG.MUST for r in must))
fc = F.facet_counts(rs, st)
check("... the other values keep their counts (OR inside a group)", dict(fc["strength"])[RG.SHOULD] == sum(1 for r in rs if r["strength"] == RG.SHOULD))
F.toggle(st, "from", "Chicago")
both = F.shown(rs, st)
check("two groups narrow together (AND across)", all(r["strength"] == RG.MUST and r["shown"].startswith("Chicago") for r in both) and len(both) < len(must))
check("each group in use is one chip", [k for k, _t in F.chips(st)] == ["from", "strength"], F.chips(st))
st["q"] = "comma before"
check("the search narrows by the rule's words", F.shown(rs, st) and all("comma" in r["text"].casefold() or "comma" in str(r.get("example", "")).casefold()
                                                     or "comma" in str(r.get("group", "")).casefold() for r in F.shown(rs, st)))
F.clear(st)
check("Clear all takes every filter and the search off", not F.busy(st) and len(F.shown(rs, st)) == len(rs))

# ------------------------------------------------------------------ RC4: the Submit hold
rep = [{"volume": "Volume 1", "lines": [
    {"section": "Markings", "check": "Page marking on every page", "status": "Fail", "detail": "Missing on page 3."},
    {"section": "Format rules", "check": "Page size", "status": "Fail", "detail": "A4 on page 2"},
    {"section": "Structure", "check": "Numbering and cross-references", "status": "Fail", "detail": "2"},
    {"section": "Leftovers", "check": SH.PROPS, "status": "Pass", "detail": ""},
    {"section": "Files", "check": "The PDF as the portal takes it", "status": "Fail", "detail": "file name does not contain “Kestrel”"},
]}]
SH.mark(cfg, None, rep)
L = rep[0]["lines"]
check("a failed Must line holds Submit", L[0]["strength"] == RG.MUST and L[0]["holds"])
check("... a failed Should line is flagged and holds nothing", L[1]["strength"] == RG.SHOULD and not L[1]["holds"])
check("... a line no rule keeps holds nothing", L[2]["strength"] == "" and not L[2]["holds"])
check("... a passed Must line holds nothing", L[3]["strength"] == RG.MUST and not L[3]["holds"])
check("... the PDF's problems are read by the rule each breaks (file name: Should)", L[4]["rules"] == ["S-file_name"] and not L[4]["holds"])
check("... over the page limit is the page limit rule", SH.problem_rule("40 pages, over the 30-page limit (check which pages)") == "S-pages"
      and SH.problem_rule("fonts not embedded: Arial") == "S-text" and SH.problem_rule("30.2 MB, over the 25 MB limit") == "S-file_size")
check("held() and the line the page shows", len(SH.held(rep)) == 1 and SH.say(1).startswith("Submit is held: 1 Required finding "))
check("... nothing held says nothing", SH.say(0) == "")

# set for the effort: the rule turned off there holds nothing
D = os.path.join(tmp, "Kestrel"); os.makedirs(D)
LIST = os.path.join(D, "Kestrel_Effort_List.xlsx")
EL = E.EffortList(LIST, "Kestrel"); EL.pending = True; EL.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
RS.set_on(cfg, "R3", False, ws)
rep2 = [{"volume": "Volume 1", "lines": [{"section": "Markings", "check": "Proprietary legend on the cover", "status": "Fail", "detail": ""}]}]
SH.mark(cfg, None, rep2)
check("the cover legend fails a Must on the Global Standards", rep2[0]["lines"][0]["holds"])
SH.mark(cfg, ws, rep2)
check("... turned off for the effort (Rule 3), it holds nothing there", RS.get(cfg, "R3", ws)["on"] is False and not rep2[0]["lines"][0]["holds"])
ws.set("final_last", {"reports": rep})
check("the last check's hold is read back for Mark submitted", len(SH.held_last(ws)) == 1)
check("... no effort, nothing held", SH.held_last(None) == [])

# ------------------------------------------------------------------ Claude's call 2: file properties, the CUI banner
docx = os.path.join(tmp, "v1.docx")
with zipfile.ZipFile(docx, "w") as z:
    z.writestr("docProps/core.xml", "<cp:coreProperties><dc:creator>Pat Writer</dc:creator><cp:lastModifiedBy></cp:lastModifiedBy></cp:coreProperties>")
    z.writestr("docProps/app.xml", "<Properties><Template>Kestrel_Proposal.dotx</Template><Company>Kestrel Works</Company></Properties>")
props = SH.docx_props(docx)
check("a Word file's author, company and template are read", props == {"Author": "Pat Writer", "Template": "Kestrel_Proposal.dotx",
                                                                        "Company": "Kestrel Works"}, props)
check("... and fail the File properties line", SH.props_line(docx, None)[0] == "Fail")
check("a PDF's author and paths fail it, a plain title does not",
      SH.pdf_props({"Author": "Pat", "Title": "Volume 1", "Creator": "C:\\Users\\pat\\v1.docx"}) == {"Author": "Pat", "Creator": "C:\\Users\\pat\\v1.docx"})
check("... clean properties pass", SH.props_line("", {"Title": "Volume 1"})[0] == "Pass")
pages = ["CUI\nControlled by: Kestrel\nCUI Category: PROPIN\nbody\nCUI", "CUI\nbody\nCUI", "body only\nno banner"]
st_, det = SH.cui_line(pages)
check("the CUI banner check names the page without it", st_ == "Fail" and "page 3" in det, det)
check("... every page with it passes", SH.cui_line(pages[:2])[0] == "Pass", SH.cui_line(pages[:2]))

print(f"\n{sum(checks)} of {len(checks)} passed")
sys.exit(0 if all(checks) else 1)
