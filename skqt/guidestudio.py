"""The Guide's Template Studio and Formatting Standards topics (3.66.0), Apply in Word (3.67.0) and Verify (3.84.0), put back in the menu's order by guidetopics. Text only."""
STUDIO = \
("studio", "Setup", "Template Studio",
  "One volume's template in one place, read from where its parts live: the profile's cover, headers and footers, table "
  "of contents, fonts, numbering and table looks; this effort's own formatting; the RFP's formatting rules; the sections and "
  "numbering; and the field recipes.",
  "When you set up a volume's template, and before the Submission Check counts its pages.",
  ["Pick the volume and the profile it is made from. Anatomy lists each section and the library item it uses (a newer "
   "version says so); double-click a row to open the screen that owns it.",
   "Sections and numbering: the volume's sections in order. For each: its page numbers (none, i, I, 1, or A-1 chapter-page with "
   "its chapter style, Heading 7 for appendices), whether they restart, its header and footer, orientation and paper, "
   "and whether its pages count toward the limit (how many pages an 11x17 sheet counts as, whether blank pages count). "
   "Use the usual sections starts from a cover, front matter in i, the response in 1 and appendices in A-1.",
   "The Submission Check counts pages by this plan when you have not ticked pages out by hand.",
   "Read back: Read a file... reads a template or volume made from this volume's template and sets each section against "
   "its plan (page numbers, restart, chapter style, orientation, paper), the fields against the field recipes and "
   "Heading 7 against Heading 1's list. Word draws each section shows the first page of each section as Word lays it out.",
   "A Customer form part is the customer's own form, kept as it is: name its file and the marking its pages carry. No "
   "fix touches it; the Submission Check finds its pages and checks its marking.",
   "Save the part asks where it goes: this effort, every effort of this effort type, or every effort, with how many "
   "efforts would follow it. An effort follows a shared plan until it changes its own.",
   "Field recipes opens Rules > Field recipes: your field codes, which the checks read."],
  ["Nothing here is a second copy: change a style in Formatting Standards, a header in Layout, a pick in Template Sets > Other Templates > More > Effort Profiles."])

FORMATSTD = \
("formatstd", "Templates", "Page Layout",
  "The page and what sits on it, in one list (4.28.0: Formatting and Layout are one screen). The page: page setups, pagination, "
  "headers and footers, sections, the contents. Text and tables: theme, font sets, heading numbering, lists, table looks, captions.",
  "When a new template or Word document comes in; when the team changes a style; before building an effort profile.",
  ["Three panes: the categories with their counts; the category's items with their effort types, status, version and where each "
   "came from; the selected item's picture and every value it holds.",
   "Bring in from a Word file... reads a template or document once (never writing it). Each item lands in its library and category, "
   "New, Same as (Show me) or Differs (what differs). Choose what to do with each: Add, Add as a new version, Keep both (renamed), "
   "Replace, or Do not keep. Take the ticked keeps everything at once or nothing; Undo this import takes it back, and More > Undo "
   "an import takes back an earlier one.",
   "A style shows each property with where it comes from: Set here, or from the style it is based on (the chain is at the top). "
   "Reset puts the base style's value back. Other items show every value as a tree; double-click a plain value to change it. Save "
   "changes keeps the edits in this version; Save as a new version keeps them as the next one (Draft).",
   "Effort types...: the effort types an item is for (Every effort type, or some). The Effort type box shows the items for one "
   "effort type. Status: Draft (just imported), Approved (ready to build with), Retired (kept, not offered).",
   "The first time this page opens, your standards become library items: the Global Standards's (every effort type), each "
   "profile's and each effort type's changes as new versions labelled with their names. Nothing is deleted; Formatting "
   "still makes the templates until Effort Profiles arrive. More > Bring in my standards again adds what changed since.",
   "Put in a standard... carries the selected items into the Global Standards, a profile or an effort type."],
  ["Measuring a Quick Part's pages in Word is a button (Template library > Quick Parts > Measure pages), never automatic.",
   "Quick Parts and Layout get screens of their own in 3.50.0; Effort Profiles and Templates in 3.51.0."])

APPLYWORD = \
("applyword", "Team", "Apply in Word (Beta)",
  "Beta: the live step is still being proven in real Word. The Global banned phrases put into a draft as tracked "
  "changes, each with a comment naming the rule, so the author accepts or rejects them in Word.",
  "Before a color review, or when an author asks for the banned phrases fixed in their draft.",
  ["Read a draft... lists every banned or avoided phrase with its sentence. A phrase whose Use instead is a few plain "
   "words is ticked with them; edit Replace with or untick any you keep.",
   "Make the copy with tracked changes writes a dated copy beside the draft: the ticked phrases as tracked changes, the "
   "unticked ones with advice as comments. The draft is only read.",
   "Live in Word: tick Allow changes in a document open in Word for this session, then Read the document open in "
   "Word... and pick it. Put the ticked changes into Word makes them in Word's open window as tracked changes, with a "
   "comment each. You save in Word; Stationkeeper never saves or closes the file. A place whose words changed since "
   "it was read is skipped. Every change is listed under Changes made live in Word.",
   "A fixed copy as tracked changes...: pick a draft and its fixed copy from Fix a Copy; Word compares them and the "
   "fixes reach the author as tracked changes."],
  ["The list is Words and Terms > Banned phrases.", "Allow lasts until Stationkeeper closes."])


CHECKS369 = (   # 3.69.0 and later: lines added to topics in guidetopics by key
    ("home", "The app opens here. With nothing open, drop a document on the dashed box, use Choose a file..., or click a "
             "door: Acronyms (the customer's document or ours), Shred to setup (the customer's; efforts only) or Check a "
             "document (ours, against the standards; it changes nothing). The door and where the work goes are asked in one "
             "step: the one open now first, another effort or program, a new effort or a new program. With nothing open, Acronyms "
             "asks for no effort: the finds open straight away, and closing them asks whether to add them to an effort or let them go."),
    ("home", "With an effort open, Where Things Stand shows how far each job and each draft is; its one orange button goes to where you stopped. Mine shows only your jobs. The doors are a row under it; a program shows Acronyms and Check a document. "
             "All tools opens Quick tools. The effort's steps show in the menu while an effort is open."),
    ("tools", "The Overview's three doors lead to what is most often done with a document; Quick tools keeps every tool."),
    ("assign", "Select a piece and its bar opens in the right margin, level with it: the suggested type first, then the other "
               "types, Capture, Ask a question, Combine or Split when they apply, and Take the suggestion. The page keeps that "
               "margin on Shred, so the bar never covers the text; the marks of what is decided sit in the left margin. "
               "N goes to the next piece not shredded."),
    ("rules", "Check a Draft's checks: graphics, Excel and PowerPoint, and the words it reports (they were in "
              "Formatting)."),
    ("formatstd", "Allowed styles...: the styles a finished document may use and the styles the rules read."),
    ("formatstd", "Page Numbers (4.349.0): a button beside Page Layout. Pick a part of the volume, then how its pages count, the "
                  "section number in front (4-39, I-4, A-1), the mark between and where it starts again at 1. The sample pages "
                  "and the contents change as you pick. Add a Part gives cost notes or an annex numbers of their own. Check a "
                  "Draft lists what each section should read and reads, and why; Fix Page Numbers in a Copy puts it right and "
                  "leaves the draft as it was."),
    ("templates", "Content map, fields and font rules...: every font rule, the content map and the fields, for the picked "
                  "profile in its effort type."),
    ("setups", "Bring in an outline... (3.73.0): drop or pick the team's outline Excel. What's in your workbook lists each "
               "kind of text found in each column, as it looks (red text, black italic); say what each one is. Cells, piece "
               "by piece shows a column's cells marked; click a piece to change it. The preview shows the setup as it will "
               "be. Use this structure makes the sections and keeps the picks for the next workbook laid out the same way."),
    ("setups", "Setup styles... (in More): each kind of setup text's style name, font, size, color, bold, italic and hidden. Save for "
               "this effort, Use for every effort, or Put them in this effort's template."),
    ("setups", "Choose the Word template... (3.72.0): the setup on a Word template your team already made. It starts blank in the "
               "template's look; tick its cover, title page or front matter, any Quick Part, and which parts keep their header "
               "and footer. Headings follow the template's own numbering. The made file is checked before you get it."),
    ("settings", "Our data > Button use on this PC... (3.74.0): which buttons and menu items you press on each screen, "
                 "counted on this PC only (never in a SCIF-ready install), most pressed first. Export it to plan which "
                 "commands stay in view; Clear the count; turn it off."),
    ("setups", "Outline layouts... (in More; 3.73.0): the heading names each column may carry and how mixed text is told apart, set "
               "before you have the workbook. A new version of the outline is compared first; changes in both wait for your "
               "pick. Outline versions... compares any two and writes the workbook back out in its own layout."),
    ("matrix", "Bring the edited matrix back... (3.73.0): the exported matrix as the team filled it in; their values come back "
               "after you look. Merge another copy's matrix... keeps ours unless you take theirs. Open in Excel (4.185.0) opens the "
               "matrix workbook itself: a cell saved there is read within a few seconds, wording typed in the first empty row "
               "is a new requirement, and a row deleted there waits on the Matrix page until someone removes it or puts it back. "
               "Its Outline tab (4.186.0) has each heading's Required by, Author, Due, Pages and Direction, the ones Setup uses; "
               "a title typed in a row is a new heading, and a deleted heading waits in the same list."),
    ("outline", "Until a start is chosen, Outline lists each piece typed Structure, then each piece only suggested as "
                  "Structure (marked Suggested), in the customer's words with where it is: Use it, or Show on its page. Using a "
                  "suggested piece types it Structure. Use all of them... reads every typed piece. With none, Use the "
                  "customer's headings... lists every heading they wrote: tick all of them or some. Mark a piece in Shred is "
                  "there for a piece that was missed. With no headings of theirs, No piece sets the structure yet: Go to Shred "
                  "opens Shred."),
    ("outline", "Use it on an outline that already has a structure asks first: Add to our outline, or Replace our outline, "
                  "with how many headings each adds or replaces and which placed requirements would lose their place. A "
                  "requirement that loses its place stays in the matrix, not placed."),
    ("effortfmt", "More > Reference text in the setup...: the style each kind of reference text takes in the setup, whether "
                  "it is hidden and whether it is in the file. Make the setup uses them and says so in one line."),
    ("outline", "Place shows the document picker and Fit width; whether a document is shredded is said on Shred."))

VERIFY = \
("verify", "Shred", "Fix text",
  "4.2.0: a mode inside Shred (F2, or Fix text on its bar) for text that came out wrong: Combine (J), Split (S), Heading, "
  "Set aside (a header, footer or banner; More: every line like it), Add missed text, Suspects (F3) and Page checked "
  "(Ctrl+Enter). A piece the page break joined says Joined across p.N to N+1: keep it, or undo the join. Nothing here holds "
  "the shred up. The page-by-page check below (Fix text > More > Page by page check...) gives each block of a page a role.",
  "Whenever a piece reads wrong in the shred, or before you rely on a document a scanner made.",
  ["Pick the document (Ctrl+O). It opens where you left it.",
   "Look at what is marked: a suggestion the rules were not sure of, a caption to confirm, a scanned line to check.",
   "Click a block (Shift+click or drag for more) and press its key, or pick the role on the bar beside it.",
   "A caption: Confirm what it names, or Pick another and click the figure or table.",
   "Press Enter: the page is verified by you and the next one opens. Next and the strip move on without verifying."],
  ["The reader uses these roles the next time the document is extracted.",
   "Menu roles... (in More) shows, hides, renames and keys the roles, and adds your own.",
   "A verified page is a record that a person checked it, not a guarantee. Reopen this page... sends one back."])

DESIGNS = \
("designs", "Templates", "Quick Parts",
  "The library of parts built in Word and kept whole: covers, marking (CUI) pages, title pages, front matter (contents, "
  "acronyms, units), back covers and Quick Parts. Each kind is a tab; each part is one row with its versions as tabs and "
  "the part sets it is in. Setup and Make templates pick from here.",
  "When the team adds or changes a cover, a CUI page, a title page, a front matter page or a Quick Part; when you group "
  "parts for a kind of effort.",
  ["Build the page in Word on the team template. Put each piece of text that changes per effort in its own paragraph "
   "and style; give each source a header or footer reads (STYLEREF) its own style.",
   "Bring in parts... reads a Word file once: its pages (one per Word section, each said to be a cover, a CUI "
   "page, a title page...: change it if the guess is wrong) and its Quick Parts gallery. Tick what you keep and pick its part set.",
   "On the right, What fills it: type the fill-in each styled paragraph takes, or leave it blank to keep the words as written.",
   "To change a page: right-click, Open in Word, save your changes as a new file, then Bring back as a new version... The "
   "version you started from stays; Name this version... says what each one is for.",
   "A Quick Part's row has Rename, Edit in Word and Word menu. Edit in Word opens the part on its own; save it and close it there, "
   "then press Save Back on the row: every set that uses the part has the change. Word menu says where authors find it in Word.",
   "Drag rows onto a part set on the left. A set holds one version of each part."],
  ["Setups already made keep the copy of the page they used.",
   "A table's sample row repeats once per entry when Setup fills it (an Acronyms table: term, meaning).",
   "A Quick Part's picture, fonts and the pages it fills are on its row: right-click for Every Value..., Pages It Fills... and Draw with Word. The list above narrows to one of your categories."])

# 3.94.0: the Styles library
STYLES = ("styles", "Templates", "Styles", "Every style you keep, one row each, with a preview and the sets it is in.",
  "When a file has styles you want to keep; when you group styles for a kind of effort; when a style needs another look.",
  ["Bring in styles... reads only a Word file's styles: New, Different from yours (a new version) or Already have it, "
   "side by side; tick what you keep and pick its set. A style's versions are tabs on its row. Drag rows onto a set on the left; "
   "a set holds one version of each style and asks before moving to a newer one. New style makes a simple one; Make a copy to "
   "change (right-click) saves another version."],
  ["Each style keeps Word's own definition exactly as the file had it."])

# 3.96.0: the menu as the effort's path, and Team. 4.0.0: six steps. 4.1.0: Shred's four tabs
PATH = ("path", "Getting started", "The effort's path",
  "The menu is the effort's path: the Overview, then 1 Documents, 2 Shred, 3 Matrix & Outline, 4 Setup, 5 Drafts and "
  "6 Submit. Rest the pointer on an entry to see how far its jobs are.",
  "Whenever you are not sure what to do next.",
  ["Documents: the customer's package, complete, current and readable. Click a document to see what has been done to it and "
   "its next thing; What changed shows what a new version changed.",
   "Shred: what every piece of the customer's text is (Requirements, Submission Checklist, Evaluation, Acronyms; adding a document "
   "extracts it). See it as shows Page or List; Fix text checks that every page was read right. The Q&A button opens the Q&A log beside the page.",
   "Matrix & Outline: what we answer and where (Outline, and the Matrix with its Crosswalk and Coverage). Setup: who writes what, when and how long, and the "
   "setup in Word. Drafts: the team writes in Word; the app reads each volume's draft back (Status) and checks it against the acronym list (Acronyms). Submission Check: the last checks.",
   "The Overview is the map: Where Things Stand has a row for each job, or for each document, with its state and one button. The orange one goes to where you stopped.",
   "A line under each tool's title says how far its job is; click it for what complete means.",
   "Working on, at the top of the menu, starts or switches to an effort or a program. Ctrl+K goes to any page or "
   "tool by name."],
  ["Nothing is locked: open any step in any order. A job is complete when every line of its list is done."])

TEAM = ("team", "Team", "Team",
  "The team's own tools on one page of tiles: Standards, Template Studio, Rules, Check a Draft and Global "
  "Lists, shown to the roles that use them.",
  "When you change what every effort is built from, or check a draft against it.",
  ["Click a tile to open the tool. Its own tabs are under its title, as before."],
  ["A tool for another role is not shown; the page shown in its place says who it is for."])

TEAMLIB = ("teamlib", "Team", "Global Standards folder: the standards as files",
  "The Global Standards as files you can edit outside the app: their values in Global Standards.xlsx, and the "
  "Word files beside it (covers, title pages, Quick Parts). The app reads what changed and writes what it changes.",
  "When you add a style, a Quick Part or a cover between releases, or the team keeps its standards on SharePoint.",
  ["Settings > The team > Global Standards folder: where the files are (the Global Standards folder beside Stationkeeper unless you point it at a "
   "SharePoint library synced to each PC), Change..., Open the folder, Open the workbook.",
   "Edit a value in Excel and save: the app reads it within two minutes and the status line says how many changed. Change it "
   "in the app: the workbook follows. While Excel has it open, the app waits.",
   "Status: only Approved rows reach templates and the macros. Columns you add are kept. Take a property column out and you "
   "are asked once whether to take it off every row.",
   "Each effort's own workbook sits in the effort's folder: a blank cell means the Global Standards value. "
   "Formatting, with the effort open > Open this effort's workbook.",
   "Field recipes show what a field gives on a sample page while you type it (a caption reads Table 2-2).",
   "The lists: Phrases, Authors, Compliance words, Piece types and Document types are sheets of the workbook; the acronym "
   "database is Lists\\Acronyms Database.csv and each dictionary a Word .dic file in Lists\\Dictionaries (4.7.1)."],
  ["A copy from another PC (Global Standards-PCNAME.xlsx) is reported, never read. Nothing is deleted."])

REDLINE = ("redline", "The effort", "Redlining",
  "Mark up a customer's Word, PDF or Excel file here: strike words, replace them, add some or comment, then export the "
  "copy to send.",
  "When the customer issues a draft RFP, Q&A, the final RFP's terms, an amendment or a model contract to comment on, "
  "or a reviewer sends back a commented PDF.",
  ["Every document marked Redline is on the list (Documents, the Type on its row); Select a Document... adds one. Press "
   "Redline on its row, or pick it at the top. A PDF or a picture is made into a Word file first, which keeps its pictures, "
   "headers and footers, fonts and tables as text that flows, and is checked word for word. Fix Text in Shred first if a page needs it.",
   "Select words, then press Strike, Replace, Insert After or Comment, or 1, 2, 3 or 4. Click between two words to insert "
   "there. Enter puts your words in and Esc cancels. The page shows each redline at once and the list beside it is in page order: "
   "click one to go to it, Edit or Take It Off on its row. Undo takes back the last change.",
   "In Excel you select in a cell the same way. A cell with a number or a formula is marked whole: the struck number stays beside "
   "the new one, so a total that uses it can show an error or leave it out. The export lists every one.",
   "Every redline is a row of the effort's Effort Redlines workbook, saved as it is made. While the workbook is open in Excel "
   "a change waits here and is saved when it is closed.",
   "Export to Word: the first choice is red text and strikethrough, the copy to send, with no tracked changes, comments or names. "
   "It becomes the file of the document's Redline We Return on Deliverables. The second is real tracked changes and "
   "comments, for your team to review; the color of tracked changes is each PC's own Word setting. Excel has no tracked "
   "changes, so its copy is red text and strikethrough only. Each export is a new dated file in the Redlines folder, checked against the page.",
   "The Export menu also makes the exceptions table, in Excel or Word: one row for each redline, with the customer's number, their words and ours.",
   "A PDF with a reviewer's comments: each cross-out, insert, replacement, highlight and note becomes a redline where it was "
   "made. More > Put Its Comments into My Word File... places them in a dated copy of a Word file you have.",
   "When a redlined copy comes back: More > Bring In a Returned Copy... reads a Word file's tracked changes and comments, or an "
   "Excel file's red and struck words, and says how they differ from the current version. Update makes the next version. "
   "Replacement takes the place of a version that was wrong, which is kept under Replaced. Nothing is merged or deleted.",
   "With two versions or more, pick one beside the document's name to look at it; only the current one can be changed. "
   "More > Compare Versions shows any two: New, Changed, No longer there, Unchanged. Double-click a row to go to it on the page.",
   "An edit made in a returned copy without Track Changes, or in black in Excel, is listed for you and not taken in."],
  ["The page shows the document's words as they flow, not its pages. Move, add or remove rows, pages and pictures in Word or Excel."])

MARKUPS = ("markups", "Drafts", "Reviewer Markups",
  "A tab of Drafts. Your draft beside one list of every reviewer's comments, with a decision on each, then one Word copy with "
  "what you accepted.",
  "When reviewers send back copies of a draft with comments, as PDF or Word files.",
  ["Pick the draft at the top. Add a Reviewed Copy takes one file or several: a PDF's comments, or a Word file's comments and "
   "tracked changes. One that comes in late joins the list, and the same copy twice adds nothing.",
   "Click a comment to see its words on the page, or a mark on the page to see its comment. Reviewers on the same words are "
   "together. Not found in this draft holds the comments whose words are not there; they are never dropped.",
   "Accept or Reject each one; a reason is up to you. Accepting an edit rejects the others on the same words that are not "
   "decided yet. Change opens a decision again, and Undo takes back the last one.",
   "An accepted note is To Do until you press Mark Done. Who does it can be named on its row. Nothing waits for it.",
   "Export to Word writes a dated copy in the Redlines folder: accepted edits as tracked changes, accepted notes as Word "
   "comments, under each reviewer's name. Comments not decided are left out and counted. Your draft is not changed.",
   "When the next draft is added, comments still to decide or to do move to it, marked with the draft they came from.",
   "More makes a Word file from a reviewer's PDF, or puts one PDF's comments into a copy of a Word file you have."],
  ["Documents", "Redlining"])

GRAPHICS = ("graphics", "Drafts", "Graphics",
  "A tab of Drafts. One row per graphic, the customer's and ours: a picture in Documents, every picture the reader "
  "saw inside a document (after its next scan), each graphic need tagged in Shred, and each graphic idea an author wrote in a packet. Each row says, for its current version, whether its words "
  "are read and its acronyms are swept.",
  "When you want to know that every graphic was read and swept, and again when a new version of one arrives.",
  ["Words read: Not read; Read, not confirmed; Confirmed. Acronyms: Not scanned; a count to decide; Swept.",
   "Right-click a row to tick Words read: confirmed, or Acronyms: swept. Swept is a mark of its own, kept "
   "with the effort. A new version starts with neither mark.",
   "Double-click a row to open the picture in Acronyms with the words the reader found.",
   "Add graphics... adds pictures of ours to Documents as Internal graphics. A graphic need: right-click for "
   "Needed, In work, Done, and Answered by to link the picture that answers it (or Answers the need on the picture)."],
  ["Documents", "Acronyms"])

CUSTOMER = ("custinfo", "Overview", "Customer",
  "The customer as a profile: who they are and who buys, the people there, what is being bought, the dates and where the "
  "proposal goes, and what they stress.",
  "You need a name, a number or a date of the customer's, or found one to add.",
  ["Click a value to change it. Enter keeps it; Esc leaves it as it was. Only the proposal manager changes Proposal due.",
   "Under each value is where it came from. In Shred, Customer info takes a value from the customer's own words, with its page.",
   "A tag names what in the app uses a value. No tag: only this page, the effort workbook and the backup's copy have it.",
   "+ Contact adds a person. Click a person's name to change them.",
   "The line at the end says how many are not filled in. Click it for the list, with where each is usually found."],
  ["Customer, Solicitation number and Proposal due are the same values as on Effort Settings."])

NOTES = ("notes", "Overview", "Notes",
  "Every note of the effort: what you heard, decided or want to remember. Each has a name, who wrote it, when, and topics "
  "with their colors.",
  "You heard something in a call, or want to find what somebody wrote down.",
  ["Add a Note, at the top right of every page (Ctrl+Shift+N), opens over the page. Type and press Save; the rest is optional.",
   "A note not sent anywhere waits under To Sort, on top. Send To gives it a place; Keep as a Note ends the waiting.",
   "Send To sends all of it, or the words you highlight, to the Wall of Truth, the Submission Checklist, a section, Customer Q&A, Tasks, an open question or a deliverable. "
   "The author sees what is sent to a section, with who added it and from which note.",
   "Take Back undoes a send. Changed Since Sent means the note has other words now; Send Again sends them.",
   "Click a note to change its name, words or topics. Filter and Group by show them by topic, person, date or place.",
   "Topics... adds, renames, colors or takes away a topic. The Global ones start every effort; an effort can add its own."],
  ["Notes from a meeting stay on Schedule, under Meetings."])

CALENDAR = ("calendar", "The effort", "Calendar",
  "Every dated thing in the effort on one page: the month with each such day marked, the list of the day you pick, "
  "and the next dated things. The due date, questions due, stages, gate goals, tasks, reviews and meetings feed it "
  "by themselves.",
  "Daily. It is the first view of Schedule, a tab of the Overview; the next dates also show beside Where Things Stand.",
  ["Click a day for its list. Today brings the month and the list back to today. Add a date... adds a due date, a "
   "meeting, a review or a milestone on the day picked.",
   "Set the due date by clicking it at the top of the Overview. A task's date is set on Tasks.",
   "Open in Excel opens the effort's own workbook on its Calendar tab: a row typed there (Date and What are enough) is "
   "on this page a few seconds after you save. A due date or a stage typed in Excel waits for the proposal manager.",
   "With no effort open the page lists every effort's dates, each naming its effort; Open on a row (or a double-click) "
   "opens that effort on its Calendar. With one open, Other efforts lists the rest under it. A program has no calendar."],
  ["Schedule opens on the view you used last: Calendar, Tasks or Meetings."])

TASKS = ("tasks", "The effort", "Tasks",
  "The second view of Schedule, a tab of the Overview. This effort lists its tasks by gate, late ones first. Mine, across efforts lists one person's "
  "items in every effort on this PC as Late, Today, This week and Later.",
  "Many times a day: what is mine, what is late, what to chase.",
  ["Add a task... takes what, who, by when and what it is about.",
   "Right-click a task for Not started, In progress, Done, or Remove the task.",
   "Open in Excel opens the effort's own workbook on its Tasks tab: a title typed in the first empty row is a task here "
   "a few seconds after you save; Done typed in Status marks it done.",
   "Mine, across efforts: pick a name; double-click a row to open its effort. With no effort open, it is the only view."],
  ["Tasks are kept in the effort record. A late task also counts on the Overview."])

GLOBALSTD = \
("tplsets", "Settings", "Template Sets",
  "Every Global template set, and the sets of your efforts and programs. A template set is the recipe for a Word template: its "
  "styles, formatting and Quick Parts. It is also what the checks here and in Word go by.",
  "When what every new effort starts from should change, or a new kind of effort needs its own.",
  ["Global Sets starts with Efforts, Page-Limited Efforts and Programs. Open one to change it: Styles, Formatting and Quick Parts "
   "are its three pages. New Set makes one from a copy of another; Duplicate copies the one on the card.",
   "You pick the Global set when you start an effort. The effort then has its own set, under its own name in the menu. A change "
   "to a Global set later never changes an effort by itself.",
   "Effort and Program Sets lists the efforts' own. Open goes to that effort.",
   "In a set, each formatting value, style and Quick Part says which set it comes from. Its dropdown has the other sets' values "
   "and New Value. When the set it came from changes, Take uses the new one; until then nothing changes. More > Bring in from "
   "Another Set adds a style or Quick Part this set does not have.",
   "Make a Global Set from This, on an effort's card, keeps its values for later efforts. What only that customer required is "
   "left out unless you untick the box.",
   "Over a set's pages, a line says whether its Word template is made and up to date. Make the Template makes it from the "
   "set's formatting, styles and Quick Parts; Make Again makes the next version. Click the file's name to open it.",
   "New Set can also start from A Word Template...: a template you have, whose formatting, styles and Quick Parts come in.",
   "Each set has its workbook beside Global Standards.xlsx. The line at the top of a page names the workbook a change goes to; "
   "Open in Excel opens it.",
   "On a PC that can write to the shared folder, a save reaches everyone the next time they open Stationkeeper. "
   "There is no button to press.",
   "The version at the right (Global version 15. 8 of 9 people are on it.) opens the list of who is on which version, "
   "people behind first. Each PC leaves its own line when it opens Stationkeeper.",
   "When someone else has changed the standards while this PC holds a change of its own, that list says a newer version "
   "is ready and what Use it now would replace. Nothing moves until you press it."],
  ["Setting this PC up is Settings > Where Global comes from: Connect to a folder, or Connect from a file.",
   "Rules and Words and Terms are the same for every set."])

AUTHORS = ("authors", "Overview", "Authors",
  "The proposal manager's tab on the Overview (the at-a-glance line opens it): one row per author with what is out, what is back and what is late, late first, and a "
  "line for the whole effort above. Everyone on the effort's people has a row; someone with no section and nothing owed comes last."
  " A section's lead is set in Matrix.",
  "Any day you ask: who owes me what, and who is late?",
  ["Add people... puts names on the effort: type them once, and every list of names offers them. It is the button on the empty "
   "tab, and under More after that.",
   "Sections says what each person leads or writes, or No Section Yet. Give a section in Matrix opens the matrix By section: "
   "double-click a section's Lead and pick the person.",
   "Read the line at the top, then the rows: Out is what the author has, Back is what came back, Late is out and past its "
   "due date, Not sent yet is waiting for you.",
   "Pick an author: their items are listed below, the late ones first, with a line saying when their packet was last "
   "sent. Double-click an item to see or change it.",
   "Send author packets... writes one Word file per author, the author packet, for the authors picked, or for everyone "
   "with something owed or changed when no row is picked. You send the files; the app contacts nobody.",
   "The packet reads in the order an author works: Your assignment (sections, role, pages, dates and a numbered list of "
   "what to hand back), Your tasks (a storyboard for each section they lead, with boxes to fill, then anything else you asked them "
   "for), and What you need to know (the customer's words, how each section is scored, objectives, hot buttons, themes, "
   "answers and facts).",
   "A second packet asks only for what is still owed and starts with what changed since the last one.",
   "Read answers... takes the returned files and reads each in one go: an answer goes back to what was asked, "
   "and a storyboard's boxes go onto its section's storyboard. Reading a file twice changes nothing.",
   "A storyboard that went out is on its lead's row: Out until all four boxes are back, then Back; Late once its "
   "section's date has passed. Double-click it under the rows to read what it holds.",
   "An author can ask back: every task in a packet has a box under it named A question for the proposal manager, and Your "
   "assignment has one for anything general. Read answers... puts them in the Question log, the second tab: pick one "
   "and press Answer... The answer goes out at the top of that author's next packet, once; one tick sends it to every "
   "author.",
   "To ask for a storyboard that is back again, double-click it under its author's row and press Ask for it again..."],
  ["An empty box, or a box that came back as it went out, changes nothing. The customer's words in a storyboard task "
   "are never read back, so a change to them changes nothing. An Approved storyboard is never changed by a file."])

# 4.229.0 (TE1): the Technical Editing section's other two pages
STYLESHEET = ("stylesheet", "Technical Editing", "Style Sheet",
  "The effort's own style choices, which Copy Review and the Word macros both read: terms and how to write them, words "
  "known, the rules on or off, the Keep together list and the proper nouns.",
  "At the start of an effort, and whenever an editor settles a word, a name or a rule.",
  ["Add or remove a row in each list, and tick the rules on or off; each change is kept with the effort and in the data "
   "Word reads.",
   "Proper nouns: names that keep their capitals. Copy Review's Capitals check and Fix Capitals in Word leave them alone. "
   "A word added in Word with Add as a Proper Noun comes in when this page opens.",
   "Keep together: names and phrases a line should not break inside; Keep Together in Word joins them.",
   "Export the style sheet... gives authors a Word file of it."],
  ["Rules turned off here are off in Copy Review and in Word."])
RESUMES = ("resumes", "Drafts", "Resumes",
  "What each resume says under every heading of your blank resume template: a row for each person, a column for each heading. "
  "It shows the words; whether they are good enough is yours to say.",
  "When resumes come in, and again with each new version, before a color review.",
  ["The first time, press Read a Template... and pick your blank resume template. Its headings are ticked; untick, rename, add or move "
   "them, then Save. It is one Global list for every effort. The template itself is not kept. Headings... changes the list later.",
   "Press Add Resumes... and tick them, one file for each person: Word or PDF, on Documents.",
   "Press Read the Files. Heading missing means the resume has no such heading; Nothing under this heading means it is there and empty.",
   "Press What the RFP Asks For... to see the items and minimums found in the customer documents. Untick, reword, pick the heading each goes with or add your own, then Save.",
   "Click a cell to see all of its words, then press OK, Needs a Change (say what in the box beside it) or Not Needed. The next cell "
   "you have not looked at is picked for you. The same button again takes the answer back.",
   "Renamed? is a heading close to a missing one. Same Heading reads its words, in that resume only.",
   "When a new version is on Documents, press Read the Files again. Your answers stay where the words are the same; where they changed, the cell asks again.",
   "Right-click a row to open the file, change the name shown or take it out of the list. Export makes an Excel list."],
  ["Nothing is read until you press Read the Files, and no resume is changed.",
   "What the RFP asks for is found by rules and can miss items: read the instructions too. After an amendment, open it again; what is new says New.",
   "Submission Check has one line on the resumes: how many are missing, need a change or are not looked at.",
   "A scanned PDF has no words to read: add the Word file. Page headers and footers are not read."])

READABILITY = ("readability", "Technical Editing", "Readability",
  "How hard each section of a draft is to read: grade level, words per sentence and the share of passive voice.",
  "On a full draft, before a color review, to see which sections need plain-language work.",
  ["Pick the draft and press Read. Each section is a row, in the draft's order, with its grade level, words per "
   "sentence, passive share and words.",
   "A grade level over 14 is marked: that section is the first to make plainer."],
  ["The draft itself is never changed."])

TRAINING = ("training", "Tools", "Training library",
  "Settings > Training library. Every picture line that will teach the reader, from every effort on this PC whose "
  "sensitivity is set and at most CUI, and from files not in an effort. It shows for a role once Settings > Each role's tools has it ticked, and for Admin.",
  "When you have time to make the reader better, or before you send what this PC taught to the person who trains it.",
  ["Pick a row to Fix the text or Remove it. Taught yet says Sent, In the trainer or Not yet.",
   "Start a session: tick efforts, add files (from any folder, an older proposal too), or both. Say once how sensitive "
   "added files are.",
   "The lines the readers are least sure of come first. Confirm, Fix the text, Not text or Skip each one. Stop for now "
   "keeps the session for later.",
   "More > Send to the trainer... saves one file for the approved folder."],
  ["Lines stay in their effort's folder and leave with it; lines from added files stay in the Training library "
   "folder of Stationkeeper Data. Not in SCIF-ready."])
GRAPHICSREVIEW = ("graphicsreview", "Effort", "Graphics Review",
  "The open effort's graphics review (4.285.0): upload pictures, mark them up, talk each mark through and decide. "
  "Graphic designer, Production, the proposal manager and Admin are the designer side: they resolve threads and upload "
  "new versions. Authors and reviewers mark up and decide; authors outside Stationkeeper use the Graphics Review zip.",
  "When a graphic needs review rounds before it goes in the draft.",
  ["Press the plus beside FILES to pick pictures from Documents, or the pictures inside a document. Add a File From This PC... uploads others; "
   "dropping them on the page works too.",
   "Pick a tool above the picture and draw; every mark has a thread in Comments.",
   "File > Export sends a pack to authors; open the pack they send back to bring their marks into this effort.",
   "On a new version, press Fixed or Not Fixed on each comment from the version before, and use the row above the picture "
   "to compare the two.",
   "Check Picture (beside the zoom) outlines terms not on the effort's list (amber) or in a wrong form (red), and text that "
   "looks too small when printed (blue). It decides nothing: acronyms are decided on the draft."],
  ["The review is kept in the effort's folder and moves with the effort."])
