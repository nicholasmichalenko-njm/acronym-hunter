"""4.370.0: a made-up solicitation and two made-up matrices a person typed from it, for laying a matrix over the
solicitation. Fictional. WORKED is the set the cut-off was chosen on. HELD was written before the matcher was run on it
and only measures it. Each row: (its words, {a piece of the passage: what it should say}), "ok" Found, "look" Look At."""
import compliance as C

L, M, W = "Section L.docx", "Section M.docx", "Statement of Work.docx"
TEXT = [
    (L, "L.2", "Offerors shall submit proposals electronically through the Harbor Acquisition Portal no later than 2:00 p.m. local time on March 12, 2027."),
    (L, "L.2", "Proposals sent by e-mail or facsimile will not be accepted."),
    (L, "L.2", "Files shall not be password protected, encrypted or contain macros."),
    (L, "L.2", "No single file shall exceed 25 MB."),
    (L, "L.3", "The proposal shall be organized into the four volumes shown in Table L-1."),
    (L, "L.3", "Volume I, Technical, shall not exceed 40 pages."),
    (L, "L.3", "Volume II, Management, shall not exceed 25 pages."),
    (L, "L.3", "Volume III, Past Performance, shall not exceed 15 pages."),
    (L, "L.3", "Pricing information shall appear only in Volume IV."),
    (L, "L.4", "Text shall be single spaced in a font no smaller than 12 point Times New Roman."),
    (L, "L.4", "Tables and figures may use a font no smaller than 9 point."),
    (L, "L.4", "Page margins shall be at least one inch on all sides."),
    (L, "L.4", "Each volume shall include a list of acronyms and abbreviations."),
    (L, "L.4", "Foldout pages of 11 by 17 inches may be used for schedules and diagrams only, and each foldout counts as two pages."),
    (L, "L.5.1", "Describe the proposed port modernization design, including berths, cranes, utilities and stormwater controls."),
    (L, "L.5.1", "The offeror shall describe how its design keeps at least two berths open to cargo traffic during construction."),
    (L, "L.5.1", "The offeror shall identify every assumption made about existing underground utilities."),
    (L, "L.5.2", "The offeror shall provide an Integrated Master Schedule (IMS) covering the period from notice to proceed through final acceptance."),
    (L, "L.5.2", "The schedule shall show the critical path and no less than 30 days of schedule margin."),
    (L, "L.5.3", "The offeror shall provide its top ten program risks with likelihood, consequence and mitigation for each."),
    (L, "L.6.1", "Provide an organization chart showing the project office, key personnel, and every major subcontractor."),
    (L, "L.6.1", "The offeror shall describe its staffing approach, including how it will recruit and retain critical skills."),
    (L, "L.6.2", "The offeror shall propose a Project Manager, a Lead Civil Engineer, and a Safety Manager as key personnel."),
    (L, "L.6.2", "A resume of no more than two pages shall be provided for each key person."),
    (L, "L.6.2", "Each key person shall sign a letter of commitment."),
    (L, "L.6.3", "Describe how the offeror will manage subcontractors, flow down requirements and measure subcontractor performance."),
    (L, "L.7", "The offeror shall identify no more than three contracts performed within the last five years that are relevant in size, scope and complexity."),
    (L, "L.7", "The offeror shall send a past performance questionnaire to each reference listed."),
    (L, "L.8", "A basis of estimate shall be provided for every labor category and every material cost over $50,000."),
    (L, "L.8", "Offerors should round all prices to the nearest dollar."),
    (L, "L.9", "The oral presentation shall not exceed 60 minutes and 30 slides."),
    (L, "L.9", "The Project Manager must present."),
    (M, "M.2", "The Government will evaluate the extent to which the proposed design reduces disruption to cargo operations."),
    (M, "M.2", "The Government will evaluate the realism of the proposed schedule and the adequacy of schedule margin."),
    (M, "M.3", "The Government will evaluate the qualifications and availability of the proposed key personnel."),
    (M, "M.3", "Failure to propose all key personnel will result in a rating of Unacceptable for this factor."),
    (M, "M.4", "The Government will evaluate the recency and relevance of each contract submitted."),
    (W, "3.1", "The Contractor shall design all marine structures for a service life of 50 years."),
    (W, "3.1", "The Contractor shall design all marine structures to withstand a wind speed of 120 knots."),
    (W, "3.2", "The Contractor shall install three ship-to-shore cranes, each rated to lift no less than 65 tons."),
    (W, "3.2", "The Contractor shall test each crane at 125 percent of rated load before acceptance."),
    (W, "3.3", "The Contractor shall treat stormwater runoff before it is discharged to the harbor."),
    (W, "3.3", "The Contractor shall sample discharged water weekly and report the results to the Contracting Officer within 5 days."),
    (W, "3.4", "The Contractor shall maintain a site safety plan and hold a safety meeting every work day."),
    (W, "3.4", "The Contractor shall report any lost-time injury to the Contracting Officer within 24 hours."),
    (W, "3.5", "All control system passwords shall be changed every 90 days."),
    (W, "3.5", "The Contractor shall not connect the control system to the public internet."),
    (W, "3.6", "The Contractor shall deliver operation and maintenance manuals 60 days before final acceptance."),
    (W, "3.6", "The Contractor shall train no fewer than twelve Government operators on each crane."),
    (W, "3.7", "The Contractor shall provide a warranty of two years on all installed equipment."),
]
WORKED = [
    ("Submit proposals through the Harbor Acquisition Portal by 2:00 p.m. local time on March 12, 2027. E-mailed or faxed proposals will not be accepted.",
     {"submit proposals electronically": "ok", "sent by e-mail": "ok"}),
    ("Files must not be password protected or encrypted, or contain macros, and no single file may exceed 25 MB.",
     {"password protected": "ok", "single file": "ok"}),
    ("Volume I, Technical, shall not exceed 40 pages.", {"Volume I, T": "ok"}),
    ("Volume II, Management, shall not exceed 30 pages.", {"Volume II, M": "look"}),
    ("Pricing information shall appear only in Volume IV.", {"Pricing information": "ok"}),
    ("Text single spaced, 12 point Times New Roman or larger; margins at least one inch on all sides.",
     {"Text shall be single": "look", "Page margins": "ok"}),
    ("Provide an Integrated Master Schedule (IMS) from notice to proceed through final acceptance, showing the critical path and at least 30 days of schedule margin.",
     {"Integrated Master Schedule": "ok", "critical path": "ok"}),
    ("Provide an organization chart with the project office, key personnel and major subcontractors, and describe how subcontractors will be managed, requirements flowed down and performance measured.",
     {"organization chart": "ok", "manage subcontractors": "ok"}),
    ("Propose a Project Manager, Lead Civil Engineer and Safety Manager as key personnel; provide a resume of no more than two pages and a signed letter of commitment for each.",
     {"propose a Project Manager": "ok", "A resume of": "ok", "letter of commitment": "ok"}),
    ("Identify no more than five contracts performed within the last three years that are relevant in size, scope and complexity.",
     {"three contracts performed": "look"}),
    ("A basis of estimate should be provided for every labor category.", {"basis of estimate": "look"}),
    ("The oral presentation shall not exceed 45 minutes and 30 slides.", {"oral presentation": "look"}),
    ("The Contractor shall design all marine structures for a service life of 50 years.", {"service life": "ok"}),
    ("Install three ship-to-shore cranes rated to lift at least 65 tons and test each at 125 percent of rated load before acceptance.",
     {"ship-to-shore cranes": "ok", "125 percent": "ok"}),
    ("The Contractor shall connect the control system to the public internet.", {"not connect the control": "look"}),
    ("The Contractor shall report any lost-time injury within 24 hours.", {"lost-time injury": "look"}),
    ("Offerors shall hold an active ISO 9001 certification at time of award.", {}),
    ("Describe corporate commitment to small business mentoring.", {}),
    ("The Contractor shall provide a monthly status report to the Contracting Officer.", {}),
]
HELD = [
    ("The proposal shall be organized into the four volumes shown in Table L-1. Each volume shall include an acronym and abbreviation list.",
     {"organized into the four": "ok", "list of acronyms": "ok"}),
    ("Volume III, Past Performance, shall not exceed 15 pages.", {"Volume III, P": "ok"}),
    ("Tables and figures may use a font no smaller than 8 point.", {"Tables and figures": "look"}),
    ("Foldout pages (11 by 17 inches) may be used for schedules and diagrams only. Each foldout counts as two pages.", {"Foldout pages": "ok"}),
    ("Describe the proposed port modernization design, including berths, cranes and utilities.", {"port modernization": "look"}),
    ("Describe how the design keeps at least two berths open to cargo traffic during construction and identify all assumptions about existing underground utilities.",
     {"two berths open": "ok", "every assumption": "ok"}),
    ("Provide the top 10 program risks, with likelihood, consequence and mitigation for each.", {"top ten program": "ok"}),
    ("Send a past performance questionnaire to each reference listed.", {"past performance questionnaire": "ok"}),
    ("The Project Manager must present.", {"must present": "ok"}),
    ("The Government will evaluate the realism of the proposed schedule and the adequacy of schedule margin.", {"realism of the": "ok"}),
    ("The Government will evaluate the qualifications and availability of the proposed key personnel. Failure to propose all key personnel will result in a rating of Unacceptable.",
     {"qualifications and avail": "ok", "Failure to propose": "ok"}),
    ("Marine structures shall withstand a wind speed of 100 knots.", {"120 knots": "look"}),
    ("Treat stormwater runoff before it is discharged to the harbor; sample discharged water weekly and report results to the Contracting Officer within 5 days.",
     {"treat stormwater": "ok", "sample discharged": "ok"}),
    ("Maintain a site safety plan and hold a safety meeting every work day.", {"site safety plan": "ok"}),
    ("Control system passwords should be changed every 90 days.", {"passwords": "look"}),
    ("Deliver operation and maintenance manuals 30 days before final acceptance.", {"maintenance manuals": "look"}),
    ("Train at least twelve Government operators on each crane.", {"twelve Government": "ok"}),
    ("Provide a two-year warranty on all installed equipment.", {"warranty of two": "ok"}),
    ("The Contractor shall provide parking for Government inspectors.", {}),
    ("The Contractor shall submit a quality control plan within 30 days of award.", {}),
    ("Offerors shall describe their approach to community outreach.", {}),
]


def items(text=TEXT):
    out = []
    for n, (f, sec, t) in enumerate(text, 1):
        it = C.classify(t, "", (sec, ""), "SOW" if f == W else "") or {"text": t, "lead": "", "section": sec, "section_title": "", "type": "", "strength": "",
                                                    "modal": "", "actor": ""}
        out.append(dict(it, id=f"R{n:03d}", file=f, loc=f"p. {n}", page=n, decision="", key=C.text_key(t)))
    return out


def rows(made):
    return [{"n": n, "text": t, "ref": "", "own": {}} for n, (t, _w) in enumerate(made, 2)]


def count(over, made):
    """How the match did against what a person would say: found right, missed, wrong Found, and Look At that needn't be."""
    want = {}
    for n, (_t, w) in enumerate(made, 2):
        for part, how in w.items():
            got = [p for p in over.passages if part in p["text"]]
            assert len(got) == 1, (part, len(got))
            want[got[0]["id"]] = (n, how)
    c = {"right": 0, "missed": [], "wrong": [], "looks": []}
    for p in over.passages:
        s, ns = over.state(p["id"]), {k["row"]["n"] for k in over.links(p["id"])}
        n, how = want.get(p["id"], (None, "no"))
        if how == "no":
            (c["wrong"] if s == "ok" else c["looks"]).append((s, p["text"], ns)) if s != "no" else None
        elif s == "no" or n not in ns:
            c["missed"].append((how, p["text"], ns))
        elif s == how:
            c["right"] += 1
        else:
            (c["wrong"] if s == "ok" else c["looks"]).append((s, p["text"], ns, [k["why"] for k in over.links(p["id"])]))
    c["want"] = len(want)
    return c
