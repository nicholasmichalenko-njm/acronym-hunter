"""4.366.0: a made-up capture team's matrix for the Kestrel effort, the customer's text it was made from, and an effort's
matrix read from that text. The same traps as the pressure test's S05: a repeated row, a row cut short, a row with
words left off its end, a row with no section, a row an amendment deleted, and the status word Open. Fictional."""
import os

import openpyxl

import compliance as C
import compliance_read as CR

RFP, SOW, SOW2 = "Kestrel Section L.docx", "Kestrel SOW.docx", "Kestrel SOW Amendment 0001.docx"
HEADS = ["Req #", "Source", "Para", "Requirement (verbatim)", "Type (L/M/C)", "Volume", "Proposal section", "Owner", "Status", "Comments"]
L51 = "Describe the proposed mission architecture, including launch, transit, rendezvous and disposal."
VEH = "The offeror shall describe how the proposed vehicle meets each threshold requirement of Attachment J-2 of this solicitation."
IMS = "The offeror shall provide a summary Integrated Master Schedule (IMS) that shows every major milestone."
KEY = "Failure to propose all three key personnel will result in a rating of Unacceptable for this factor."
CARGO = "The cargo vehicle shall deliver no less than 3,000 kg of pressurized cargo per mission."
SITES = "The Contractor shall provide a ground station network with at least two geographically separated sites."
UPLINK = "All command uplinks shall be encrypted with approved Type 1 encryption."
END = "At end of mission the Contractor shall dispose of the vehicle by controlled impact, as directed by the Government."
SAYS = "Proposals shall be received by the Contracting Officer no later than January 15, 2027."
TEXT = {RFP: [("L.2", SAYS), ("L.5.1", L51), ("L.5.1", VEH), ("L.5.2", IMS), ("M.3", KEY)],
        SOW: [("4.3.1", CARGO), ("4.6", SITES), ("4.8.1", UPLINK), ("4.9", END)]}
ROWS = [["1", "Section L", "L.2", SAYS, "L", "All", None, "Dana Whitfield", "Open", "Date changed"],
        ["5", "Section L", "L.5.1", L51, "L", "I", "1.1", "Rita Okafor", "Drafted", None],
        ["5", "Section L", "L.5.1", L51, "L", "I", "1.1", "Rita Okafor", "Drafted", "Second copy"],
        ["6", "Section L", "L.5.1", VEH[:-30] + "...", "L", "I", "1.2", "Rita Okafor", "Not started", None],
        ["7", "Section L", "L.5.2", "The offeror shall provide a summary Integrated Master Schedule (IMS)", "L", "I", "2", "Dana Whitfield", "Open", None],
        ["10", "Section M", "M.3", KEY, "M", "I", "2", "Aisha Rahman", None, None],
        ["11", "SOW", "C.4.3.1", CARGO, "C", "I", "1.2", "Rita Okafor", "Addressed", "Numbered 4.3.1 in the SOW"],
        ["12", "SOW", "4.6", SITES.upper(), "C", "I", None, None, "Not started", None],
        ["13", "SOW", "4.8.1", UPLINK, "C", "I", "3", None, "Not started", None],
        ["14", "SOW", "4.9", "At end of mission the Contractor shall dispose of the vehicle by a controlled lunar impact as the Government directs.",
         "C", "I", "1.1", "Tom Alvarez", "Drafted", None]]


def book(path, rows=ROWS, heads=HEADS, title="FICTIONAL: Kestrel matrix kept by the capture team", first="Notes"):
    wb = openpyxl.Workbook()
    ws = wb.active
    if first:                                         # another sheet before it: the matrix is found by what it reads like
        ws.title = first
        for r in (["Question", "Owner", "Status", "Comments", "Type"], ["Who signs?", "Dana Whitfield", "Open", "", "Call"]):
            ws.append(r)
        ws = wb.create_sheet("Matrix")
    if title:
        ws.append([title])
    ws.append(heads)
    for r in rows:
        ws.append(r)
    wb.save(path); wb.close()
    return path


def piece(file, sec, text, n):
    it = {f: "" for f in C.FIELD.values()}
    for k in ("hlevel", "base", "cl"):
        it.pop(k, None)
    it.update(text=text, file=file, section=sec, loc=f"p. {n}", page=n, compound=False, key=C.text_key(text), place=f"{n}:0-{len(text)}",
              type="Evaluation" if sec.startswith("M") else "Instruction" if sec.startswith("L") else "Requirement")
    return it


def pieces(files):
    return [piece(f, sec, t, n) for f in files for n, (sec, t) in enumerate(TEXT[f], 1)]


def read(M, files):
    """The customer's documents shredded into the matrix, as Shred does it."""
    return CR.add_read(M, pieces(files), [], [[f, "", "", ""] for f in files])


OUTLINE = [{"num": "Volume I", "title": "Technical", "level": 1}, {"num": "1.1", "title": "Mission Architecture", "level": 2},
           {"num": "1.2", "title": "Vehicle Design", "level": 2}, {"num": "2", "title": "Schedule and People", "level": 2}]


def matrix(folder, files=(RFP, SOW), outline=OUTLINE):
    os.makedirs(folder, exist_ok=True)
    M = C.Matrix(os.path.join(folder, "Kestrel_Compliance_Matrix.xlsx"), "Kestrel")
    M.outline = [dict(o) for o in outline]
    if files:
        read(M, files)
    return M


def by_text(M, text):
    return next(it for it in M.items if it["text"] == text)
