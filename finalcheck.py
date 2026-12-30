"""The Submission Check's report (3.58.0 as Final Check, claude/stationkeeper-final-check-decisions-2026-11-05.md; 4.91.0:
the entry opens on it, claude/stationkeeper-submission-check-one-report-direction-2026-11-25.md): one report per volume,
on its Word file and its PDF together. Nine sections, each line Pass, Fail or Needs a person, with where and what to
do: Compliance, Page limits, Format rules, Structure, PDF against Word (4.361.0, finalpdf.py), Acronyms, Leftovers, Markings, Files. Every page counts against a
page limit until it is ticked out (the cover, the TOC, the acronym list, resumes, dividers). The markings checked are the
proprietary legend on the cover and the page marking on every page (FAR 52.215-1(e)). Reads only; nothing is changed.
Rules only; nothing leaves the PC.

4.91.0: a line that needs the volume's PDF says Needs the PDF, never a fail, so the report is of use from the first Word
draft; each line names the page where it is fixed ("open", a page key); whole() gives the lines that belong to the effort
and not to one volume (the RFP's written rules, the response elements, the package folder), which the older Final Checks
page held; stamp(), changed() and as_of() keep when the last check ran and say which files changed since.

4.92.0: the three sections he asked for are in subsections.py. Deliverables is a part of its own, for the whole effort,
and leads the report; each volume's part leads with Outline and Template (FIRST), then the nine sections above. The
order of the report: Deliverables, The whole effort, then each volume.

4.108.0: ctx one_file (the Submission Check on one file, in quick work from Quick tools): only what the file alone can
tell, so no Compliance and no Acronyms section (they read the effort's matrix and its acronym list); the caller leaves out
Outline, Template, the deliverables and the whole effort. Never a line that says a person must look for want of an effort.

run(volume, ctx) -> {"volume", "docx", "pdf", "lines": [{"section", "check", "status", "detail"}], "counts"}
volume: {"name", "docx", "pdf", "exclude": [kinds]}; ctx (each optional): std, matrix, rows (submission rules),
amendments (n), qa_report (Submission Check's report on the volumes), other_names, effort_name, size_mb, must_contain,
allowed_sizes, marking."""
import os, re
import formcheck as FM          # 3.68.0: customer forms
from counted import s as _pl
from saydate import moment as say_moment

PASS, FAIL, HUMAN, NEEDPDF = "Pass", "Fail", "Needs a person", "Needs the PDF"
STATUSES = (PASS, FAIL, HUMAN, NEEDPDF)
TITLE = "Submission Check"                 # 4.91.0: the name on the screen, in the export and in the effort record
WHOLE = "The whole effort"
OPENS = {"place": "Matrix > By Requirement", "library": "Documents", "audit": "Check a Draft", "checks": "Checks in detail",
         "outline": "Outline", "qa": "Acronyms in the volumes", "studio": "Template Studio",
         "deliverables": "Deliverables", "custqa": "Customer Q&A", "custinfo": "Customer", "setups": "Setup", "graphicsreview": "Graphics Review", "resumes": "Resumes",
         "pdfbeside": "The PDF beside Word", "draftacr": "Acronyms > First use", "acronyms": "Acronyms > Decide", "acrlist": "Acronyms > Lists"}   # where a line is fixed (4.125.0: the last two; 4.230.0: Lists, the Changes tab is gone)
OLD_PICTURES = "Pictures against Graphics Review"
FIRST = ("Outline", "Template")            # 4.92.0: a volume's part of the report leads with these two (subsections.py)
SECTIONS = ("Compliance", "Page limits", "Format rules", "Structure", "PDF against Word", "Acronyms", "Leftovers", "Markings", "Files")
EXCLUDE = (("cover", "The cover"), ("toc", "The table of contents"), ("acronyms", "The acronym list"),
           ("resumes", "Resumes"), ("dividers", "Dividers and blank pages"), ("appendices", "Appendices"))   # 3.66.0: appendices
LEGEND = "shall not be disclosed outside the Government"            # FAR 52.215-1(e) title page legend
PAGE_MARK = "Use or disclosure of data contained on this sheet"     # FAR 52.215-1(e) page marking
_MARKLINE = re.compile(r"(?i)use or disclosure of data|subject to the restriction|proprietary information|^\s*(page\s+)?\d+\s*$")
_TOC_LINE = re.compile(r"^(?P<t>[A-Z0-9][^\n]{2,120}?)\s*(?:\.{2,}|\s{2,}|\t)\s*\.*\s*(?P<n>(?:[A-Z]{1,4}[-\u2013.])?\d{1,4}(?:[-\u2013]\d{1,4})?)\s*$", re.M)


def _flat(s):
    return re.sub(r"\s+", " ", (s or "").replace("­", "").replace("-\n", "")).strip().lower()


# ------------------------------------------------------------------ the PDF
def read_pdf(path):
    """{"texts": [text per page], "meta": {Title, Author, ...}, "error"}."""
    out = {"texts": [], "meta": {}, "error": "", "sizes": []}
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(path)
    except Exception as e:  # noqa: BLE001
        out["error"] = "needs a password" if "password" in str(e).lower() else "does not open as a PDF"
        return out
    try:
        try:
            out["meta"] = {k: v for k, v in (pdf.get_metadata_dict() or {}).items() if v}
        except Exception:  # noqa: BLE001
            pass
        for i in range(len(pdf)):
            page = pdf[i]
            try:
                out["sizes"].append(tuple(page.get_size()))              # 3.66.0: points; an 11x17 sheet counts as more
            except Exception:  # noqa: BLE001
                out["sizes"].append((612.0, 792.0))
            try:
                tp = page.get_textpage()
                out["texts"].append(tp.get_text_range() or "")
                tp.close()
            except Exception:  # noqa: BLE001
                out["texts"].append("")
            page.close()
    finally:
        pdf.close()
    return out


def classify(texts):
    """{kind: [page numbers]} the pages each tick-out kind finds: the cover (page 1), the TOC, the acronym list,
    resumes, dividers and blank pages (under 15 words)."""
    out = {k: [] for k, _t in EXCLUDE}
    if texts:
        out["cover"] = [1]
    mode = ""
    for i, t in enumerate(texts, 1):
        head = _flat("\n".join(t.strip().splitlines()[:4]))
        bodytext = "\n".join(x for x in t.splitlines() if not _MARKLINE.search(x))   # a page marking alone is still blank
        words = len(re.findall(r"[A-Za-z]{2,}", bodytext))
        if i == 1:
            continue
        if re.search(r"\b(table of )?contents\b", head) and len(_TOC_LINE.findall(t)) >= 3:
            mode = "toc"
        elif mode == "toc" and len(_TOC_LINE.findall(t)) >= 5:
            pass
        elif re.search(r"\b(acronyms|abbreviations|acronym list)\b", head):
            mode = "acronyms"
        elif re.match(r"appendix\s+[a-z0-9]\b", head) or mode == "appendices":      # 3.66.0: from the first appendix on
            mode = "appendices"
        elif re.search(r"\b(resumes?|résumés?|key personnel resumes)\b", head):
            mode = "resumes"
        elif mode == "resumes" and not re.search(r"^\s*\d+(\.\d+)*\s+[A-Z]", t.strip().splitlines()[0] if t.strip() else ""):
            pass
        else:
            mode = ""
        if mode:
            out[mode].append(i)
        elif words < 15:
            out["dividers"].append(i)
    return out


def count_pages(texts, exclude, sizes=None, foldout=1, drop=None):
    """(pages counted, {kind: [pages left out]}). 3.66.0: a sheet larger than letter (an 11x17 foldout) counts as foldout
    pages when the volume's plan says so. 3.68.0: drop, the pages of customer forms that do not count."""
    found = classify(texts)
    out = {k: found[k] for k in exclude if found.get(k)}
    if drop:
        out["forms"] = sorted(drop)
    gone = {p for v in out.values() for p in v}
    n = 0
    for i in range(1, len(texts) + 1):
        if i in gone:
            continue
        w, h = (sizes[i - 1] if sizes and i - 1 < len(sizes) else (612.0, 792.0))
        n += foldout if max(w, h) > 1008 else 1                      # longer than 14 inches: a foldout
    return n, out


def plan_rules(ctx, name):
    """The sections and numbering plan of the volume this file is (by its name), else None."""
    import subreq as SR
    plans = (ctx or {}).get("part_plans") or {}
    key = next((k for k in plans if k == name or SR.match_volume(k, name)), None)
    if key is None:
        return None
    import partplan as PP

    class _R:
        data = {"part_plans": plans}
    return dict(PP.final_check_rules(_R, key) or {}, volume=key)


def limit_for(rows, name):
    import subreq as SR
    for r in SR.holding(rows):                          # 4.303.0 (SF-1): a limit only read holds nothing
        if r.get("kind", "Page limit") == "Page limit" and SR.match_volume(r.get("subject", ""), name):
            n = SR._limit_n(r.get("value", ""))
            if n:
                return n, r.get("subject", "")
    return None, ""


def limit_read(rows, name):
    """A page limit the app read for this volume and nobody confirmed: ' The app read a limit of 25 pages...' or ''."""
    import subreq as SR
    r = next((r for r in rows or () if SR.unconfirmed(r) and r.get("kind") == "Page limit" and SR.match_volume(r.get("subject", ""), name)), None)
    return f" The app read a limit of {r['value']} ({r['subject']}): confirm it on Submission Checklist to check against it." if r else ""


# ------------------------------------------------------------------ the report
def _line(section, check, status, detail="", open=""):
    return {"section": section, "check": check, "status": status, "detail": detail, "open": open}


def logged(text):
    """True for a line of the effort record written by this report, under today's name or the one before 4.91.0."""
    return str(text or "").startswith((TITLE + ":", "Final Check"))


def _counts(lines):
    return {s: sum(1 for x in lines if x["status"] == s) for s in STATUSES}


def _pages(nums, k=12):
    nums = list(nums)
    return ", ".join(map(str, nums[:k])) + (" ..." if len(nums) > k else "")


WORD_OPENS = "The Word file can be read"


def word_unread(path):
    """4.375.0 (E41): why this Word file cannot be read ("it is damaged or was cut short"), or "" when it can."""
    import zipfile
    import filecheck
    said = filecheck.why(path)
    if not said:
        try:
            import leftovers as LO
            with zipfile.ZipFile(path) as z:
                if z.testzip() or LO._parse(z.read("word/document.xml")).find(LO.W + "body") is None:
                    said = filecheck.DAMAGED
        except Exception:  # noqa: BLE001  a part that does not unpack or is not whole
            said = filecheck.unread(path) if not os.path.isfile(path) else filecheck.DAMAGED
    return said


def run(volume, ctx=None):
    ctx = ctx or {}
    name = volume.get("name") or os.path.splitext(os.path.basename(volume.get("docx") or volume.get("pdf") or ""))[0]
    docx, pdf = volume.get("docx") or "", volume.get("pdf") or ""
    has_docx, has_pdf = docx.lower().endswith((".docx", ".docm")) and os.path.isfile(docx), bool(pdf) and os.path.isfile(pdf)
    lines = []
    unread = word_unread(docx) if has_docx else ""      # 4.375.0 (E41): said once, and nothing else reads the file
    if unread:
        has_docx = False
        lines.append(_line("Files", WORD_OPENS, FAIL, f"{os.path.basename(docx)}: {unread}. Nothing in it was checked. Save it again in Word "
                           "or bring back a good copy, then check again."))
    P = read_pdf(pdf) if has_pdf else {"texts": [], "meta": {}, "error": "not set"}
    texts = P["texts"]
    no_pdf = _line("", "", NEEDPDF, "Set this volume's PDF to check this. Not a fail: the Word file is checked without it.")
    form_pages = set()

    # 1 compliance
    M = ctx.get("matrix")
    one = bool(ctx.get("one_file"))                     # 4.108.0: one file, no effort: what it alone can tell
    if one:
        pass
    elif M is None:
        lines.append(_line("Compliance", "Requirements placed in a section", HUMAN, "No compliance matrix in this effort."))
    else:
        import setupdoc as SD
        unp = SD.export_check(M)["unplaced"]
        lines.append(_line("Compliance", "Requirements placed in a section", FAIL if unp else PASS,
                           (f"{len(unp)} requirement{_pl(len(unp))} not placed: " + ", ".join(unp[:10]) + (" ..." if len(unp) > 10 else ""))
                           if unp else "Every requirement and context is placed.", "place"))
    if ctx.get("amendments") and not one:
        am = ctx["amendments"]                             # 4.361.0 (G1): each by name, and whether its signed form is here
        lines.append(_line("Compliance", "Amendments acknowledged", HUMAN, " ".join(a["said"] for a in am)
                           + ("" if all(a["here"] for a in am) else " Deliverables offers it.") + " Confirm each is acknowledged where the RFP asks.", "deliverables"))

    # 2 page limits
    limit, subject = limit_for(ctx.get("rows"), name)
    if not has_pdf:
        lines.append(dict(no_pdf, section="Page limits", check="Pages against the limit"))
    else:
        rules = plan_rules(ctx, name)
        exclude = volume.get("exclude") or ((rules or {}).get("exclude") or [])
        flines, fpages = FM.check(texts, (rules or {}).get("forms"), _line, PASS, FAIL, HUMAN)
        n, out = count_pages(texts, exclude, P.get("sizes"), (rules or {}).get("foldout", 1) if rules else 1, fpages["drop"])
        left = "; ".join(f"{dict(EXCLUDE + (('forms', 'Customer forms'),))[k].lower()} (page {_pages(v)})" for k, v in out.items())
        detail = f"{n} of {len(texts)} pages counted" + (f", leaving out {left}" if left else ", every page counted")
        if rules and not volume.get("exclude"):
            detail += f" (by the sections and numbering of {rules['volume']})"
        if not limit:
            lines.append(_line("Page limits", "Pages against the limit", HUMAN, detail + "." + (limit_read(ctx.get("rows"), name) or " No page limit found for this volume.")))
        else:
            lines.append(_line("Page limits", "Pages against the limit", FAIL if n > limit else PASS,
                               detail + f"; the limit is {limit} ({subject})" + (f": {n - limit} over." if n > limit else ".")))
        ticked = set(volume.get("exclude") or [])
        missing = [dict(EXCLUDE)[k] for k in ticked if not classify(texts).get(k)]
        if missing:
            lines.append(_line("Page limits", "Pages ticked out found", HUMAN, "Ticked out but not found in the PDF: "
                               + ", ".join(missing) + ". Check the count by hand."))
        lines += flines
        form_pages = set(fpages["form_pages"])

    # 3 format rules
    std = ctx.get("std")
    if unread:
        pass
    elif not has_docx:
        lines.append(_line("Format rules", "Against the standards", HUMAN, "No Word file for this volume."))
    elif std is None:
        lines.append(_line("Format rules", "Against the standards", HUMAN, "No standard for this volume (Template Sets > Other Templates > More > Effort Profiles)."))
    else:
        try:
            import prodfix as PF
            chk = PF.check(docx, std)
            errs = [f for f in chk.findings if f.get("severity") == "error"]
            areas = {}
            for f in errs:
                areas[f["area"]] = areas.get(f["area"], 0) + 1
            lines.append(_line("Format rules", "Against the standards", FAIL if errs else PASS,
                               ("; ".join(f"{n} in {a}" for a, n in sorted(areas.items(), key=lambda x: -x[1])) + ". Check a Draft lists each one.")
                               if errs else f"No errors against {std.get('name', 'the standard')}"
                               + (f" ({len(chk.findings)} warning{_pl(len(chk.findings))} or note{_pl(len(chk.findings))} in Check a Draft)." if chk.findings else "."), "audit"))
        except Exception as e:  # noqa: BLE001
            lines.append(_line("Format rules", "Against the standards", HUMAN, f"The Word file could not be checked ({type(e).__name__})."))
    if has_pdf:
        import pkgcheck as PK
        info = PK.read_pdf(pdf)
        allowed = tuple(ctx.get("allowed_sizes") or ("Letter",))
        fold, refused = PK.foldouts(info, ctx.get("rows"), allowed)         # 4.356.0 (D62): 11 x 17 foldouts are pages of their own
        odd = [str(k + 1) for k, (s, _l) in enumerate(info["sizes"]) if s not in allowed and k + 1 not in fold]
        said = [f"Not {' or '.join(allowed)} on page {_pages(odd)}."] if odd else []
        said += [f"11 x 17 on {PK.on_pages(fold)}: {PK.REFUSED}."] if fold and refused else []
        fine = f"Every {'other ' if fold else ''}page is {' or '.join(allowed)}." + (f" 11 x 17 foldouts: {PK.on_pages(fold)}." if fold else "")
        lines.append(_line("Format rules", "Page size", FAIL if said else PASS, " ".join(said) or fine))

    # 4 structure
    if has_docx:
        try:
            import xrefcheck as X
            pr = X.check(docx)["problems"]
            lines.append(_line("Structure", "Numbering and cross-references", FAIL if pr else PASS,
                               "; ".join(f"{p['kind']}: {p['text']}" for p in pr[:6]) + (" ..." if len(pr) > 6 else "") if pr
                               else "Figures and tables in order, every reference resolves.", "checks"))
        except Exception as e:  # noqa: BLE001
            lines.append(_line("Structure", "Numbering and cross-references", HUMAN, f"Not read ({type(e).__name__})."))
        try:                                                             # 4.361.0 (W19): an older picture than the approved one
            import incoming as IN
            old = IN.old_pictures(docx, ctx.get("graphics_review") or "", ctx.get("pictures_settled") or ())
            if old:
                lines.append(_line("Structure", OLD_PICTURES, FAIL, " ".join(old[:6]) + (" ..." if len(old) > 6 else ""), "graphicsreview"))
        except Exception as e:  # noqa: BLE001
            lines.append(_line("Structure", OLD_PICTURES, HUMAN, f"Not checked ({type(e).__name__})."))
        if ctx.get("recipes"):                                           # 3.66.0: the team's field recipes
            import fieldrecipes as FR
            rows = FR.check(FR.read_fields(docx), ctx["recipes"])
            bad = [r for r in rows if r["status"] == "differs"]
            miss = FR.missing_bookmarks(docx, ctx["recipes"])
            lines.append(_line("Structure", "Fields match the field recipes", FAIL if bad or miss else PASS,
                               "; ".join([f"{r['part']}: {r['code']} (the recipe {r['recipe']} says {r['expected']})" for r in bad[:5]]
                                         + [f"the bookmark {b} is missing" for b in miss])
                               + (" ..." if len(bad) > 5 else "") if bad or miss else
                               f"{FR.summary(rows)['matches']} field{_pl(FR.summary(rows)['matches'])} match a recipe."))
    if M is not None:                                # 4.21.0: the customer's required structure, checked at the end too
        try:
            import setupdoc as SD
            import structfrom as SF
            if SD.setup_of(M).get("required"):
                dr = SF.drift(M)
                lines.append(_line("Structure", "The required structure", FAIL if dr else PASS,
                                   "; ".join(t for _k, t in dr[:5]) + (" ..." if len(dr) > 5 else "") if dr else
                                   "Our outline holds every required heading, by its name and in its order.", "outline"))
        except Exception as e:  # noqa: BLE001
            lines.append(_line("Structure", "The required structure", HUMAN, f"Not checked ({type(e).__name__})."))

    # the PDF against its Word file (4.361.0, PW-1): and what the PDF alone can tell, the contents' page numbers with it
    import finalpdf as PW
    lines += PW.lines(docx if has_docx else "", pdf if has_pdf else "", _line, ctx.get("marking") or "", not one)

    # 5 acronyms
    qr = ctx.get("qa_report")
    if one or unread:
        pass
    elif not has_docx:
        lines.append(_line("Acronyms", "First use and the list", HUMAN, "No Word file for this volume."))
    elif not qr:
        lines.append(_line("Acronyms", "First use and the list", HUMAN, "No effort acronym list to check against (Acronyms > Scan)."))
    else:
        import volcheck as V
        mine = {os.path.basename(docx), os.path.splitext(os.path.basename(docx))[0], name}
        rows = [x for k in ("first_use", "acronym_list", "banned") for x in (qr.get(k) or []) if x.get("volume") in mine]
        bad = [x for x in rows if x.get("level") == V.BAD]
        warn = [x for x in rows if x.get("level") == V.WARN]
        lines.append(_line("Acronyms", "First use, the volume's list, banned words", FAIL if bad else PASS,
                           (f"{len(bad)} to fix" + (f", {len(warn)} to check" if warn else "") + ": "
                            + "; ".join(f"{x.get('term') or x.get('found', '')} ({x.get('state') or x.get('phrase', '')})" for x in bad[:6])
                            + (" ..." if len(bad) > 6 else "") + ". Acronyms in the volumes lists each.") if bad else
                           ("Defined at first use; the list matches use" + (f"; {len(warn)} to check in Acronyms in the volumes." if warn else ".")), "qa"))
        s_ = qr.get("summary") or {}
        if s_.get("missing") or s_.get("not_approved"):
            lines.append(_line("Acronyms", "Terms in the effort list and approved", HUMAN,
                               f"Across the volumes checked: {s_.get('missing', 0)} not in the effort list, {s_.get('not_approved', 0)} with no definition yet.", "qa"))

    if has_docx and not one and ctx.get("acr_checks") is not None:     # 4.125.0 (AC5): from the last Check the drafts
        lines += acr_figure_lines(docx, ctx, name)

    # 6 leftovers
    if has_docx:
        import leftovers as LO
        left = "Setup text, hidden text, comments, tracked changes, placeholders"
        try:
            r = LO.check(docx)
            lines.append(_line("Leftovers", left, FAIL if any(r["counts"].values()) else PASS, LO.summary(r), "checks"))
        except Exception as e:  # noqa: BLE001  4.375.0 (E41): a part of the file that is damaged costs its own line
            lines.append(_line("Leftovers", left, FAIL, f"Not checked: a part of the Word file is damaged ({type(e).__name__}). Save it again in Word, then check again.", "checks"))
        names = [n for n in (ctx.get("other_names") or []) if n and len(n) > 3]
        if names:
            try:
                import techedit as T
                body = " ".join(p["text"] for p in T.read(docx)[0])
                hit = sorted({n for n in names if re.search(r"\b" + re.escape(n) + r"\b", body, re.I)})
                lines.append(_line("Leftovers", "Another effort's name", FAIL if hit else PASS,
                                   "Found: " + ", ".join(hit) if hit else "No other effort's name in the text."))
            except Exception as e:  # noqa: BLE001  E41
                lines.append(_line("Leftovers", "Another effort's name", HUMAN, f"Not checked ({type(e).__name__})."))
    if has_docx or has_pdf:                                 # 4.270.0 (RC-C, rule S-meta): author, company, template, paths
        import submithold as SH
        st, det = SH.props_line(docx if has_docx else "", P["meta"] if has_pdf else None)
        lines.append(_line("Leftovers", SH.PROPS, st, det))
    if has_pdf:
        meta = {k: v for k, v in P["meta"].items() if k in ("Title", "Subject", "Keywords")}   # 4.270.0: author and paths are File properties
        lines.append(_line("Leftovers", "PDF properties", HUMAN if meta else PASS,
                           ("Check these are meant to go out: " + "; ".join(f"{k}: {v}" for k, v in meta.items())) if meta
                           else "No title, subject or keywords set."))

    # 7 markings
    if not has_pdf:
        lines.append(dict(no_pdf, section="Markings", check="Proprietary legend on the cover"))
    else:
        flat = [_flat(t) for t in texts]
        legend = _flat(LEGEND)
        on_cover = any(legend in flat[i] for i in range(min(2, len(flat))))
        lines.append(_line("Markings", "Proprietary legend on the cover", PASS if on_cover else FAIL,
                           "Found on the cover." if on_cover else "The FAR 52.215-1(e) legend (" + LEGEND + "...) is not on the "
                           "cover or the page after it."))
        mark = _flat(ctx.get("marking") or PAGE_MARK)
        mark = " ".join(mark.split()[:8])
        miss = [i for i, f in enumerate(flat, 1) if i > 1 and mark not in f and i not in classify(texts)["dividers"]
                and i not in form_pages]                     # 3.68.0: a customer form carries its own marking
        lines.append(_line("Markings", "Page marking on every page", FAIL if miss else PASS,
                           f"Missing on page {_pages(miss)}." if miss else "On every page after the cover."))
        if ctx.get("cui"):                                  # 4.270.0 (RC-C, rule C-cui_banner): only when the effort is CUI
            import submithold as SH
            st, det = SH.cui_line(texts, set(classify(texts)["dividers"]))
            lines.append(_line("Markings", SH.CUI_CHECK, st, det))

    # 8 files
    if not has_pdf:
        lines.append(dict(no_pdf, section="Files", check="The PDF as the portal takes it"))
    else:
        import pkgcheck as PK
        import filerule as NR
        r = PK.check([pdf], [x for x in (NR.rule(ctx.get("rows")),) if x], ctx.get("size_mb"), ctx.get("must_contain") or (), (),
                     tuple(ctx.get("allowed_sizes") or ("Letter",)), ctx.get("solicitation") or "")
        f = r["files"][0]
        probs = [p for p in f["problems"] if "page size" not in p]
        lines.append(_line("Files", "The PDF as the portal takes it", FAIL if probs else HUMAN if r["names"] else PASS,
                           "; ".join(probs) if probs else f"{f['pages']} pages, {f['mb']:.1f} MB, fonts embedded, searchable text"
                           + (f"; {'; '.join(f['notes'])}" if f["notes"] else "") + "."))
    if ctx.get("datum_line"):                               # 4.47.1 (decision 36): what the checks above worked from
        none = ": none" in ctx["datum_line"]
        at = max([i for i, x in enumerate(lines) if x["section"] == "Format rules"], default=len(lines) - 1) + 1   # with its section
        lines.insert(at, _line("Format rules", "Working from", HUMAN if none else PASS,
                               ctx["datum_line"] + (". The standards checked are Stationkeeper's own defaults." if none else ".")))
    if ctx.get("first", True) and not unread:               # 4.92.0: Outline and Template lead the volume's part
        import subsections as SS
        lines = SS.volume_lines(dict(volume, name=name), ctx) + lines
    for x in lines:
        x.setdefault("open", "")
    return {"volume": name, "docx": docx, "pdf": pdf, "lines": lines, "counts": _counts(lines)}


# ------------------------------------------------------------------ 4.91.0: the whole effort
def whole(ctx=None):
    """The lines that belong to the effort and not to one volume, which the Final Checks page held: the RFP's written
    rules (ctx delivery: custinfo.delivery, where the proposal goes, for a person to confirm; written: [{"text", "check", "phrase", "done"}], docx: the volumes' Word files), the response elements
    (ctx elements: elementcheck's rows, or None with no response structure) and the package folder (ctx package:
    pkgcheck's result, or None with no folder chosen). Reads only: a phrase found is not ticked here. Same shape as run()."""
    ctx = ctx or {}
    lines = []
    nay = ctx.get("not_amended") or []                       # 4.322.0 (QA-3, call h): a warning, never a fail
    if nay:
        lines.append(_line("Compliance", "Requirements changed by an answer", HUMAN,
                           f"{len(nay)} not in an amendment yet: " + ", ".join(nay[:6]) + (" ..." if len(nay) > 6 else "")
                           + ". Confirm the amendment has them, or answer the requirement as the solicitation has it.", "custqa"))
    for x in ctx.get("delivery") or []:                      # 4.328.0 (OS-3): where it goes, for a person to confirm; never a fail
        goes = "Confirm this is where the proposal goes." if x["label"] == "Submit to" else "Confirm this is where the work is delivered."
        lines.append(_line("Delivery", x["label"], HUMAN, f"{x['value'].rstrip('. ')} ({x['from']}). {goes}" if x["value"]
                           else f"Not filled in. Usually: {x['hint']}.", "custinfo"))
    if ctx.get("resumes"):                                   # 4.369.0 (RP-2): his answers counted, never judged, so never a fail
        import resumecheck as RC
        n = ctx["resumes"]
        bad = isinstance(n, str)                             # why they could not be counted
        left = bad or n["missing"] + n[RC.CHANGE] + n["open"] + n[RC.UNREAD]
        lines.append(_line("Compliance", "Resumes", HUMAN if left else PASS, n if bad else RC.says(n) if left else "Every heading of every resume is marked OK or Not Needed.", "resumes"))
    wr = ctx.get("written") or []
    if wr:
        import excerpts as EX
        docx = [p for p in (ctx.get("docx") or []) if os.path.isfile(p) and not word_unread(p)]   # E41: its own part says so
        gone, untick, nofile = [], 0, 0
        for r in wr:
            if r.get("check") == "phrase" and r.get("phrase"):
                if not docx:
                    nofile += 1
                    continue
                miss = []
                for p in docx:
                    got = EX.phrase_in(p, r["phrase"])
                    if not (got["headers"] or got["footers"] or got["body"]):
                        miss.append(os.path.basename(p))
                if miss:
                    gone.append(f"\u201c{r['phrase']}\u201d is not in " + ", ".join(miss))
            elif not r.get("done"):
                untick += 1
        said = "; ".join(gone[:5]) + (" ..." if len(gone) > 5 else "")
        rest = ([f"{untick} for a person to tick"] if untick else []) + ([f"{nofile} with no Word volume to look in"] if nofile else [])
        lines.append(_line("Written rules", "The RFP's written rules", FAIL if gone else HUMAN if rest else PASS,
                           ((said + ". ") if gone else "") + ("; ".join(rest).capitalize() + "." if rest else "")
                           if gone or rest else f"{len(wr)} written rule{_pl(len(wr))}: each phrase is in every volume, each of the others is ticked.",
                           "checks"))
    if "elements" in ctx:
        el = ctx["elements"]
        if el is None:
            lines.append(_line("Structure", "Response elements", HUMAN, "No response structure in this effort yet.", "outline"))
        else:
            lines.append(_line("Structure", "Response elements", FAIL if el else PASS,
                               "; ".join(f"{r.get('volume', '')}: {r.get('check', '')} {r.get('element', '')}".strip() for r in el[:6])
                               + (" ..." if len(el) > 6 else "") if el else
                               "Every element the RFP names is in its volume, in the RFP's order and in its part.", "checks"))
    if "package" in ctx:
        pk = ctx["package"]
        if pk is None:
            lines.append(_line("Files", "The package folder", HUMAN, "No package folder chosen yet: the folder with the PDFs you will upload.", "checks"))
        else:
            n, miss, named = pk.get("problems", 0), list(pk.get("missing") or []), list(pk.get("names") or [])
            asks = (f" The customer's file name rule, not confirmed yet, does not fit {', '.join(named[:4])}{' ...' if len(named) > 4 else ''}: Use These Words there "
                    "holds every name to it.") if named else ""          # 4.361.0 (G10)
            lines.append(_line("Files", "The package folder", FAIL if n or miss else HUMAN if named else PASS,
                               (f"{n} problem{_pl(n)} in {len(pk.get('files') or [])} PDF{_pl(len(pk.get('files') or []))}" + (". No file for: " + ", ".join(miss[:6]) if miss else "") + ".")
                               + asks if n or miss else asks.strip() or f"{len(pk.get('files') or [])} PDF{_pl(len(pk.get('files') or []))}, each as the portal takes it; every required file is there.",
                               "checks"))
    return {"volume": WHOLE, "docx": "", "pdf": "", "whole": True, "lines": lines, "counts": _counts(lines)}


def _mtime(p):
    try:
        return int(os.path.getmtime(p)) if p and os.path.isfile(p) else 0
    except OSError:
        return 0


def stamp(reports, when=None):
    """What the effort keeps of the last check: when it ran, each file's saved time then, and the report itself."""
    import datetime
    when = when or datetime.datetime.now()
    files = {p: _mtime(p) for r in reports for p in (r.get("docx"), r.get("pdf")) if p}
    return {"at": when.strftime("%Y-%m-%d %H:%M"), "files": files, "reports": reports}


def changed(last, volumes=()):
    """The volumes (by name) whose Word file or PDF was saved, set or replaced since the last check."""
    files = (last or {}).get("files") or {}
    out = []
    for r in (last or {}).get("reports") or []:
        if r.get("whole"):
            continue
        now = next((v for v in volumes if v.get("docx") == r.get("docx")), None)
        if any(p and _mtime(p) != files.get(p) for p in (r.get("docx"), r.get("pdf"))) or (now is not None and (now.get("pdf") or "") != (r.get("pdf") or "")):
            out.append(r["volume"])
    return out


def as_of(last, today=None):
    """"today 14:02" or "Nov 27, 14:02": when the last check ran, for the page's line."""
    import datetime
    try:
        at = datetime.datetime.strptime((last or {}).get("at", ""), "%Y-%m-%d %H:%M")
    except ValueError:
        return ""
    today = today or datetime.date.today()
    return f"today {at:%H:%M}" if at.date() == today else f"{at:%b} {at.day}, {at:%H:%M}"


def export(path, reports, effort="", when=None):
    """The report in Excel: a Summary sheet (one row per volume) and one sheet per volume."""
    import datetime
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    when = when or datetime.datetime.now()
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Summary"
    ws.append([TITLE, effort, f"{when:%Y-%m-%d %H:%M}"])
    ws.append(["Volume", "Word file", "PDF", PASS, FAIL, HUMAN, NEEDPDF])
    for r in reports:
        ws.append([r["volume"], os.path.basename(r["docx"]), os.path.basename(r["pdf"]), r["counts"][PASS], r["counts"][FAIL], r["counts"][HUMAN], r["counts"].get(NEEDPDF, 0)])
    fills = {PASS: "DCFCE7", FAIL: "FEE2E2", HUMAN: "FEF3C7", NEEDPDF: "E0E7FF"}
    used = set()
    for r in reports:
        t = re.sub(r"[\[\]:*?/\\]", "", r["volume"])[:28] or "Volume"
        while t in used:
            t = t[:26] + str(len(used))
        used.add(t)
        sh = wb.create_sheet(t)
        sh.append(["Section", "Check", "Result", "Detail", "Where it is fixed"])
        for x in r["lines"]:
            sh.append([x["section"], x["check"], x["status"], x["detail"], OPENS.get(x.get("open") or "", "")])
            sh.cell(sh.max_row, 3).fill = PatternFill("solid", fgColor=fills[x["status"]])
        for c in sh[1]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1E3A8A")
        for col, wdt in zip("ABCDE", (16, 34, 16, 90, 30)):
            sh.column_dimensions[col].width = wdt
        for row in sh.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
    for c in ws[2]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1E3A8A")
    for col in "ABC":
        ws.column_dimensions[col].width = 36
    wb.save(path)
    return path


def acr_figure_lines(docx, ctx, volume=""):
    """4.125.0 (AC5 of claude/stationkeeper-acronyms-direction.md): the volume's last Check the drafts (Acronyms > Our
    drafts): the terms used only in figures (each still needs a spelled-out first use in the text), the meanings that
    differ, the figures that could not be read. Never a pass without a check of this very file."""
    import acrchecks as AK
    chk = "Figures and meanings"
    snap = _volume_check(ctx.get("acr_checks") or {}, docx, volume)
    if snap == "shared":
        return [_line("Acronyms", chk, HUMAN, "Two volumes have a Word file of this name; the check of this one could not "
                      "be told apart. Give the drafts their own names, then Scan again on Acronyms > Decide.", "draftacr")]
    if not snap:
        return [_line("Acronyms", chk, HUMAN, "This Word file has not been read on Acronyms > Decide (Scan again "
                      "reads its figures too).", "acronyms")]
    terms = snap.get("terms") or {}
    only = sorted((t for t, e in terms.items() if e.get("figures") and not e.get("text")), key=str.casefold)
    differ = [r["term"] for r in AK.changes(None, snap, ctx.get("acr_listed") or {}, ctx.get("acr_customer") or {}) if r["kind"] == AK.DIFFER]
    unread = list(snap.get("unread") or [])
    bits = ([f"{len(only)} term{'s' if len(only) != 1 else ''} only in figures ({', '.join(only[:6])})"] if only else []) + \
           ([f"{len(differ)} meaning{'s differ' if len(differ) != 1 else ' differs'} ({', '.join(differ[:6])})"] if differ else []) + \
           ([f"{len(unread)} figure{'s' if len(unread) != 1 else ''} could not be read ({', '.join(unread[:4])})"] if unread else [])
    when = f" As of the check of {say_moment(snap.get('at', ''))}; Acronyms > Lists marks each meaning that differs, First use each term only in a figure."
    status = FAIL if only or differ else (HUMAN if unread else PASS)
    return [_line("Acronyms", chk, status, ("; ".join(bits) + "." if bits else "Every figure read; no term only in a figure; "
                  "no meaning differs.") + when, "acrlist")]


def _volume_check(checks, docx, volume):
    """4.125.1: the newest check of this volume's draft. Checks are kept by volume; two volumes whose drafts share a file
    name never lend each other their check: the volume's own name decides, else the one volume with that file name."""
    got = checks.get(os.path.basename(docx)) or []
    if isinstance(got, dict):                       # 4.125.0's form: one check per file name
        got = [got]
    mine = [s for s in got if s.get("volume") == volume]
    if mine:
        return mine[0]
    if len(got) == 1:
        return got[0]
    return "shared" if got else None
