"""PN-A (4.291.0, open item 229): the names of the app's parts, one name for each part, so the Guide, the hover text and
the messages say the same words. His words, 2026-12-21 19:08 MT: "I need terminology to describe the components and
screens of the app. For example. When deciding on an acronym, what is the movable window called? I want a naming system
for the components and things in the app". His cards the same evening: "Decision Card", "Preview", "Choice Buttons",
"Guide page, same words in hovers".

The source is the living page claude/stationkeeper-part-names.md; these tables copy it, and a build that renames a part
changes both. The code keeps its own class names (Toast, decidecard, quickbar, cardtiles.Tile); only what we say changes.
Text only."""

# (kind, what it is): the kinds of parts, in the page's order
KINDS = [
    ("Window", "Its own Windows window, with a title bar, that can sit outside the app: the main window, Acronym Finder, "
               "Graphics Review."),
    ("Pop-up", "A small window that asks or tells and must be answered or closed before going on (Windows calls it a "
               "dialog): Add documents, a question with OK and Cancel."),
    ("Menu", "The column down the left of the main window. A Menu Entry opens a page; a Menu Section is a heading over "
             "entries; the Menu Foot holds Effort Activity, Effort Backup and Settings."),
    ("Effort Switcher", "The box at the top of the Menu (Working on) that shows the open effort or program, starts one and opens another."),
    ("Top Bar", "The row across the top right of every page: the Status Badge and Add a Note."),
    ("Go To", "Ctrl+K: type the name of any page or tool to go there."),
    ("Page", "What one Menu Entry opens, with its Page Title across the top."),
    ("Tab Row, Tab", "The row of tabs under a Page Title; each Tab is one view of the page (Decide, Lists, First Use)."),
    ("Bar", "One row of controls. The Command Bar holds a screen's commands: its one orange Main Button, at most four "
            "more, then More and Export. The Quick Bar sits at a find. The Status Line runs along the bottom edge of "
            "the window."),
    ("Switch", "Two to four joined buttons, one lit, that change how something is shown or what it is (View Switch, "
               "It Is Switch)."),
    ("Chooser", "A drop-down that picks one thing (Document Chooser)."),
    ("Tick Box", "A small square that turns one thing on or off (Include Comments)."),
    ("Card", "A framed box about one thing. Most stay in place; the Decision Card moves, resizes and pins."),
    ("List, Row, Column, Table", "Things one under another; one line of it; a heading's line down; rows and columns "
                                 "together."),
    ("Button, Main Button, Choice Button", "A Button does one thing. The Main Button is the screen's one orange button. "
                                           "Choice Buttons are the icon-and-word buttons in the Decision Card's "
                                           "rows and on the Quick Bar."),
    ("Tile", "Only a number box that counts something and opens it when clicked (Overview)."),
    ("Badge", "A short colored word for a state or a kind (Acro, Abb, Unit, Sym)."),
    ("Preview", "The area that shows a document's pages (Decide's Preview, Acronym Finder's Preview, Documents' "
                "Preview)."),
    ("Find and its Box", "A place the scan found, outlined on the Preview by its Box in the Color Key's color; the one "
                         "picked is the Selected Find."),
    ("Hover Text", "The words that show when the pointer rests on a part (Windows calls it a tooltip)."),
    ("Right-Click Menu", "The short menu a right-click opens."),
    ("Notice", "The dark line that shows for a moment over the bottom of a page and fades by itself."),
    ("Empty Message", "What a page or list shows when it has nothing yet: one heading, at most one line, one button."),
]

# (name, what it is): Acronyms > Decide, part by part, in the numbers of the page's labelled picture
DECIDE = [
    ("Menu", "(whole app)"),
    ("Effort Switcher", "(whole app)"),
    ("Top Bar", "(whole app)"),
    ("Page Title", "Acronyms, Abbreviations, Measurements and Units."),
    ("Tab Row", "Decide (with its count), Lists, First Use."),
    ("Lists Line", "Right of the tabs: Customer's Lists, Databases, In: (the effort). Same on every Acronyms tab."),
    ("View Switch", "On the Page / Everything Found."),
    ("Command Bar", "Scan Again; Next to Decide (the Main Button); Filter; Suggest Meanings (every term still to decide with a proposed meaning, to review); Key."),
    ("Document Chooser", "Which document's finds to show: under Filter in an effort; in a program, right of the tabs, the one program document Decide, Lists and First Use are on."),
    ("Term List", "The terms to decide, left of the Preview. A click opens the term's first find with its Decision Card."),
    ("Likely Ordinary Words", "The last row of the Term List, closed at first: words, names and misreads in capitals, still to decide. Open, it is a tick list with one button, Leave Out the Ticked Words."),
    ("Bring In a Matrix", "Matrix, More, and the empty Matrix page: a compliance matrix made outside Stationkeeper, in Excel. One window: Columns, Not in ours yet (sections and status words, asked once), and What will happen, in groups with a number on each."),
    ("From their matrix", "A row that started the matrix from an outside file and is not in a customer document yet. A line on Matrix says how many were found; Look at Them opens the same groups."),
    ("Filter Button", "On the Command Bar: another kind of term, or one document's terms; and the Include Comments, Show Not a Term and Keep My Zoom and Place ticks. While the Term List is narrowed, its words say to what."),
    ("Color Key", "On the Command Bar's Key button: what each Box color and Badge means."),
    ("Place Line", "The document, section and paragraph of what the Preview shows."),
    ("Preview", "The document's page, with every find in its Box."),
    ("Find", "One find, outlined by its Box; the Selected Find is the one the Decision Card is about."),
    ("Quick Bar", "Only while the Decision Card is minimized: up to six Choice Buttons under the Selected Find (or above or beside it, where they cover less): Add, "
                  "Not a Term: This Effort, Not Text or Ordinary Word, Edit the Find. Right-click it to choose them. It says the find's label; More opens every choice; drag it anywhere, and Back to the Find puts it back."),
    ("Decision Card", "The movable, resizable box beside the Preview where a find is decided. Minimize puts it out of view; Show Decision Card, right of the Place Line, brings it back."),
    ("Grip Strip", "The Decision Card's top line, with the term, Pin and Minimize. Drag it to move the Decision Card."),
    ("State Line", "Under the term: its state and where it is, with Warning Lines under it when they apply."),
    ("Part Tabs", "Under the State Line when a find has parts: each part, the full find, and + Part. The Decision Card decides the lit one; an answered one shows a check and its answer."),
    ("Meanings Box", "The meanings, each with + Also and Edit, the box to type a new meaning, and Symbols."),
    ("It Is Switch", "Acro. / Abb. / Unit / Symbol."),
    ("Add to Effort List", "The Decision Card's Main Button."),
    ("Author Review", "Beside Add, in the author-review purple."),
    ("Big Four", "The four large Choice Buttons under Add to Effort List: Not in This Effort, Not Text, Ordinary Word, "
                 "Edit the Find."),
    ("Choice Rows", "The rest of the Choice Buttons, smaller, one row per kind, its heading over it: Not a Term Here (gray), "
                    "Never a Term (red), Change the Term (blue). Take the Mark Off sits small at the foot."),
    ("Resize Corner", "Bottom left of the Decision Card. Drag it to resize the Decision Card."),
    ("Notice", "(whole app)"),
    ("Page Count", "Under the Preview: how many are left to decide on this page."),
    ("Status Line", "(whole app)"),
]
WHAT = dict(DECIDE)

# the rules for naming and pointing at a part (the page's rules 1 to 5)
RULES = [
    "One name for one part, and one part for one name.",
    "Names are written capitalized (Decision Card, Quick Bar, Preview), so in a message they read as a part.",
    "To point at a part, write its path with >, from the Menu down: Acronyms > Decide > Decision Card > Never a Term > "
    "Misread. A part on every page needs no path (the Menu, the Top Bar, the Status Line).",
    "A name ends in its kind (Document Chooser, View Switch, Command Bar), so the kind tells what it does.",
    "A label is the words on a part; a name is what we call it. A button's name is its label (Scan Again). A part with "
    "no label of its own has a name here (Grip Strip, Color Key, Place Line).",
]

# the hover text a part shows (the page's step PN-A, item 2)
GRIP = "Drag to move the Decision Card"
CORNER = "Drag to resize the Decision Card"


def hover(name):
    """A part's Hover Text: its name, then what it is."""
    what = WHAT[name]
    return f"{name}: {what[0].lower()}{what[1:]}"


def choice_row(head):
    """The Hover Text of a Choice Row's heading, its name capitalized as the row's heading is drawn (4.290.0)."""
    from .titlecase import tc
    return f"{tc(head)}: a Choice Row of the Decision Card"


TOPIC = ("parts", "Getting started", "Parts of the App",
         "The names of the app's parts, so everyone points at the same thing with the same words: the kinds of parts, "
         "then Acronyms > Decide part by part. The same names are in the Hover Text.",
         "You want to tell someone exactly which part of a screen you mean, or a Hover Text names a part you do not know.",
         list(RULES),
         ["Acronyms > Decide, part by part: " + ", ".join(n for n, _w in DECIDE) + ".",
          "Other pages use the kinds with the page's path: Documents > Folder List, Shred > Piece List."])


def topic_tables(e, muted):
    """The kinds and Decide's parts as two tables, for the Guide (text only; e escapes)."""
    out = ["<h3 style='margin:14px 0 6px 0'>The kinds of parts</h3><table cellpadding='5' style='border-collapse:collapse'>"]
    out += [f"<tr><td><b>{e(k)}</b></td><td>{e(w)}</td></tr>" for k, w in KINDS]
    out.append("</table><h3 style='margin:14px 0 6px 0'>Acronyms &gt; Decide, part by part</h3>"
               "<table cellpadding='5' style='border-collapse:collapse'>")
    out += [f"<tr><td style='color:{muted}'>{i}</td><td><b>{e(n)}</b></td><td>{e(w)}</td></tr>"
            for i, (n, w) in enumerate(DECIDE, 1)]
    out.append("</table>")
    return out


def decide(page):
    """Decide's parts name themselves in their Hover Text: the Term List (its heading row, so a row's own hover stays),
    the Filter Button, the Place Line and the Color Key (its words and swatches; a Tick Box keeps its own)."""
    from PySide6.QtWidgets import QAbstractButton, QWidget
    page.table.horizontalHeader().setToolTip(hover("Term List"))
    __import__("skqt.acrfilter", fromlist=["x"]).refresh(page)      # the Filter Button (4.292.0) names itself on every fill
    op = page.onpage
    op.where.setToolTip(hover("Place Line"))
    key = hover("Color Key")
    row = op.legend_row
    for i in range(row.count()):
        w = row.itemAt(i).widget()
        if w is None or isinstance(w, QAbstractButton):
            continue
        for x in [w] + [c for c in w.findChildren(QWidget) if not isinstance(c, QAbstractButton)]:
            had = x.toolTip()
            if key not in had:
                x.setToolTip(key + (f"\n{had}" if had else ""))
