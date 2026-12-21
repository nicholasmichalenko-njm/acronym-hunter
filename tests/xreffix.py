"""A fictional Kestrel draft with every kind of cross-reference the Copy Review check reports (XR1 to XR3), for the tests.
Answer key: EXPECTED, (state, words) in reading order. make(path, earlier=True) writes its Draft 2 for XR4 (4.254.0):
GROUPS is what comparing the two shows. No real content."""
from tests.pefix.fixtures_doc import Builder

EXPECTED = [("OK", "Figure 1-1"), ("Out of date", "Figure 2-4"), ("Broken", "Table 2-9"), ("Mismatch", "Table 2-1"),
            ("Typed", "Section 2.1"), ("Typed", "Figure 2-1"), ("Shows an error", "Error! Reference source not found."),
            ("OK", "Ground segment"), ("Out of date", "Mission planning")]


# 4.254.0 (XR4): Draft 3 (make) compared with Draft 2 (make(earlier=True)), (state, words) by group
GROUPS = {"new": [("Mismatch", "Table 2-1"), ("Shows an error", "Error! Reference source not found."),
                  ("Out of date", "Mission planning")],
          "still": [("Out of date", "Figure 2-4"), ("Broken", "Table 2-9"), ("Typed", "Section 2.1"), ("Typed", "Figure 2-1")],
          "fixed": [("Out of date", "Figure 1-2", "fixed"), ("Broken", "Table 3-3", "taken out")],
          "ok": [("OK", "Figure 1-1"), ("OK", "Ground segment")]}


def make(path, earlier=False):
    b = Builder()
    b.p("Introduction", "Heading 1")
    b.p("The Kestrel ground station takes passes from the small satellite fleet.")
    b.caption(b.p(), "Figure", "1", 1, "Kestrel ground station", bookmark="_Ref200000001")
    x = b.p("As shown in ")
    b.field(x, "REF _Ref200000001 \\h", "Figure 1-2" if earlier else "Figure 1-1")   # OK (Draft 2: out of date)
    x.add_run(", the station sits on one site.")
    b.p("Approach", "Heading 1")
    b.caption(b.p(), "Figure", "2", 1, "Operations concept", bookmark="_Ref200000002")
    x = b.p("The flow in ")
    b.field(x, "REF _Ref200000002 \\h", "Figure 2-4")                          # Out of date (the caption is 2-1)
    x.add_run(" runs from plan to pass.")
    x = b.p("See ")
    b.field(x, "REF _Ref299999999 \\h", "Table 2-9")                           # Broken
    x.add_run(" for the staffing.")
    b.caption(b.p(), "Table", "2", 1, "Kestrel staffing", bookmark="_Ref200000003")
    if earlier:                                                                 # Draft 2: a broken one taken out since
        x = b.p("Details are in ")
        b.field(x, "REF _Ref288888888 \\h", "Table 3-3")
        x.add_run(" for the budget.")
    else:
        x = b.p("The staffing in ")
        b.field(x, "REF _Ref200000002 \\h", "Table 2-1")                       # Mismatch (points to a figure)
        x.add_run(" covers three shifts.")
    b.p("Operators work as described in Section 2.1 and Figure 2-1. Proposals follow Section L.4 of the request and Section 2.1 of the SOW; Section 7.4 is not ours.")   # 2 typed
    if not earlier:
        x = b.p("The roster in ")
        b.field(x, "REF _Ref200000003 \\h", "Error! Reference source not found.")  # Shows an error (the target is there)
        x.add_run(" is weekly.")
    g = b.p("Ground segment", "Heading 2")
    bid = b.bm_start(g, "_Ref200000004"); b.bm_end(g, bid)
    x = b.p("Antennas are covered in ")
    b.field(x, "REF _Ref200000004 \\h", "Ground segment")                      # OK (heading text)
    x.add_run(".")
    m = b.p("Mission planning" if earlier else "Mission planning and scheduling", "Heading 2")
    bid = b.bm_start(m, "_Ref200000005"); b.bm_end(m, bid)
    x = b.p("Passes are booked as in ")
    b.field(x, "REF _Ref200000005 \\h", "Mission planning")                    # Out of date (heading renamed)
    x.add_run(".")
    b.doc.save(path)
    return EXPECTED
