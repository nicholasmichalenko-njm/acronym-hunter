"""Shred's one-menu options (4.112.0; moved out of skqt/shredmenu.py in 4.256.0 for H3 of
claude/stationkeeper-hotkeys-direction.md, so Settings > Keyboard shortcuts lists them without the menu's window code).
Rules only (No AI); no Qt."""
import custinfo as CI


def _facts():
    return [lab for _g, items in CI.GROUPS for lab, _h in items if lab != "Set-aside"]   # Set-aside goes (his 09:59)


def groups():
    """(key, name, [(option key, words, what it is for)]) in the menu's order (To confirm 1)."""
    return [
        ("structure", "Structure", [("heading", "Customer Doc Heading", "A section or heading of the customer's document. "
                                     "Everything under it takes its reference")]),
        ("requirements", "Requirements", [
            ("instruction", "Response Instruction (L)", "What the proposal must contain or how it is laid out"),
            ("evaluation", "Evaluation Criterion (M)", "How the customer will judge the proposal"),
            ("requirement", "Work Requirement", "Work we must do after award, wherever it is written"),
            ("goes", "Goes with", "Supporting text: it goes with the requirement above (SM3)"),
            ("notreq", "Not a Requirement", "Looked at, and nothing to answer. It leaves the Not Marked Yet count; choose it again to take it back")]),
        ("submission", "Submission", [
            ("format", "Formatting Requirement", "Fonts, margins, page limits: into the Submission Check"),
            ("submit", "How to Submit", "The portal, copies, file names: into the Submission Check"),
            ("keydate", "Key Date", "Orals, a site visit, an industry day and the other dates: onto the calendar")]),
        ("deliverables", "Deliverables", [("deliverable", "Deliverable", "Something we hand in. Its kind and file are set on the "
                                           "Deliverables page")]),
        ("custinfo", "Customer info", [("contact", "Customer Contact Info", "A point of contact, into Customer information")]
         + [("fact:" + lab, "Customer Name" if lab == "Customer" else lab, f"{lab}, into Customer information") for lab in _facts()]),
        ("response", "For our response", [
            ("objective", "Customer Objective", "What the customer wants to achieve"),
            ("hot", "Hot button", "What the customer cares about most"),
            ("graphic", "Graphic need", "A concept that needs a graphic")]),
        # 4.121.0 (AC1; his card of 2026-12-04 23:58 MT, "Take them off Shred"): the acronym marks are off Shred's menu;
        # the customer's documents are read on Acronyms > Head start
        ("questions", "Questions", [("ask", "Ask a question", "For the customer (the Q&A log) or for our team (the Question log)")]),
        ("pieces", "Pieces", [("combine", "Combine the selected pieces", "One piece from the selected ones"),
                              ("split", "Split at the red line", "Two pieces, at the red line")]),
    ]
