"""The "?" card on every option of Shred's menu (4.113.0; step SM2 of claude/stationkeeper-shred-one-menu-direction.md,
section 2; UX decisions 170, 166, 206, 244 and 245; his words of 2026-12-04 09:47 MT on the board: "Yes with an info or
hover that clearly tells the user what they should assign this with"). Each card says what the option is for; for the
three requirement kinds, who the piece is about (part 166); where such words usually are; the words that usually mark
it; and where the mark goes. The words agreed in 204, 244 and 245 are used where they exist; the rest are the build
session's, written in the same pattern (open item 86). Every example is generic and invented; none is a team's or a
customer's (the clean-app rule). The card words are for a person reading them: they are not rules and are never used
to suggest a mark (part 245). Standard library only; nothing leaves the PC."""
import re

import custinfo as CI

# The lines of a card, in the order they show. A card holds only the lines it has.
WHAT, WHO, WHERE, WORDS, GOES, HOW = ("What it is for", "Who it is about", "Where it usually is", "Example words",
                                      "Where it goes", "How")
ORDER = (WHO, WHAT, WHERE, WORDS, HOW, GOES)      # 4.118.0 (B28): a card leads with who the piece is about (part 166)

CARDS = {
    # ---- Structure (section 3 of the direction page; S7)
    "heading": {
        WHAT: "A section or heading of the customer's document. It is structure only, never the requirement itself.",
        WHERE: "A numbered line such as L.3.2 or Section C, or a bookmark of the PDF. Lines the app suggests are drawn dashed.",
        GOES: "The customer's structure: every piece under it takes its customer reference, and the section a requirement "
              "is suggested to go under comes from it.",
    },
    # ---- Requirements (170, 166; the direction page's words for L and Work Requirement)
    "instruction": {
        WHAT: "What the proposal must contain or how it is laid out.",
        WHO: "The offeror or the proposal.",
        WHERE: "Section L, or whatever part tells offerors what to submit and how.",
        WORDS: "\"The offeror shall describe...\", \"The proposal shall include...\"",
        GOES: "The compliance matrix, under the section suggested from the heading above.",
    },
    "evaluation": {
        WHAT: "How the customer will judge the proposal.",
        WHO: "The Government or its evaluators, judging the proposal.",
        WHERE: "Section M, or the evaluation factors for award. It often closes an instruction (L) item.",
        WORDS: "\"will be evaluated on\", \"the Government will assess\", \"is more important than\"",
        GOES: "The compliance matrix. Its importance is set on Matrix, By requirement.",
    },
    "requirement": {
        WHAT: "Work we must do after award, wherever it is written.",
        WHO: "The contractor, or the system or product delivered.",
        WHERE: "A statement of work (SOW, PWS or SOO) or Section C. Not every document called a SOW holds only this.",
        WORDS: "\"The contractor shall provide...\", \"The system shall...\"",
        GOES: "The compliance matrix.",
    },
    "goes": {      # 4.128.0 (SM3; section 3 of the direction page: lead and supporting text)
        WHAT: "Supporting text: what explains a requirement, the bullets after a lead-in included. It is not a requirement "
              "of its own. An Evaluation Criterion (M) that closes an instruction (L) item goes with that L and stays a criterion.",
        WHERE: "Just under the piece that says shall, must or will: \"The offeror shall address the following:\" and the "
               "bullets after it.",
        HOW: "Select the text (Ctrl+click for several pieces), press Goes with, and check the requirement it names; Enter "
             "takes it, or pick another above. Press it again to take it off.",
        GOES: "The compliance matrix, in its requirement's cell and section; from there to the outline and the setup.",
    },
    # ---- Submission (answers 4 and 6)
    "format": {
        WHAT: "A rule for how the proposal looks: fonts, margins, page size, page limits.",
        WHERE: "Section L's preparation instructions, or a section on preparing the proposal.",
        WORDS: "\"12-point\", \"one-inch margins\", \"shall not exceed 25 pages\"",
        GOES: "The Submission Checklist, under Submission Check.",
    },
    "submit": {
        WHAT: "How and where the proposal is handed in: the portal, the copies, the file names and formats.",
        WHERE: "Section L's submission instructions, the cover letter, or the delivery block of the standard form.",
        WORDS: "\"submitted electronically via\", \"one original and two copies\", \"file names shall\"",
        GOES: "The Submission Checklist, under Submission Check.",
    },
    "keydate": {
        WHAT: "A date to meet other than the proposal and questions due: answers expected, intent to bid, a site visit or "
              "industry day, oral presentations, or another date you name.",
        WHERE: "The cover letter, Section L, or an amendment.",
        WORDS: "\"oral presentations will be held\", \"site visit\", \"no later than\"",
        GOES: "The effort's calendar (Overview > Calendar). Proposal due and Questions due are in Customer info.",
    },
    # ---- Deliverables (answer 5; the direction page's words)
    "deliverable": {
        WHAT: "Something we hand in: a volume, a form, a file or a redline.",
        WHERE: "Section L's list of volumes, Section J's list of attachments, or a form to complete and return.",
        WORDS: "\"shall submit\", \"complete and return\", \"Attachment J-\"",
        GOES: "The Deliverables list. Its kind and file are set on the Deliverables page.",
    },
    # ---- Customer info: Contact (244, 245)
    "contact": {
        WHAT: "A person or office the customer names for this solicitation, and how to reach them.",
        WHERE: "The cover letter; the first pages of the solicitation; the questions and submission instructions.",
        WORDS: "\"Contracting Officer\", \"point of contact\", \"submit questions to\"",
        GOES: "Customer information, on the Overview.",
    },
    # ---- 4.306.0 (SF-4): said of a sentence nobody has to answer
    "notreq": {
        WHAT: "A piece that reads like a requirement and asks nothing of us, so it leaves the Not Marked Yet count.",
        WHERE: "Background, notices, and what the customer itself will do.",
        WORDS: "\"the Government will provide\", \"award will be made\", \"should there be a conflict\"",
        GOES: "Nowhere. It stays on the page with its label, and choosing it again takes it back.",
    },
    # ---- For our response: Objective (244, 245), Hot button (204), Graphic need (244, 245)
    "objective": {
        WHAT: "A result the customer says they want from this work.",
        WHERE: "The background, the purpose, or the scope at the start of the statement of work.",
        WORDS: "\"the objective of this effort is\", \"the Government seeks to\", \"the goal is\"",
        GOES: "The objectives list, mapped to the sections that answer it, and the author packet of each.",
    },
    "hot": {
        WHAT: "Something the customer cares about most that is not a scored factor: a worry, a priority, a problem they "
              "have had before.",
        WHERE: "The background or purpose; the cover letter; answers to questions; words repeated across documents.",
        WORDS: "\"of particular concern\", \"critical to mission success\", \"the Government has experienced\"",
        GOES: "The hot buttons on the Overview, and the author packet of each section it is mapped to.",
    },
    "graphic": {
        WHAT: "An idea that would be clearer as a picture.",
        WHERE: "A process in a long paragraph; parts that relate to each other; a timeline in words.",
        WORDS: "\"the process consists of\", \"interfaces with\", \"in the following phases\"",
        GOES: "The graphic needs, on Graphics.",
    },
    # ---- Acronyms, abbreviations and units (answer 2; the Unit card is 244 and 245)
    "acronym": {
        WHAT: "A short form made of the first letters of words, with what it stands for.",
        WHERE: "Anywhere; often spelled out in brackets at its first use, or in the customer's own list.",
        WORDS: "\"Statement of Work (SOW)\", \"(PWS)\"",
        GOES: "The effort's acronym list. The customer's are listed on Acronyms > Head start.",
    },
    "abbrev": {
        WHAT: "A shortened word or phrase that is not made of first letters, with what it stands for.",
        WHERE: "Tables, forms and headings, where room is short.",
        WORDS: "\"approx.\", \"Govt\", \"No.\"",
        GOES: "The effort's acronym list.",
    },
    "unit": {
        WHAT: "A unit and what it means.",
        WHERE: "Tables, specifications, and requirements with numbers.",
        WORDS: "A number followed by a short unit, such as \"250 nmi\" or \"15 kPa\".",
        GOES: "The Units of Measurement table.",
    },
    # ---- Questions (answer 9)
    "ask": {
        WHAT: "A question this piece raises, typed in the menu.",
        WHERE: "Anywhere the customer's words are unclear, or something is missing or contradicts another document.",
        GOES: "For the customer: the Q&A log (Overview > Customer Q&A), for the official Q&A submission. For our team: "
              "the Question log on Authors.",
    },
    # ---- Pieces (answer 10)
    "combine": {
        WHAT: "One piece from two or more that the reader cut apart.",
        HOW: "Select the pieces (Ctrl+click), then press it. The right-click on the page does the same.",
    },
    "split": {
        WHAT: "Two pieces from one that the reader ran together.",
        HOW: "Click in the piece where it should break; the red line shows the place. The right-click does the same.",
    },
}

# Customer info: a fact of Customer information. Where it usually is comes from custinfo's own hint where it has one.
FACT_WHAT = {
    "Customer": "The customer's name, as the solicitation gives it.",
    "Department": "The department the buying agency sits under.",
    "Agency or sub-agency": "The agency, or the part of it, that is buying.",
    "Buying office": "The office that issued the solicitation.",
    "Buying office address": "The address of the office that issued the solicitation.",
    "Office that manages the contract": "The office that will administer the contract after award.",
    "Paying office": "The office that will pay the invoices.",
    "Program office or end user": "The office or the people who will use what is bought.",
    "Solicitation number": "The customer's number for this solicitation.",
    "Solicitation type": "What kind of request this is: RFP, RFQ, RFI and the like.",
    "Issue date": "The date the solicitation was issued.",
    "NAICS": "The industry code the customer assigned, with its size standard.",
    "Contract type": "How the contract will be priced, such as firm-fixed-price or cost-plus.",
    "Period of performance": "How long the work runs, with any option periods.",
    "Place of performance": "Where the work will be done.",
    "Security clearance": "The clearance the work needs.",
    "Proposal due": "The date, time and time zone the proposal is due.",
    "Questions due": "The last date and time to send the customer questions.",
    "Submit to": "Where the proposal is sent.",
    "Deliver to": "Where what is bought is delivered.",
}
FACT_WORDS = {
    "NAICS": "\"NAICS\", \"size standard\"",
    "Contract type": "\"firm-fixed-price\", \"cost-plus-fixed-fee\"",
    "Period of performance": "\"period of performance\", \"base year\", \"option year\"",
    "Proposal due": "\"proposals are due\", \"no later than\"",
    "Questions due": "\"questions shall be submitted by\"",
    "Security clearance": "\"Top Secret\", \"DD 254\"",
}
_EFFORT_DETAIL_WHERE = "The cover page and the first section; the standard forms."     # 245, Effort detail


_SAYS_WHERE = re.compile(r"\b(block|Section [A-Z])\b")             # 4.118.0 (B28): a hint that names a form block or a section


def fact_card(label):
    hint = (CI.HINT.get(label) or "").strip()
    card = {WHAT: FACT_WHAT.get(label) or f"The {label.lower()} of this solicitation."}
    card[WHERE] = (hint.rstrip(".") + ".") if hint and _SAYS_WHERE.search(hint) else _EFFORT_DETAIL_WHERE
    if label in FACT_WORDS:
        card[WORDS] = FACT_WORDS[label]
    goes = "Customer information, on the Overview."
    if label in CI.SHARED:
        goes = "Customer information, on the Overview; the same one value as on Effort Settings."
    if label in ("Proposal due", "Questions due"):
        goes = "Customer information, on the Overview, read as a date; it shows on the calendar."
    card[GOES] = goes
    return card


def card(key):
    """{line name: words} for an option of the menu, or {} for one with no card."""
    if key.startswith("fact:"):
        return fact_card(key[5:])
    return dict(CARDS.get(key, {}))


def lines(key):
    """[(line name, words)] in the order they show."""
    c = card(key)
    return [(n, c[n]) for n in ORDER if c.get(n)]


def text(key):
    """The card as plain text (for the hover and for a check)."""
    return "\n".join(f"{n}: {t}" for n, t in lines(key))
