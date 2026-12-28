"""The Guide's topics, in the menu's order (3.53.0: kept apart from guide.py so each stays under 800 lines).
Each: (key, menu group, title, what it is, when to use it, steps, tips). Text only."""
TOPICS = [
 ("start", "Getting started", "What Stationkeeper does",
  "Stationkeeper runs a proposal effort from the customer's first file to the submitted proposal: it reads the "
  "customer's documents, helps the team decide every requirement, and makes the matrix, the setup documents, the "
  "acronym lists and the submission checks. Everything stays on this PC.",
  "You are new to Stationkeeper, or want the big picture.",
  ["The menu on the left is the same with or without an effort open. The effort's pages come first, in the usual order of the "
   "work and with no numbers: Overview, Documents, Shred, Acronyms, Technical Editing, Rules and Graphics Review, then "
   "Drafts, Redlining and Submit. Any of them can be used at any point. With no effort open, such a page says what it is for and offers Open or create an effort.",
   "Under the open effort's name are its own Styles, Formatting and Quick Parts: the recipe for its Word templates. Global "
   "holds the Template Sets that efforts start from, and Words and Terms. Settings is last. Check a Draft is a button on "
   "Drafts. A page's parts are tabs under its title: Schedule, a tab of Overview, holds Calendar, Tasks and Meetings.",
   "Working on, at the top of the menu, starts an effort or a program, switches to another, and opens Efforts and Programs and My Work.",
   "Your role decides which of the team's tools show.",
   "Start an effort or a program from the top of the menu or from the Overview with nothing open, or open one you already have. An effort holds a proposal's work; a program holds a program's documents.",
   "Add the customer's documents in Documents: each is extracted as it arrives. In Shred, say what every piece is, on "
   "the customer's own page.",
   "On Matrix & Outline, build our outline, place what we answer and export the matrix. Setup makes each author's "
   "starting draft; Submission Check checks the volumes."],
  ["Press F1 on any page to open this Guide at that page.",
   "Press Ctrl+K to find a page, an effort, a piece or a person from anywhere.",
   "Every decision saves as you make it. Closing the app never loses work."]),
 ("tools", "Home", "Quick tools",
  "Every tool on any file: drop any file and pick what to do with it, your pinned tools, the files you opened from here, and your "
  "efforts and programs.",
  "A quick job on any document with a tool the Overview's doors do not lead to.",
  ["Drop a file on the dashed box, or Choose files...: Stationkeeper lists the tools that take it (find acronyms, check first "
   "use, pull out all the text, add to Documents, audit). Pick one. A tool that works in an effort or a program asks, in the same step, where the file goes: the one open now, another one, a new effort or a new program (a name is enough).",
   "Paste a picture: a screenshot or a copied figure, read in Acronym Finder.",
   "Pinned tools: one click each. Edit pins... picks them; your role's starting set is only a start.",
   "Shred to setup asks nothing: it works in the effort open now, or with none open keeps the work under the file's own name. The line across the page then reads Kept in: with Move to an effort...: a new effort (its name and where it is saved), or an effort that exists, where a piece already marked keeps its mark; everything moves and nothing is read again. Recent work lists what is kept that way. Make a Word file from a PDF works the same way: the PDF joins Documents as Redline to return, its Word file is made in the Redlines folder, Redlining opens on it, and a move carries both. Recent files lists the files opened here and the files the Acronym Finder scanned: double-click one to open it again with any tool.",
   "Unfiled, from before shows here only while it holds work from before. Name it... makes that work an effort or a program."],
  ["Every document has a named home: an effort, a program, or its own name under Recent work until it is moved. Unfiled takes no new work.",
   "Ctrl+K finds any page, effort, piece or person."]),
 ("mywork", "Home", "My Work",
  "One person's work in every effort on this PC, soonest first: tasks, questions for them, customer questions, "
  "deliverables and graphic needs they own, the requirements they answer, and the sections they lead with page allocations.",
  "Every morning, and when you work on several efforts at once.",
  ["Pick a name in Work for (yours shows first once Customize... > I am is set on Overview).",
   "Read Soonest first: late items are red and on top; requirements are due when the current stage ends.",
   "Double-click a row to open that effort at the right page. By effort shows each effort's stage, due date and sections.",
   "Export... makes a workbook of the list for a status meeting.",
   "3.46.0: the data calls you owe (with their code), and your sections whose newest Draft Status read says Not started or "
   "Over budget, or that requirements were removed. By effort shows each section's draft status."],
  ["My Work only reads the efforts; nothing changes until you open one.",
   "Refresh reads every effort again after teammates' changes come in."]),
 ("efforts", "Home", "Efforts and Programs",
  "Every effort and program on this PC, and a new one.",
  "You start a new proposal or a program, switch between them, or pick up an effort a teammate handed you.",
  ["Press Start an effort (here, at the top of the menu, or on the Overview with nothing open). Type a name, choose where it is saved, press Create effort. Under Programs the button is Start a program, which asks a name only.",
   "Click an effort's card to open it. The menu then works on that effort.",
   "To pick up a teammate's effort, press Import effort package... and choose the .skpkg file they sent. An effort folder moved or copied: Open an effort from its folder... (pick the folder or its Open this effort.skeffort file). Right-click an effort: Archive... (Show archived restores it) or Add to this effort... to merge another copy of it.",
   "To read documents before you know the effort, drop them on Quick tools and pick A new effort: a name and the folder it is saved in."],
  ["Each effort keeps its own decisions, lists and settings. Nothing crosses between efforts.",
   "The card shows the stage, the due date and what needs attention."]),
 ("home", "Overview", "Overview",
  "Where the effort stands. Its tabs are Where Things Stand, Customer, Customer Q&A, Schedule (Calendar, Tasks and "
  "Meetings) and Authors. The first one opens by itself: a row for every job, the customer's card, the next dates and "
  "the deliverables. The header stays at the top while the page scrolls.",
  "Every day: see what is due and what is behind, add tasks and questions, and move the effort to its next stage.",
  ["Read the header: the stage with its gate and how many goals are open (click it for the goals), sensitivity, the "
   "countdown to the customer's due date in your time zone and the submission's. Condense keeps only the essentials.",
   "Win themes and Wall of Truth in the header show them under it on every stage; Hide or the button again folds them "
   "away. Your choice is kept for this effort.",
   "Read the numbers on top. Click one to go where the work is.",
   "Submission requirements: How and when, Formatting and Page limits, each with where it came from. Click one to open "
   "it in Submission Rules; Edit changes what it says.",
   "Add work with + Task, + Question, + Note or + Goal. Each card's Export... is on the card.",
   "Schedule from due date... dates every stage backward from the due date, skipping weekends and your holidays.",
   "When the team is ready, press Move stage... It lists what is not done, with owners. Ticked goals carry into the next "
   "stage, marked as carried, and count at its gate. A hard gate holds the move; only the proposal manager can override "
   "it, with a reason. Every move is in the timeline."],
  ["Under each tool's title, one line says how much of its job is done. Click it for the list: the app ticks what it can check; you tick the lines read by eye.", "Click the effort image, or drop a picture file on it, to set or change it.",
   "Customize... picks which cards show, their order (drag them) and full or half width.",
   "Each stage has a color: the header's top line, the stage pill and the current stage on the track show it.",
   "Export overview... writes one Word file each time: due dates and your summary first. All overviews... lists every "
   "one with its stage and summary, and opens its file.",
   "New files in the watched folders show in a strip under the top bar: Add to Documents... opens them there; Ignore "
   "stops offering them until they change.",
   "Graphic needs lists what was tagged as needing a graphic; Export... makes a workbook for the graphics team."]),
 ("requirements", "Shred", "Submission Checklist",
  "Shred's second tab (4.1.0). What the customer requires of the submission (due date, delivery, copies, formats, file names, page limits, "
  "formatting) with the document that set each rule and what changed it; and every piece the shred said is Format & Submission or a Key Date.",
  "You plan the submission, or a new version changes a rule.",
  ["Read the rules. Each shows its source document and section.",
   "Press Add a rule... for a rule you found yourself.",
   "Use the new due date takes a changed due date into the effort."],
  ["Rule and Date in Shred fill this page from the customer's words."]),
 ("deliverables", "Overview", "Deliverables",
  "Every deliverable of the effort on one board: volumes, forms, plans and CDRLs, with owner, status, pages against "
  "the limit and what is missing.",
  "You track what has to be turned in and who owns each piece.",
  ["Press + Deliverable... to add one, or capture one from a piece in Shred (More captures).",
   "Click a card to see its requirements, what a new customer version changed, its submission check and its files.",
   "Double-click a card (or a row in the list) to open the deliverable's own page: Overview (type, status, owner, due "
   "date, what it is, its guidelines), Format and submission, Parts and people, Requirements, Attachments and files, "
   "Discussion and Dates. < All deliverables goes back.",
   "Format groups...: set the formatting and submission once for deliverables of the same kind; type a value on a "
   "deliverable's page to set its own, clear it to use the group's again.",
   "A volume deliverable is its Structure volume: Make it a Structure volume adds it to Setup, and its "
   "sections, with their leads from Setup, are its parts. Any deliverable can have parts of its own.",
   "Discussion: dated notes with the writer's name; filter by person; pin the ones everyone needs. Each note is also in "
   "the effort's timeline. A deliverable's due date and its own dates show on the calendar.",
   "Double-click a requirement to open it in Shred."],
  ["View: List shows the same deliverables as a table; Arrange: drag them into the team's order, and set the board to "
   "Your order to follow it.",
   "Every name picker ends with Add a person...: add someone once and every picker offers them after."]),
 ("evalcrit", "Shred", "Evaluation Criteria",
  "How the customer will judge the proposal: the evaluation factors and subfactors with their relative importance, and "
  "the deliverables each one judges.",
  "Right after the RFP is shredded, and whenever you decide what a section must prove.",
  ["Pieces typed Evaluation (E) in Shred show here, with the factors captured from them; Add puts one in by hand, as a factor or "
   "under one.",
   "Deliverables it judges... ties a factor to the deliverables it scores; Overview's Evaluation criteria "
   "card and Efforts and Programs show them.",
   "Evaluation pieces are listed below: Make it a factor reads the factor's name and importance "
   "from the customer's words; Open in Shred shows the piece in place."],
  ["Set importance changes a factor's relative importance (Significantly more important to Pass/fail)."]),
 ("effortfmt", "Advanced", "An effort's Formatting",
  "What the customer requires, beside what the effort uses; then the effort's formatting on top of the Global Standards, on this effort only.",
  "An effort needs its own fonts, sizes, margins or header text, or the RFP sets formatting rules.",
  ["What the Customer Requires lists each rule and whether it is met. Use takes its value for the effort; Keep Ours or Confirm settles one the app read.",
   "Changes apply to: Every volume, or one volume of the effort.",
   "Each value is a dropdown: the value another Global set has, or New Value. Beside it is where it comes from. When that "
   "set changed since, Take uses what it has now. A value that breaks the RFP's rule shows in red.",
   "Right-click a setting to go back to what its set gives, or to put this effort's value in a Global set (Undo takes it out).",
   "Every setting... opens Formatting on this effort (an amber band says so); Back to the Effort's Formatting returns.",
   "Footer, the team's line (Rule 7) sets the line under the marking in every Rule 7 footer of this effort. Field, beside "
   "each header and footer box, puts a field (page number, A number, volume values, your fields) where the cursor is."],
  ["Library parts this effort uses lists each part's source: the Global Standards version, a version this effort chose, or its own copy.",
   "Formatting itself edits only the Global Standards."]),
 ("record", "Overview", "Effort Settings",
  "The few facts that define the effort: what it is, who works on it, its stages, and where its files and rules come from.",
  "You set up the effort, change its type, team or stages, hand it to someone, or report status.",
  ["Four groups: Effort (with its type), People, Stages and reviews, Files and sources. Each value is kept as you change it.",
   "Stages and reviews: the line of stages, then the table; Add stage adds a blank stage or a standard review; only the proposal manager changes them when one is named. Files and sources: where it is saved, its volumes' template (Change...), its acronym sources.",
   "Effort status (Word)... and Effort summary (Word)... make reports for a meeting.",
   "Save effort package... makes one .skpkg file with everything, for a teammate or a backup."],
  ["Backing up and putting an earlier copy back are on Effort Backup, at the foot of the menu. Settings > Efforts > "
   "Export the full effort... copies it into a dated folder named for the effort and its stage."]),
 ("activity", "The effort", "Effort Activity", "Everything that happened in the effort, by day: who did what and when.",
  "You want to see what was done, or when something changed.", ["Open Effort Activity at the foot of the menu. The newest day is first."], ["It only reads; nothing here changes the effort."]),
 ("backup", "The effort", "Effort Backup", "Where the backups go, when the last one was made, and putting an earlier copy back.",
  "You want to check the backup, move it, or recover something.",
  ["Open Effort Backup at the foot of the menu. Back up now makes a backup at once. Change the folder... picks where every effort's backup is kept.",
   "Put back an earlier copy... lists the copies; what you have now is kept as a copy first."], ["Backups also run on their own after each change."]),
 ("meetings", "Overview", "Meetings",
  "The third view of Schedule, a tab of the Overview: who was there, the notes, and the topics to follow up, each open until someone marks it "
  "considered.",
  "After a kickoff, a color team debrief, a customer call or a working session: anything said that must reach the response.",
  ["+ Meeting: give it a name, then set the date and time, the participants (Choose...) and the notes.",
   "+ Topic adds a topic: what it is, what it points at (a section of the structure or a requirement) and its owner. Topics "
   "from notes offers the notes' lines that start with -, * or Topic:, Action:, Decision: for you to tick.",
   "When a topic has been taken into account, select it and press Considered (who and when are kept). Not needed asks why.",
   "Select words in the notes and press Make a topic of the selection (or right-click): the topic box opens with them.",
   "Export to Word... saves the meeting, its notes and topics. Open in Excel opens the effort's own workbook: a meeting is a row of its Meetings tab (a date and a title are enough) and a topic a row of its Topics tab, with its meeting picked from the drop-down."],
  ["Open topics show on Overview, in My Work for their owner, and on the card of the piece or section they "
   "point at in Shred.",
   "A stage gate can hold until every topic is considered: add the goal Every meeting topic considered in Effort Settings."]),
 ("library", "Documents", "Documents",
  "Every document of the effort: customer files and every version of them, categories, folders, tags and roles.",
  "Documents arrive: the RFP, amendments, Q&A rounds, forms, task orders.",
  ["The folders at the left are the effort's folder as it is on disk. Click one to see its documents; Find looks in every folder. Show says which: Everything, From the customer, Internal or a type. Made by the app and Trash are the last two.",
   "Press Add Documents..., or drop files on the page or on a folder. Each file has its own Type and Folder; Set All Files To, over the list, fills every row. A Customer Doc also has its stage, Draft, Final or Amendment with its number, and can be a version of a document you have. In a program only the type is asked: its files go to Program Documents.",
   "A double-click, or Enter, opens a document in its own program. A document with older versions has an arrow: they sit under it, newest first, and each has Compare with the version after it. A draft's older versions start open.",
   "New folder makes a folder inside the one that is open. Move to..., or a drag onto a folder, moves the selected documents and their files. Right-click a folder to rename, move or delete it.",
   "A file you put into the effort's folder is added by itself, where it sits, with its folder's type or no type, and nothing reads it. A file in the customer's "
   "folder or a folder you watch shows at the top of Documents: Add to Documents... or Ignore.",
   "Type says what a document is: click the tag on its row and tick Customer Doc, Deliverable Draft, Redline, Form to Fill In, File to Submit, Reference or a type of your own (New Type..., also typed in Add Documents). A program has its own list. Edit My Types... renames and removes yours. Show lists one type. "
   "Right-click a folder > Files Here Are... sets the type a file put there takes. A file that goes back says which deliverable it is, "
   "here or in Add Documents; a document marked Redline is listed in Redlining, which its deliverable also opens.",
   "The same document, edited: adding it again offers Replace the file. The document and its version stay, it is read "
   "again and its pieces keep their types. Right-click a document for Replace the file..., Read it again and "
   "Delete..., which moves it to the effort's Deleted folder (Trash, the last folder, puts it back or empties it) with its acronym finds, Move to another effort..., which takes it there with its finds, decisions and a draft's readings, and Take out to the Acronym Finder..., which makes it a Finder job of its own with its finds and decisions.",
   "For an amendment that says what to change, press Apply its instructions... to make the Conformed version."],
  ["Initial and kind... and Rename... fix a document's details. The customer's files are never changed.",
   "A document marked above CUI is refused on a regular install. Follow your site's spill procedure."]),
 ("read", "Documents", "Extracting",
  "What happens when a customer document is added: every piece is cut out of the page, scans and pictures are read "
  "with OCR, and nothing is dropped. The document is then ready to shred.",
  "A new solicitation arrives with many files, or a document shows Not extracted yet.",
  ["Add the documents in Documents, then pick each one on Shred to extract it; the progress panel shows each file and page.",
   "A document not extracted yet: select it and press Extract it. Open it in Shred when it is done."],
  ["Scanned pages and pictures are read by the OCR reader (AI and ML), on this PC.",
   "Every extraction runs the text check: Matrix & Outline > Coverage shows it file by file."]),
 ("custqa", "Overview", "The Q&A log",
  "The formal questions you submit to the customer: their exact words and where they are, your question, its status and the answer. It is the Customer Q&A tab of the Overview.",
  "Before the questions-due date, and when the answers come back. Until they are sent, the Overview has a line for them.",
  ["In Shred, select a piece (or drag across words) and use Capture > Question. It quotes the customer and the "
   "place for you.",
   "Here, edit the question, its category and owner, and move it from Draft to Approved.",
   "Export to Word or Excel, or fill the customer's own Q&A form. Exporting can mark the questions Submitted; so does Mark as Submitted.",
   "When the customer's Q&A file is in Documents, press Read the Answers, then say what each answer does on the Answers view."],
  ["Every exported question names the customer file it is about. Owner, status and notes never go out."]),
 ("datacalls", "Overview", "Data calls",
  "What the team needs from its own experts, asked so it gets answered: what is needed, the section or requirement it "
  "serves, how much (word-count guidance), an example of a good answer, the owner and the due date.",
  "When a section needs facts, numbers or a story only an expert has: past performance, staffing, technical detail.",
  ["+ Data call: say what you need, choose the section, add the requirement, how much and an example, then the owner and due date.",
   "Send Word files... writes one Word file per person with their open calls (they become Sent). Each call has a code (DC-1...).",
   "The person types in each Your answer box and sends the file back. Read answers... puts each answer back on its call.",
   "Place in the section puts an answer into the response structure as context: the section's author sees it in the setup, "
   "the author packet and Everything for this section."],
  ["Show: Overdue lists calls past their due date with no answer. The Author drafts gate can hold until every call is answered."]),
 ("assign", "Shred", "Shred",
  "The customer's document as it looks, every piece boxed. Say what each piece is (4.5.0: one job here; placing is "
  "Matrix & Outline > Place). A customer document is extracted when you pick it on the list; a new version is listed as new.",
  "From the first read until every piece is shredded, and again when a new version arrives.",
  ["Click a piece. The pane shows What it is: Requirement (R), Instruction (L), Rule (U), Date (D), Evaluation (E), "
   "Deliverable (V), Information (G) and Not applicable (X), as chips. A click or a key puts a type on; again takes it off.",
   "A piece can be several things: a requirement that is also a date shows on Requirements and on Submission Checklist. "
   "Not applicable clears the rest. The shred's decision follows: any answered type makes it a requirement (L from "
   "Instruction, M from Evaluation); only Rule, Date or Information makes it the customer's; none leaves it undecided.",
   "The suggestion shows first on the bar beside the piece, with why on the pane. Enter takes it and goes to the next piece not shredded; a chip or a key sets a type and stays.",
   "Capture (a menu in the pane) files the picked words: a contact, an objective (O), a key point (K), a graphic need "
   "(P), the effort's own captures. Format & Submission and Key Date cover the rules and the dates; Acronyms holds "
   "the acronyms; Ask a question puts a customer question, citing the piece, in the Q&A log.",
   "Drag across words to pick just those words. Make a piece (Shift+S) makes them a piece of their own; Split (S) "
   "splits at a clicked word; Combine (J) joins the selected pieces. Fix text (F2, in More) has the rest.",
   "Several pieces at once: Ctrl+click, drag a box, or Ctrl+A; a chip then acts on all of them. Esc clears the selection.",
   "N goes to the next piece not shredded in this document.",
   "A piece a new version changed shows Changed by <version> on its pane until it is shredded again; a new one shows "
   "New in <version>.",
   "Select pieces and a bar shows above them: the types, Combine, Split, Take the selected suggestions. When a document is "
   "done, tick This document is shredded. More holds Fix text and Fit width (Ctrl+0). Text the reader missed: drag a box, "
   "right-click inside it, Add missed text. Space and drag or the middle button moves the page; Ctrl+wheel zooms.",
   "Settings > Shred: decisions and captures sets every type's and capture's name, key, color and showing.",
   "See it as: On the page or As a table. The table has a row for each piece (ID, Type, Section, Page, Words, the "
   "piece); click a column heading to sort by it, and filter by document, type or Not shredded only. A type is set in "
   "either view, with the same keys (Set type, a type's letter, Enter, N); Ctrl+Z undoes in both. Open on the page "
   "(or a double-click) opens the row's piece on its page. Export > Draft compliance matrix... is on the table: it "
   "writes the rows shown, in the order shown.",
   "Fix text marks a line a heading at H1 to H9, or Not a heading. A marked heading, numbered or not, sets where its "
   "pieces are found in the matrix, the outline and the setup.",
   "Select words in a piece and right-click for Compliance language: just here, everywhere (the compliance words "
   "list) or not here. The piece keeps its type.",
   "Structure (O) types the piece that says how the response must be organized; Matrix & Outline reads those pieces "
   "into our outline.",
   "On Place (Matrix & Outline), the pane says where the piece goes and why: Place it (Enter), Another section..., "
   "Leave it out of the matrix... Rules, dates and information stay in Shred; an evaluation piece links through Crosswalk.",
   "Captured words stay verbatim with where they sit; Ctrl+click pieces far apart for one excerpt.",
   "To the Wall of Truth (a capture's card) puts an objective or key point on the effort's Wall of Truth.",
   "A graphic need lists on Overview.",
   "The colors on the page: each type its own; a captured piece has a pink outline and what was captured in the margin.",
   "Undo (the frame's) puts a type and its decision back in one step.",
   "The pane scrolls on its own; the page keeps its place."],
  ["J joins pieces; S splits one where you clicked (Split here).",
   "Ctrl+Z undoes. Ctrl+F finds a piece by its words or number.",
   "On a later version, changed pieces are outlined in amber and new ones in green. Show the old page shows what it "
   "was."]),
 ("prove", "Matrix & Outline", "Coverage",
  "Matrix & Outline's Coverage tab: every piece of every customer file, by decision, and the text check, which reads each file "
  "word for word and finds text the reader missed (in tables, text boxes, headers and footers).",
  "Before you call the shred finished, before a gate, and when someone asks whether every line was read.",
  ["Read the table: requirements, context, the customer's, ignored, and requirements with no section yet, per file.",
   "Press Run the text check. If anything is missing, press Add the missing lines: they go in their place in the document.",
   "Documents shows the same thing a document at a time."],
  ["Every extraction runs the text check too, and says the result in the status bar."]),
 ("sort", "Quick tools", "Themes",
  "Themes that run across sections (cybersecurity, transition, staffing) on requirements, for filtering and "
  "assignments. They never make headings: our outline starts on Matrix & Outline.",
  "After the documents are shredded, and whenever an amendment adds requirements.",
  ["Start from...: the RFP's headings (its own numbering), the evaluation factors, or the starter list. Rename a "
   "topic in your own words; its requirements stay with it.",
   "Unsorted, at the top, holds what has no topic yet. Select rows (Ctrl or Shift for more) and press 1 to 9 for the "
   "first nine topics, or pick a topic and File. Also under adds a cross-reference; the first topic stays the home.",
   "+ Subtopic puts one under the topic picked; Merge into... moves a topic's requirements to another and keeps its "
   "name as another name; Split... cuts a compound sentence into parts with the same words (IDs .a, .b).",
   "Overview: each area's requirements, how many are shall, should and may, and how many come from L, M and the SOW.",
   "Read back from Excel...: a matrix workbook edited in Excel (ID and Topic columns, topics separated by ';') files "
   "each requirement under the topics typed there.",
   "Suggested: in Unsorted, each requirement whose words point at one topic shows it and why (a topic's Keywords... "
   "count most, then the words of its name). Take the suggestions files the selected rows, or every row shown.",
   "View: Structure: each topic beside the response outline. Map to it (a topic fills a section), Make subsections "
   "under it (a section per selected topic, subtopics under it), Place their requirements (each kept one goes to its "
   "home topic's first section), and Our fit (Strong, Partial, Gap) per topic. For an RFI or sources sought, Make the "
   "response from the topics adds a Response volume with a section per topic. The line on top says what is still "
   "missing."],
  ["These are the same topics as the matrix's Topic column.",
   "A topic can name its response sections: a requirement kept with no section goes to its "
   "topic's first section."]),
 ("matrix", "Matrix", "Matrix",
  "The compliance matrix as the customer will see it, built from what was shredded and placed.",
  "You deliver the matrix, or share it with the team.",
  ["Design... opens the columns, rows and Save as a view... beside the matrix. Add a column... adds your own.",
   "Press Export the matrix..., or Export the compliance package... for the matrix with its reports.",
   "Save as the team default keeps this layout for new efforts."],
  ["The exported workbook is a dated copy. Exports are never overwritten."]),
 ("shredacc", "Quick tools", "Accuracy",
  "How well the shred finds requirements, measured on your own set of public RFPs: recall (the real requirements it "
  "finds), precision (its flags that are real) and the kind, against the 95% target, release by release.",
  "Whenever you add an RFP to the set, and after each release.",
  ["Make a folder for the set (Choose the folder...; it starts as Stationkeeper Shred Set in your user folder) and save "
   "public RFPs in it: the RFP, Sections L and M, the SOW, any amendments.",
   "Add an RFP to a test effort's Documents and shred every piece: requirement (with its kind), context or drop.",
   "Back here, press Save this effort's shred as answer keys: a key is saved beside each RFP the effort read.",
   "Press Score the set. Each RFP shows its scores; the set's scores go in By release."],
  ["The set stays on this PC. The build scores it each release and logs the numbers only, never a file's name or text.",
   "The build stops when recall drops below the floor: the first run's score, raised as the shred gets better."]),
 ("crosswalk", "Matrix & Outline", "Crosswalk",
  "Matrix > More > The L/M crosswalk... Section L says how to write the proposal, Section M says how the customer scores it, and "
  "Section C, the SOW or the PWS says the work. Each row is one instruction beside the factor that scores it and the work "
  "it describes; the gaps show instructions nobody scores and factors with no instruction.",
  "Right after the first read, while you build the structure: it shows which sections carry the score.",
  ["Read the rows. Gaps show where an instruction has no factor or a factor has no instruction.",
   "Press Export the crosswalk... for a review or the proposal manager."],
  ["The crosswalk fills in from your L, M and SOW decisions in Shred."]),
 ("compare", "Documents", "What changed",
  "A card per change a new version of a customer document made: the old and new wording, what it touches in our response, "
  "and No impact, Re-shred or Ask a question on the card. Any two files (under More): our drafts or any files, with the "
  "redline in Word.",
  "An amendment or new version arrives; or you need to know what changed between two drafts.",
  ["It opens from Documents: Compare with, on an older version's row. Versions picks another pair. Decide each card; Next change goes to the next one to decide, Open in Word as "
   "tracked changes shows both versions in Word. Export: Redline (Word)..., Change list (Excel)..., Author briefs....",
   "Any two files: Choose... the earlier and the later file (Word, PDF, PowerPoint or Excel), then Compare. Only changes "
   "hides the sentences that stayed the same. Redline (Word)... exports the changes marked; Tracked changes (Word)... "
   "saves a Word file where each change is a tracked change to accept or reject. Two Word files are compared by Word "
   "itself (formatting kept) when Word is on this PC; other files as their text.",
   "Checks in detail's Open in What changed, and dropping two files on Quick tools, open Any two files with both picked."],
  ["Adding a new version says at once what it changed. Review the changes opens this page on that pair."]),
 ("outline", "Outline", "Outline",
  "Our response structure: volumes and sections at H1 to H9. Start our structure offers two doors to the one outline: "
  "the customer prescribes it, or we build it.",
  "When the shred has reached the pieces that say how the response is organized, or as soon as you have headings.",
  ["The customer prescribes it: in Shred, select the piece that sets the structure (\"shall be organized as follows\", the "
   "volumes) and type it Structure (O). Outline lists it in the customer's words; Use it shows the headings to fix. When no piece sets it, Use the customer's headings... takes all of them or some; with no headings either, it says No piece sets the structure yet.",
   "We build it: Draft headings from... the customer's headings, the SOW or PWS, the evaluation factors, or blank. "
   "Arrange them, then Structure... > Use it as our structure.",
   "+ H1, + H2 and H4 to H9... add sections; + Volume adds a volume. Structure... > Check against the required "
   "structure lists a required heading renamed, taken out or moved."],
  ["Place (the next tab) puts each requirement in its section, the customer's page beside our outline.",
   "Setup shows the same sections: who writes each, when, and the starting drafts."]),
 ("setups", "Setup", "Setup",
  "One page for the response's sections and each author's starting draft: build the sections, say who writes each and "
  "when, pick the template, and make the setup: the volume's template with every section's heading, and under it the "
  "customer's words, how it is scored, the PM's direction, its pages, its lead and due date, in hidden reference styles.",
  "As soon as you have headings, even before the customer's documents are read; and again after the shred, a new "
  "template or new direction.",
  ["No sections yet: drop a file on the page or Bring in an outline... (Excel, Word or PDF), or type the sections, then Use "
   "these sections. Choose the Word template... works before or after the sections.",
   "The sections: right-click one to rename it, make it a heading level, unnumbered, a divider or a placeholder, start a "
   "Word section, add one below or under it, move it or delete it. Enter adds one below, Tab and Shift+Tab change its "
   "level, F2 renames, Delete takes it out, and a drag moves it.",
   "Pick a section: type its Lead, Contributors, Due date and Pages, and the Management guidance (saved as you type); "
   "add references for the authors and use the notes on the section. What it prints "
   "shows what the setup will put there; the Preview tab shows the volume's pages.",
   "Add elements... puts the Table of Contents, the lists, Acronyms and Abbreviations and the rest in. Place library "
   "items and what is not placed yet from the right.",
   "Make the setup: each volume's template with the setup written on it. Export has Plain setup, Changes for authors, "
   "Send author packets and Strip setup; More has Edit as text / Start from, What fills each section, Setup styles, Outline "
   "versions and Outline layouts."],
  ["Show/Hide in Word shows the hidden reference text. The Structure Builder became part of this page in 3.74.0."]),
 ("storyboards", "Setup", "Storyboards",
  "One sheet per section before anyone drafts: the key message, the win themes it carries, the approach, features "
  "with benefits and proof, and its graphics, beside its requirements and page allocation.",
  "After the Response Setup goes out and before the first draft; review them at a storyboard review.",
  ["Pick a volume, then a section on the left. Its lead, writers, page allocation and requirements show at the top.",
   "Write the key message and the approach. Tick the win themes the section carries. + Feature adds a feature with its "
   "benefit and proof.",
   "Set the status as it moves: Drafting, Ready for review, Approved. It saves as you type.",
   "Export the volume... makes one Word file, a page per section, for the review. Export this section... makes one."],
  ["Win themes come from Overview (+ Theme... under Win themes); a theme linked to the section is ticked for you.",
   "Graphic needs tagged in Shred for the section list here too."]),
 ("drafts", "Drafts", "Status",
  "Read each volume's newest draft back by the response structure's headings and the setup's styles: where each section stands "
  "against its page allocation, requirements an author removed, and styles pasted text brought in.",
  "While authors draft: before each color review, and whenever you want to know where the volume stands.",
  ["Volume folders...: each volume's folder (its synced library). Its newest Word file is offered: File as the next draft keeps it on Documents, and Read the drafts reads each volume's newest draft on Documents.",
   "Sections: Not started (none of the author's own words), Under way, Near budget (half the page allocation or more), Over "
   "budget. Pages are counted from words: set Pages from words to your team's figure.",
   "Requirements removed or moved: placed requirements whose text is gone from the draft, or under another heading.",
   "Styles brought in: styles the setup's template did not have. Fix a Copy maps them onto the standard's styles.",
   "A draft filed on Documents is offered under the Acronyms tabs (is new, with Check it) and read against the list in the background only when you press Check it; the line then says how it stands. Each draft has one reading: Acronyms > Decide > Scan again reads every draft again and replaces its reading, and Changes shows one draft's changes by kind; pick a line there to see its place in the draft and decide it on the card beside the list.",
   "My Work and Overview's Drafts and data calls card show the newest reads; the gate goal Every section drafted "
   "holds until every section read has words of its author's own."],
  ["The page allocation comes from Structure > Page Allocation. Word's own page count from the last save is in the summary line."]),
 ("truth", "Technical Editing", "Facts and Numbers",
  "The effort's Wall of Truth: the one approved way to state every fact the proposal repeats (cleared staff, square footage, "
  "contract values, names, the customer's terms). Check the drafts finds every place a draft disagrees, two volumes that disagree with each other, and an old name or number left in another file.",
  "Start it at kickoff; check the drafts before every color review and before final.",
  ["Press + Truth... and fill in what it is, how to write it (142), the words it appears beside in a draft (cleared "
   "staff, cleared employees) and anything never to write. Name the owner who confirms it.",
   "Add the Global facts brings in the company facts every effort shares; Put on the Global Wall shares one. When a fact changes, change its value: the old one is kept, and the check finds it wherever it is still written.",
   "Press Check the drafts. Each finding shows the volume, section and sentence. Right as written leaves one out next time. "
   "To Look At holds the sentences that give the approved number and a different one: the app cannot tell which states the fact. Volumes Disagree needs no truth on the wall: two volumes give different numbers for the same thing. Use This puts that number on the wall; Both Right leaves the pair out until a number changes. In Your Other Files lists resumes, graphics and other files of ours that still have an old name or value; double-click one to see it on Documents.",
   "Export the wall... makes the page to post in the war room and hand to writers; Export... gives the editors the findings."],
  ["It reads each volume's newest draft on Documents, and Word files in the Volumes folder; then our other files on Documents and the pictures, in the background, with Stop. The customer's files are left out, and no file is changed. The line names a fact in no draft, and any file or picture it could not read.",
   "A date in amber in Confirmed means nobody has checked that truth for 30 days: press Confirm when it is still right."]),
 ("acronyms", "Acronyms", "Decide, List, Changes, First use",
  "One place for acronyms, abbreviations, units and symbols, in four tabs that follow the job: Decide (finds still to decide, from the customer's documents and our drafts), List (the terms in this effort's list, and Show > Lists to submit, by volume), Changes (what changed between two drafts: pick the draft and the draft to compare it with; the changes sit under New, Gone, Meaning differs, First use moved, In a figure and Flags sent to authors) and First use (each acronym's first use in our drafts, and the fixes saved for Word).",
  "At the start (the customer's documents), throughout (each new draft: file it on Documents, decide what is new), and at the end (first use, and the lists you submit).",
  ["The line across the top of every tab: Customer's lists: N of M in use (this effort) and Databases: N of M in use (this PC). Each opens a list with a tick for each one: the scan runs only against the ticked ones. A customer's list comes in through Documents. Databases are added and removed in Settings, Acronym databases; Add to database writes to Acronym Database, and the others are read where they are and never changed. The effort's list is the Acronyms tab of the effort's workbook (a term typed under its last row is in the list a few seconds after you save); each customer's list is a tab named Customer list ..., which the app reads and does not change.",
   "Decide's bar: Next to decide, Read again (the customer's documents and each volume's newest draft), Add a file... (a file not in Documents, read with the files already read; a file with the name of one read before asks if it is a new version), Paste a picture and Add a term. No More. Showing narrows the finds to the customer's documents, our drafts or one file. Show opens on To decide: a find leaves the list when it is decided, and Show brings the decided ones back.",
   "List's bar: Export the list... (Lists... and Flags (Excel)... are inside it), Add a term, Open in Excel. Notes says New or Removed since the last draft; Show: Differs from the volume's Acronyms table lists what a volume's own table and its text disagree on.",
   "First use: pick a volume; its findings are grouped by kind, Missing first use first, each group in reading order, under To decide, Accepted and Denied. Accept or Deny, here or on the First Use form in Word: one set of answers, each kept at once for the other side. Undo the last decision takes back the last Accept, Deny or Accept all. Each finding shows its words now and after the fix; Change the fix... types your own. Export copy with first-use changes writes the copy with every accepted fix as tracked changes and opens it in Word. A term needs first use only at the first-use number of uses in the running text (3 unless changed); Not counted lists the parts left out. First use is judged in paragraphs only: never a picture, a text box or a table.",
   "The small tag before a term says its type: Acro, Abb, Unit or Sym. Filled, the term has a definition; an outline, it has none yet. The legend is above the page and above each list.",
   "Decide has two views: On the page and As a list. On the page the Decision Card opens beside the Preview, level with the find; drag it by any spot that is not a button or a box. Minimize, the short line at its top right, puts it out of view and the Quick Bar shows at each find instead, with the find's label (drag it anywhere; More opens every choice); Show Decision Card brings it back. When a find has parts (LH MLG), each part has a tab under the term, with the full find last: decide any of them, one at a time, and + Part adds a tab for any other part. A part you add is boxed everywhere it is written at once, with no new scan. Add to effort list, the Not a term choices and Author review each move to the next find to decide, then the next page with finds. "
   "The Not a term choices are Choice Rows on the Decision Card, one Choice Button each (hover one to see what it does): Not a term here (This effort, This document, This page only, Part of a word...) and Never a term (Ordinary word, Exclusion list: this effort or every effort, Not text on a picture). Ordinary words go on the shared Ordinary Words list; the Exclusion Lists hold only what you put there on purpose. Highlight a find with the words around it (18 SDS) and the Decision Card offers Make one term: 18 SDS. Under Add to effort list, a find like FAT/OAT shows its pieces as tick boxes: Add adds every one ticked; with the whole unticked, the find is tied to its first piece. Pick letters... keeps any other part. Every meaning is on the Decision Card, in the Meanings Box, which scrolls. Edit the find...: type or highlight what it should be (a longer term such as 18 SDS, or what a misread should say), and the decisions read Fix and add to effort list, Fix and mark Not a term, Fix only and Fix and mark for author review. Select finds side by side to combine them into one term.",
   "From a picture, The picture says something else... offers Part of a longer term... (VW in MOC-VW, held where they "
   "sit together), Misread letters... and Not text. Each fix also saves a training sample with the effort.",
   "More holds Plural of, A form of (it asks: the same term written differently, or the term plus a number or code), Part of a longer term, Add to the Acronym Database and Remove "
   "from the list. The Exclusion Lists (never to decide in any effort; Exclusion Lists.xlsx beside Global Standards) are in Words and Terms.",
   "Add to the database keeps the term and its meaning in the Acronym Database, apart from the effort's list "
   "(usually after submission). Add a term... adds one by hand: to this scan, the effort list, the database, or all three.",
   "The Decision Card: the definition, then two lines. Candidate is the term: fix it there if it was read wrong, and the list gets what you type. Definition: pick one, type one, or leave it empty. "
   "Add to effort list and Not a term each move to the next term to decide. More has Part of a longer term, Plural of, A form of and Add to the Wall of Truth. On the page, when a find is read right and only part of it is the term (PCU of PCU-28): Keep only PCU, or Pick letters... on the longer find's Decision Card; PCU-28 is then not offered again, and the same pattern is asked once. A form of has a box, Also show it in the list beside the term; left off, the variation is decided and stays out of the list and the term's cell.",
   "The Preview boxes what the scan read. Page < and > go through every page or picture of the file. Click a box to see "
   "what it read, or select words in a passage: the Decision Card shows them with As the candidate and As the definition. A click on a box that holds another term puts that term on the Decision Card. A "
   "reading fixed on a picture is kept for every later scan on this PC. Find < and > step through the finds and come back to the place. Drag to draw a box: Read this area again. Highlight words, or draw a box, then right-click: Add selected as a term; right-click a find and choose Flag this place... to keep a note for the author (The list: the Flagged filter, and Flags (Excel) under Export); right-drag or Space to move.",
   "The table: click a heading to sort (again to turn it around); Ctrl+wheel or Ctrl+plus and minus change the text size; "
   "right-click a row for every action; double-click for Details. Select several rows to act on them together.",
   "Show > Skipped and corrected terms...: the Exclusion Lists and Part of a word (Take off brings a term back), and Fixes for "
   "misread text... (a picture's misread word, KSF for KSE, fixed for every later scan). The Decision Card of a find with letters "
   "joined by a hyphen has Read as one term (or Read them apart) for the effort; a term with several meanings has Meaning from context.",
   "Acronym List: edit a definition in place. Export the list... for the team. Import a list... reads any Excel or CSV "
   "list and merges it (new terms come in the list; the same meaning fills empty fields; a second meaning is kept under "
   "Other definitions for review). Export... picks the columns, format and volumes; Every "
   "effort... puts every effort's list in one workbook; Import a volume's list... brings a volume's own list in; "
   "Used in volumes is filled from the drafts that use each term when the drafts are read; Activity, New in the last scan, Show in scan, Open in Excel and "
   "Reload help run the list; Add to the Acronym Database (on the row) keeps chosen terms for every effort. Show > Meanings not in the Acronym Database lists the terms whose meaning the database does not hold, with Add to the Acronym Database for the selected rows.",
   "First use in your volumes is checked in Quality > Submission Check (Check first use... on the Acronym List opens it).", "In a program each document has its own list: pick the document right of the tabs (Document). A meaning decided in one is offered first in the next, naming its document; Not a term holds for the whole program."],
  ["The customer's own definitions win over the acronym database.",
   "The list is kept in the effort's Excel workbook, in the effort's folder."]),
 ("lists", "Shred", "Lists to Submit",
  "In the Acronym List (Show > Lists to submit, by volume, 3.37.0): the acronym list for each volume from what that volume "
  "actually uses.",
  "At the end, when the volumes are final.",
  ["Review each volume's list.",
   "Press Export the lists (Word)... or Export (Excel)...",
   "Record in the effort list notes which volume uses each term."],
  []),
 ("acrtool", "Quick tools", "Acronym Finder (its own window)",
  "The acronym scan as a tool in its own window, for quick jobs with no effort: scan any files, check each term's meaning "
  "and where it was found, export the list, check first use in your own Word files.",
  "When you need a list of a document's acronyms and their meanings, or to check a submittal's first uses, fast.",
  ["Open it from Home (Quick tools: a pin, or drop a file and pick Find acronyms), or start the program with "
   "the acronyms switch (a shortcut to Stationkeeper.exe with /acronyms or the double-hyphen form opens only this window).",
   "Add files...: every acronym, abbreviation, unit and symbol, in typed text and in pictures, with its "
   "meaning. Select a term: its card shows where it was found, the picture or page with every reading boxed (yellow is "
   "the term), or the passage with the term highlighted. Find < and > step through every find.",
   "Export the list...: each term and its meaning as a Word table, an Excel sheet or a CSV. Excluded terms, terms marked not "
   "a term, and plurals and forms tied to their term are left out. Add to an effort or program (at the far right of the tab row): pick an effort, a program, New effort... or New program...; the documents, every find and every decision of the job go into it, and its Acronyms page opens on them. The scan is not run again, and a copy from before is kept in its backups.",
   "Check first use...: pick your Word files in submission order. For each acronym: where it first appears in running text, "
   "whether it is spelled out there, and the terms the list does not have yet. Export the report to Excel.",
   "Job: each job is named by the first file it read. Add files... and Paste a picture ask what a file is once the job "
   "read some: another file for this job, a new version of one of its files (compared with it on a Changes tab, where a "
   "Gone term has Take off the list), or the start of a separate job. Scan again reads the job's files again. Customer's lists... holds the customer's own lists. Remove "
   "this job..., at the foot of the Job list, takes the job off this PC; the files it read are never changed.",
   "Symbols: beside the definition box, Greek letters, subscripts, superscripts, math, accents, units and arrows. Right-click "
   "a box, or press Ctrl+Shift+Space, to make the selection subscript, superscript or normal text (H₂O, m²)."],
  ["Its list is its own, on this PC, apart from every effort; it reopens with the last scan."]),
 ("firstuse", "Quick tools", "First Use Check (its own window)",
  "One or more Word files checked on their own: where each acronym is first used, and every acronym used before it is "
  "defined, never defined, or spelled out more than once.",
  "Before a document goes out, or whenever you need to know a draft's first uses fast, with no effort open.",
  ["Open it from Home (Quick tools: a pin, or drop Word files and pick Check first use), from Submission Check, or start the program with "
   "the firstuse switch and the Word files after it.",
   "Add Word files (or drop them on the window) in the order they are read. First use restarts in each file, in each section "
   "of each file, or runs across all the files. Press Check.",
   "Problems lists every fix and check: used before it is defined (with where it is spelled out later), never defined, "
   "spelled out again (with where), defined but never used again, written as (ACR) without its words. Every acronym "
   "shows them all.",
   "Select a row: the place shows on the right, the passage with the acronym highlighted or the picture with it boxed.",
   "This place is the first use: when the first place it appears is not the one that counts (a heading or a figure, say), "
   "select the place in the list and press it; the check counts from there. Back to the first place it appears undoes it. "
   "Entries in a table of contents never count as a first use.",
   "Export the report to Excel."],
  ["Submission Check does the same for an effort's volumes and also compares each spell-out with the effort's acronym list."]),
 ("fulltext", "Quick tools", "Full Text (its own window)",
  "Every word in the files you choose, typed text exactly and picture text through the reader (equations in linear form), "
  "shown in one box and saved as text.",
  "When you need a document's words as plain text: to search it, compare it, or paste it somewhere else.",
  ["Open it from Home (Quick tools: a pin, or drop files and pick Pull out all the text), or start the program with the fulltext switch.",
   "Choose files..., Choose a folder..., or Acronym Finder's files (the files its open list scanned). Press Read all the text; "
   "Stop ends it.",
   "Save as one .txt..., Save one .txt per file... (each named after its file, with _fulltext), or Copy."],
  ["The text carries the same classification and markings as the source files. Save and handle it the same way.",
   "The same reader and sandbox as the scan; nothing leaves the PC."]),
 ("techedit", "Technical Editing", "Copy Review",
  "Copy Review: the editor's pass on the words of a Word draft, by rules: mechanics, consistency across authors, Chicago "
  "style (numbers one to nine spelled out), plain language (30 words a sentence, passive voice), the customer's words, "
  "claims without proof and leftovers from reused text. Every finding is a suggestion you accept or skip.",
  "Before a color review on a complete draft (Full copy review), after authors merge (Consistency and mechanics), and in "
  "the last hour before the PDFs (Last look).",
  ["Pick the draft (any Word file on Documents; the last line of the list adds one from this PC) and the level, then press Review.",
   "Filter by group, Fix or Check, and status. Select a finding: its sentence, the words marked, the suggestion and why.",
   "Accept puts the fix in the edited copy. Skip here leaves this place alone on every later review and draft. Skip in this effort "
   "turns the rule off for the effort. Add to the style sheet makes a term the effort's own, or a word known.",
   "Make the edited copy writes the accepted findings into a dated copy beside the draft, as tracked changes with a comment "
   "naming the rule. Open it in Word and use Review > Accept.", "Every answer is saved as you make it; the line above the list says where a draft stands and, on a new draft, what is new.",
   "Cross-references (pick that kind to see them all): where each is, what it points to, what it shows now and will show. Choose target... on the row; Word applies them (Apply Cross-reference Fixes). A range or list, such as Tables 2-1 through 2-6, is one row: Range, Range not linked or Range wording. Compared with the earlier version of the draft on Documents: New since, Still there, Fixed since and OK, each with a count (click a heading to fold it).", "Fields: a field that names a style the draft does not have, a missing bookmark or document property, a link to an outside file, a date that changes each time the file opens, a file name or path, and a field that shows an error. It only reports: correct the field in Word.",
   "Style Sheet (its own page): the effort's terms, words known, rules on, Keep together and Proper nouns, which Word reads "
   "too; Export the style sheet... gives authors a Word file. Readability: grade and passive share by section."],
  ["The draft itself is never changed.",
   "Spelling uses an English word list and the Global custom dictionaries (Words and Terms); banned phrases come from Global "
   "Lists; acronyms are read from the acronym list, and fixes to them stay in Acronyms.",
   "Drop a Word file on Quick tools and pick Copy Review to use it with no effort open."]),
 ("reviews", "Drafts", "Color Reviews",
  "Color team review packets: a Word file with every requirement under its section, for reviewers to give a verdict "
  "and comments, read back onto each requirement.",
  "Red team, gold team, or any review where people mark up the response against the requirements.",
  ["Press Build the packet... and choose the stage. Send the Word file to the reviewers.",
   "When it comes back, press Read back a packet... Verdicts and Word comments land on each requirement.",
   "See the score by section, and open a requirement to read its comments."],
  ["Reviewers only need Word. The packet holds no app data beyond the requirements and sections."]),
 ("finalcheck", "Submission Check", "The report",
  "What is owed and what is not right yet, on one page: Deliverables first (every deliverable on the list and its file), then the whole effort's lines "
  "(the RFP's written rules, the response elements, the package folder), then each submission volume, its headings against our outline and its template first, on its Word file and, once there is one, the PDF you will upload, "
  "with Pass, Fail, Needs a person or Needs the PDF on every line.",
  "From the first Word draft on; at gold team and before every upload; again after any late change.",
  ["With no volume yet, press Add volumes... and pick the Word files you will submit (later: More > Add volumes...).",
   "Select a volume and Set the PDF... once you have the PDF you will upload; until then its PDF lines say Needs the PDF.",
   "Pages that do not count...: tick only what the RFP leaves out of the page limit (the cover, the TOC, the acronym "
   "list, resumes, dividers). Every page counts until you do.",
   "Press Check now. A section with nothing to fix is closed and says so, as of the last check; the others are open. A "
   "fail says where and what to do, and Needs a person asks what only a person can answer, such as where the proposal goes.",
   "Double-click a line to open the page where it is fixed (the last column names it); the Report tab goes back. A line of PDF against Word opens the PDF page beside the Word text. The line "
   "beside the counts says when the last check ran and which volume changed since. More > Export the report... writes Excel."],
  ["Markings checked: the proprietary legend on the cover and the page marking on every page (FAR 52.215-1(e)); the "
   "effort's own marking text when its Formatting sets one.",
   "Nothing is changed or ticked for you. Two pages hold a check in full and open from a line: Acronyms in the volumes, "
   "and Checks in detail (the PDF package, written rules, response elements, leftovers, cross-references, two drafts)."]),
 ("qa", "Submission Check", "Acronyms in the volumes",
  "The volumes you will submit, checked against the effort list, first use, banned words and page limits.",
  "Before each gate and before submission.",
  ["Press Add volumes... and choose the Word files, then Check the submission volumes.",
   "Fix what it finds in Word. Add missing to the effort list adds terms the list does not have.",
   "Double-click a first use row: every place the term appears, drawn. This place is the first use counts from the place "
   "you pick (not a heading or figure, say); entries in a table of contents never count.",
   "Export report (Excel)... records the check."],
  ["First use of an acronym belongs in running text, not in a figure or table."]),
 ("checks", "Submission Check", "Checks in detail",
  "The last checks before the proposal goes out: the final PDF package, cross-references and numbering in the drafts, "
  "and what changed between two versions of a draft.",
  "At gold team and in the last hours before upload; Compare two drafts whenever a reviewer asks what changed.",
  ["Final PDF package: choose the folder with the PDFs you will upload, check the page size, the largest file allowed, "
   "the words every file name must hold and the volumes and forms that must be there, then press Check the package. "
   "Each PDF shows its pages against the limit, page size, fonts not embedded, pages with no searchable text and size.",
   "Leftovers (3.57.0): tick the drafts (Add files... for others) and press Check for leftovers. It finds the setup's "
   "reference text and file properties, hidden text, white text on a light page, comments, tracked changes and "
   "placeholders; each row says why it matters. Drop a Word file on Quick tools and pick Check for leftovers for the same.",
   "Cross-references and numbering: tick the drafts and press Check the drafts. It finds figures and tables out of "
   "order or repeated, mentions with no caption, captions never mentioned, pictures and tables with no caption, and "
   "Word's \u201cError! Reference source not found.\u201d",
   "Compare two drafts: pick the earlier and later version (Other file... for one outside the Volumes folder), press "
   "Compare, then Export the redline... for the reviewers."],
  ["Nothing here changes a file. Each check exports a workbook (or the redline) for the record.",
   "Page limits often leave out the cover, contents and acronym list: a page count over the limit says to check that."]),
 ("qpstd", "Team", "Quick Parts",
  "Every Quick Part in the library, by your numbered categories, with its gallery, whether it follows the template's fonts, the "
  "pages it fills and Word's picture of it.",
  "When Quick Parts come in from a template; before page planning; when a Quick Part changes.",
  ["The same three panes as Formatting Standards: categories (your Quick Parts' own, 01 Front matter and so on), the items with "
   "their effort types, status, version, where each came from and the pages each fills, and the picture with every value.",
   "Category... moves the selected Quick Parts to another category; Pages... types the pages one fills.",
   "Draw with Word: Word on this PC inserts each Quick Part from its kept file, counts its pages and keeps a picture of it, in the "
   "background, one Word job at a time. The picture stays until the Quick Part changes. Without Word the app shows its card.",
   "Keep its own fonts (the value as_built): yes keeps the Quick Part exactly as built; otherwise it follows the template's fonts "
   "and sizes when a template is made."],
  ["Word is never started by itself: only Draw with Word starts it."]),
 ("layoutstd", "Templates", "Layout (in Page Layout)",
  "The pieces a template is assembled from: covers, title pages, back covers, headers and footers, sections and section designs, "
  "table looks, captions and the TOC.",
  "When a new cover or footer comes in; when a part's header or footer changes.",
  ["The same three panes as Formatting Standards. A cover, title page or back cover is drawn from its kept page; a header and "
   "footer on a page; a table look as a sample table; captions as sample captions; the TOC as entries.",
   "Draw with Word: Word draws covers, title pages, back covers, headers and footers and the TOC as they will print, and the "
   "picture is kept until the item changes."],
  ["Table looks (fills and borders by row role) are here. A table's design is a Quick Part; Word's own table styles are not used."]),
 ("profiles", "Templates", "Effort Profiles",
  "Each effort type's profiles (Technical Volume, Management Volume, Orals...), built by picking from the libraries: one part "
  "per decision, filled from Formatting Standards, Quick Parts and Layout, with the RFP's size limits checked as you pick.",
  "When you set up how a kind of effort's volumes look, before templates are made; again when the library changes.",
  ["Pick a profile under its effort type on the left. New profile... adds one; Copy... starts one from the selected profile; "
   "Rename... names it; Take out removes it from this effort type.",
   "Volumes: the volumes this profile makes, separated by semicolons. Each becomes a row on Templates.",
   "Parts: Change... offers the items tagged for this effort type (or every effort type, or not tagged yet); Show all lifts "
   "the filter. A newer version of a picked item waits until you press Use it.",
   "RFP limits: the smallest size the RFP allows for each kind of text. The check says met or under the limit against the "
   "size the profile gives that text."],
  ["A profile in several effort types keeps its own parts and limits in each.",
   "An effort's own changes stay in its Formatting, on top of its profile."]),
 ("templates", "Templates", "Templates",
  "The gallery of the templates you name (4.43.0), one card each. New template... opens the builder, which picks what goes in and "
  "changes no piece; a double-click opens it on a template. Export writes the .dotx and checks it. From profiles lists the Effort Profiles' own.",
  "After changing a profile or the libraries, and before an effort's volumes are started.",
  ["A card's right-click has Duplicate, Rename, Archive and Remove. The builder's sample pages are the app's drawing, labelled Approximate; Draw with Word shows the exported file's own pages, labelled Exact, and keeps them until a pick changes. Point at a part of a sample page to see which pick made it; a click picks another. On From profiles, Show narrows the list to one effort type.",
   "Make .dotx makes one template in the output folder's Templates folder, in a folder named for its effort type. Make all "
   "ready makes every template that nothing stops and that changed or was never made.",
   "Needs review: a newer library version waits on its profile, or the profile changed since the template was made. "
   "Blocked: a size is under the RFP's limit, or a value does not make a template; fix it on Effort Profiles.",
   "Open in Word opens the last one made; Open the folder shows them all."],
  ["Making templates is on for everyone (4.29.1).",
   "Each template's name counts up a version every time it is made again."]),
 ("rules", "Team", "Rules",
  "Every rule that shapes a document, in one list with two tabs: Writing (Chicago and our choices) and Look (Rule 1 to 13, "
  "the team's own, and the formatting values), for the Global Standards or the open effort.",
  "To see what each rule says, the value you can change, where it came from and how it is kept; to add a rule of your own.",
  ["Show: Standards and guardrails (five sections: Technical Editing, Style and Voice, Formatting, Graphics, Submission), or Reading the customer's documents. The standards bar picks the Global Standards or this effort.",
   "Pick a rule: the panel shows its value, an example, where it comes from in order, what a change reaches, how it is kept.",
   "Fixed rules have no switch; an effort sets one aside only where the customer asks. Our choice: Use this value.",
   "Change it opens the page that holds a production rule's values (Formatting, the Acronym List).",
   "Add the rule adds one of your own (a checklist item). Phrase rules: a piece holding the phrase gets that suggestion.",
   "Field recipes: Field by What It Does... lists fields in plain words (Page 3 of 12 for this volume); pick one, answer what it asks, and Add to Quick Parts writes the code for you. Your field codes are written and changed here too (name, where used, the code one field per line, the text "
   "between, the bookmark it needs and what it spans, the style it reads). The starters are yours to change or remove. "
   "This effort's own code... sets a different one for the open effort only. Read a template... lists a file's fields "
   "against the recipes; Make a recipe from it adds one. The Submission Check's Structure section checks every field against them."],
  ["Audit and Fix a Copy report each finding under its rule.",
   "Make templates follows Rules 4 to 8; its footers are Rule 7's table unless you build another."]),
 ("audit", "Team", "Audit",
  "Checks Word, Excel and PowerPoint files against every standard that applies to them and lists every finding: styles, "
  "fonts, tables, captions, the TOC, cross-references, pages, headers and footers, lists, terms, sheets, slides and "
  "graphics. Read only: nothing is changed and no copy is made, so it is safe on a file others have open on SharePoint.",
  "Before each color review and before production, on every volume; and any time someone asks whether a file meets the standard.",
  ["Press Select a Document... to add drafts from Documents. Each file uses its volume in Formatting, as Fix a Copy would.",
   "Press Audit. The results show what each area found, per file.",
   "Click a file to see its findings; pick an area to narrow them.",
   "Export findings... makes a workbook of every finding, for the editors."],
  ["Fix a Copy makes a dated copy with the fixes; Audit only reports."]),
 ("fixcopy", "Team", "Fix a Copy (Beta)",
  "Beta: still being proven on real documents, so check every copy it makes. Fixes a draft's formatting to the production standard in a dated copy. Your file is never changed: it is read once, "
  "and a file someone has open is not copied at all.",
  "Before each color review and for final production, on each volume.",
  ["The effort's type (set when you start it, or in Formatting) decides which volumes its drafts use.",
   "Check the output folder (Change... sets it; the default is Production Copies in the Stationkeeper data folder). "
   "Each effort's copies go in a folder with the effort's name inside it. Copies never go beside the original.",
   "Check every draft reads every listed draft against its own volume and lists what each breaks, by area (what "
   "Format Check used to do); double-click one to see its fixes. Export findings... makes a workbook of every finding.",
   "Pick a draft from the Volumes folder, or Add a file.... Its volume name comes from the Deliverables board when the "
   "draft is a deliverable's file; otherwise type it. The solicitation comes from the effort's basics. Headers and "
   "footers are built only when both are set. Volume: the draft's own (kept on the Deliverables board for a "
   "deliverable), or the effort's. Press Check; each area shows what it found, each style that differs from the style "
   "library property by property.",
   "What to fix: every fix is listed under its area with what it found; untick any you do not want. Expand a fix to "
   "see each finding and where it is.",
   "Tables: pick a table to see every row's role. Rows in bold wait for your answer; one answer covers every row "
   "like it. Select rows and press C, H, 2, S, B, U, T, N or K to set their role; change the table type if needed.",
   "A table question: choose the role; Make it a rule saves it (for the draft's volume, or this effort only) so rows "
   "like these never ask again.",
   "Excel and PowerPoint: a workbook or a deck in the Volumes folder is listed too (Add a file... takes one from "
   "anywhere). Check reads it against the volume's Excel and PowerPoint values and lists what differs, sheet by sheet "
   "or slide by slide. These files are read only: fix what Check finds in Excel or PowerPoint, then Check again.",
   "Decisions: say whether a list restarts or continues, and point broken cross-references at a target.",
   "Leave Update fields in Word on so page numbers, caption numbers, the TOC and the lists of tables and figures "
   "renumber, then press Make the fixed copy.",
   "The result shows found before and left after by area, every fix that ran (or was refused, leaving the copy as it "
   "was before it), and that the original is unchanged. Open the copy, or the report beside it."],
  ["The copy is named <name> - COPY - Stationkeeper <date time> and carries a Stationkeeper copy property "
   "(File > Info > Properties).",
   "A file in a OneDrive or SharePoint folder: people editing it online can't be seen from here, so the copy is the "
   "version synced to this PC. Fix it when the writers are done.",
   "Each fix is one guarded change that may touch only what it declares; anything else is refused.",
   "Fix a Copy is a Preview tool: off for the team until the proposal manager turns it on. Making a template is on for everyone."]),
 ("refs", "Team", "Words and Terms",
  "Every word and term that all efforts share, on one page: the lists at the left, and the one you pick in a table at the right.",
  "When a word or a term should count in every effort and tool from then on.",
  ["How We Write It: Banned Phrases (Banned is always fixed, Avoid is checked by a person), the Wall of Truth (Terms or Facts) and Custom Dictionaries for Word.",
   "Acronyms: the Acronym Database, the Exclusion Lists and Ordinary Words. Reading Pictures: Misread Text Fixes.",
   "Every list works the same way: Search, Add, Remove. Click a cell to change it; it is saved at once. Undo takes back the last change made here.",
   "Open in Excel opens the file the list is kept in. While Excel has it open, the list can be read here but not changed.",
   "More holds what only one list has: Load a Database... and Units... for the Acronym Database; New, Import a .dic... and Export for Word... for a dictionary."],
  ["An effort's own wall, exclusions and note topics stay in the effort. The top bar says when a newer Global version is ready."]),
 ("postsub", "Submission Check", "Checklist",
  "What the team does after the proposal goes in: owners, due dates and done.",
  "The proposal is submitted.",
  ["Press Mark submitted... The checklist appears.",
   "Give each item an owner and a due date. + Item adds one.",
   "Save as default... keeps this checklist for new efforts."],
  ["Export to Excel... shares the checklist."]),
 ("keywords", "Submission Check", "Keywords",
  "The effort's keywords for SharePoint: what the customer asked for and what you proposed, with reasons, to file the "
  "submitted proposal.",
  "After submission, when the proposal is filed.",
  ["Press Suggest keywords. Each suggestion says why.",
   "Add selected keeps them; Not a keyword drops one.",
   "Export for SharePoint... makes the list to tag the submitted proposal."],
  []),
 ("exportall", "Overview", "Export All",
  "Every feature's outputs in one dated folder.",
  "At a gate, at submission, or to hand the effort's outputs to someone.",
  ["Press Export all... and choose where the dated folder goes."],
  ["Every export is dated and kept in the effort's folder. Nothing is overwritten."]),
 ("settings", "Settings", "Settings",
  "This PC's settings in sections: Appearance, General, Efforts, People, Document types, Shred and responses, Global data "
  "and training, Updates and help.",
  "Setting up the app, joining a team, or installing an update.",
  ["General > Global efforts folder: with one, backups and packages go there; with none, everything stays on this PC.",
   "Efforts > Folders and file names: the folders a new effort gets (eleven numbered ones unless you set your own).",
   "Document types: each type's initial is its short name (RFP, Sec L); Add a type... is the first line of every type box.",
   "Our data (3.22.0): Export our data... writes the team's foundational data (acronyms, dictionaries, phrases, "
   "standards, the template library, Global lists) to one file; Import our data... brings it in on another PC, add-only, "
   "with Undo. Nothing about one effort goes in it, and it never goes on GitHub.",
   "Custom dictionaries keeps the Global words for Word: + Dictionary..., type words or Import a .dic..., Add the "
   "effort's acronyms, then Export for Word... and add the file in Word (File > Options > Proofing > Custom Dictionaries).",
   "Appearance > Colors: Station navy, Slate and teal, or My colors (an accent, a menu and a page color as hex values). A line says what would be hard to read; Reset goes back. Branding shows the built-in logos.",
   "Install a Global defaults file... takes the Global stages, document types, folders and author list in one step.",
   "In Updates, Install update pack... installs a new version from its .skupdate file. Roll back the update goes back one step.",
   "Help and support opens this Guide, the shortcuts, what's new, Walk notes, and the support file.",
   "Note this (Ctrl+Shift+F on any page, once Help and support has it turned on): a small box opens where you are working. While it is open, click a control to point the note at it (the control is not pressed). Ctrl+Enter keeps the line as a thread, one note about several places: a strip stays at the foot of the window with Add this place and Close thread. "
   "Type one line about the app and press Enter; the box goes and you are back where you were. A kind can be picked "
   "beside the line or left as it is. Stationkeeper adds the page, the page you came from, the kind of thing selected "
   "and your last actions, never document words. Walk notes... (or Ctrl+Shift+I) lists the notes: a note that holds a word from the effort or your lists is marked Held until you reword it. Export Walk notes... shows the whole text, "
   "then saves it as a text file to give whoever maintains Stationkeeper."],
  ["SCIF-ready keeps no logs, no training data and no bug reports, and cannot be switched back.",
   "Your data folder can move: Move the data folder..."]),
 ("prodstd", "Advanced", "Formatting",
  "Every rule Fix a Copy uses and every template is made from, in layers: the Global Standards, effort types, volumes, and this effort.",
  "Once to set the team's rules; for each volume; at the start of each effort to bring in the RFP's.",
  ["Editing (3.25.0): two boxes, Effort type and Volume. Any and Any is the Global Standards; a volume alone is that volume "
   "everywhere; an effort type alone is every volume in it; both is that volume in that effort type. This effort only "
   "edits the open effort's values. A value set at that layer shows in bold with what it was; Reset takes it back. "
   "With an effort open, Formatting in the menu shows what the customer requires beside what the effort uses, and its Every "
   "setting opens this editor on that effort (an amber band). Every Setting on a Global set's Formatting opens it on that set.",
   "Document sections (Document parts before 3.45.0): Cover, Front matter, Response, Appendices and Back cover. Each section "
   "shows what applies to it: where it starts and how its pages are numbered, its header and footer, its page, TOC or captions, "
   "and what every section shares. Page setup and contents: the page setup the section follows, and what it starts with, in "
   "order (+ Element..., + Quick Part..., + Placeholder...); Make templates puts them at its start. Each section has a drawn "
   "preview, Open a sample in Word, Save this section as a design (Standards > Parts) and Use a saved design.",
   "Sections in order: the page scheme, your own sections among them (add a row: a key, a name, the style it starts at). Its "
   "card A section's page setup and contents does the same for any section, and builds its header or footer as a table.",
   "Library beside a section's contents (3.48.0): response elements, this standard's Quick Parts and the template library's "
   "Quick Parts. Drag one onto the section where it should sit (or double-click to add it at the end); a template library "
   "Quick Part comes into this standard as it lands. Drag the contents to reorder them.",
   "Cover, title page and Back cover (3.40.0): each page says its kind: a flow page (paragraphs), a table page, or a placed page "
   "(a background with text placed on it). Edit in Word opens a dated copy; what you save is kept as a new version and the page "
   "before it stays. On a PC with Word the preview is Word's own picture of the page; otherwise it is the app's sketch.",
   "Cover and Back cover > Edit the layout... (3.27.0; placed pages, 3.40.0): drag a picture, text box or table, or type its place and size "
   "in inches; set which field each line of text shows (its style becomes the field's cover style). Save keeps a new copy.",
   "The menu across the top goes by layer (3.45.0): Template profile; Building blocks (base fonts and sizes, styles, font "
   "rules, allowed styles, heading numbering, lists, page setups); Components (Quick Parts, table types, row looks, how rows "
   "are recognized, captions, headers and footers, table of contents, fields); Document sections (each section, and Sections "
   "in order); Checks (words to avoid and fix, graphics, Excel and PowerPoint); Library (the template library).",
   "Template library... shows the shelves; Use in this standard puts an item into what you are editing, and New style... "
   "adds your own (hidden text ones too).",
   "Allowed styles: tick Only the ticked styles are allowed, then tick the styles from this standard's and the library's; "
   "sort by any column (type, group, use case, where it came from) or show one kind. Off: any style is allowed.",
   "Headers and footers: Word's way puts the left, center and right text on tab stops. Type column widths in inches "
   "(2, 2.5, 2) to build a header or footer as a one-row table instead, with no borders, a line under or a grid. Use a "
   "Quick Part as a header or footer... takes one of this standard's Quick Parts as a section's header or footer, kept as built.",
   "Import from a file... opens a browser of the file by layer: tick items in any group (New, Same as the library, Differs, "
   "with what differs) and press Take the ticked. Each Word section of the file can be kept as a section.",
   "Library > Template library: the shelves as a page, with a Layer filter, a search, Pictures, and where each item is used.",
   "Build a header or footer as a table... (here or on a Document sections section): columns at inch widths, lines of words and "
   "fields with their alignment, size and bold, and a logo. Use Rule 7's footer puts the A number, the marking and the "
   "team's line, and the page number. Save as a Quick Part... keeps it in the standard's Quick Parts for every template. "
   "Insert a field lists the fields by name and puts one in the line chosen. The team's line comes from Base fonts and "
   "sizes (The team's line in the footer), or per effort from its Formatting.",
   "What Check reports: each section that has checks (Captions, Table of contents, Headers and footers, Page sizes and "
   "margins) lists them at the bottom. Check reads them; nothing is changed.",
   "Quick Parts: Add from a template or document... lists the Quick Parts every template from this standard carries, "
   "each in the Word menu it has on the Quick Parts page. Their fonts and sizes follow this standard's styles "
   "(3.48.0): typed fonts and sizes inside them come off when a template is made, symbol fonts aside. Tick Keep its own "
   "fonts for a Quick Part that must stay exactly as built.",
   "Fields (called Fill-ins before 3.25.0): field codes for a value typed once that shows everywhere: a cover style read "
   "by STYLEREF, or a document property (DOCPROPERTY). Use one in a header or footer as {key}.",
   "Heading numbering and lists: the number shows as it will look (1.1.1, Section A); type it the same way.",
   "The Preview beside each section draws what its values make and lists every value this layer changes in the section.",
   "Make templates... (3.25.0): choose what you are editing, every volume of an effort type, or this effort's volumes with "
   "the setup written on each (each volume can continue the page and chapter numbers of the one before, suggested from "
   "its draft). Each template is listed and shown in full (styles, pages and margins, pagination by part, "
   "headers and footers, numbering, tables, captions, TOC, covers, Quick Parts, fields, theme and fonts, and what to fix "
   "first) before Make writes any file. Each one is named and versioned, with a validation report beside it and, with "
   "Word on the PC, Word's own check.",
   "Effort types: + Effort type... adds one (RFP response, page-limited RFP response, RFI response, white paper and "
   "program deliverables are there to start); Effort types... renames, orders and takes them out. You pick one each time "
   "you start an effort. A volume's Deliverables this volume fits: words in a deliverable's name (cost, price) that pick it.",
   "This effort: choose its volume, then Fill from the RFP's formatting rules lays the RFP's fonts, margins and page size "
   "over it for this effort only. Press Save."],
  ["Blank means not set: a rule nobody sets is not checked and not written."]),
 ("safe", "Keeping work safe", "Backups and packages", "Two ways your work is kept: automatic backups and effort packages.",
  "Always on. Use them when you hand off an effort or need to recover.",
  ["Backups run on their own. Effort Backup, at the foot of the menu, shows where they go and changes the folder.",
   "Save effort package... (Effort Settings) makes one file with the whole effort."],
  ["After a crash, Stationkeeper reopens where you were.", "Put back an earlier copy... (Effort Backup) brings back a backup."]),
 ("keys", "Keeping work safe", "Keyboard shortcuts", "The keys that save the most time.",
  "Any time.",
  [], []),
]

from .guidestudio import STUDIO, FORMATSTD, APPLYWORD, CHECKS369, VERIFY, DESIGNS, STYLES, TEAM, PATH, TEAMLIB, REDLINE, MARKUPS, GRAPHICS, CUSTOMER, NOTES, CALENDAR, TASKS, GLOBALSTD, AUTHORS, STYLESHEET, READABILITY, TRAINING, GRAPHICSREVIEW      # 3.66.0: kept apart so this file stays under 800 lines
TOPICS[next(i for i, t in enumerate(TOPICS) if t[0] == "qpstd"):0] = [STUDIO, FORMATSTD, STYLES, VERIFY, DESIGNS, TEAM, TEAMLIB, PATH, REDLINE, MARKUPS, GRAPHICS, CUSTOMER, NOTES, CALENDAR, TASKS, GLOBALSTD, AUTHORS, STYLESHEET, READABILITY, TRAINING, GRAPHICSREVIEW]     # 3.84.0: Verify; 3.96.0: Team, the path
TOPICS.insert(next(i for i, t in enumerate(TOPICS) if t[0] == "fixcopy") + 1, APPLYWORD)   # 3.67.0
for _k, _line in CHECKS369:                     # 3.69.0: Formatting' sections in their new homes
    for _t in TOPICS:
        if _t[0] == _k and isinstance(_t[5], list):
            _t[5].append(_line)
# 3.75.0, 4.20.1: the Guide reads in the menu's order (the six steps; a tab's page after its menu item)
_ORDER = ("path tools shredacc training sort acrtool firstuse fulltext audit applyword fixcopy home custinfo calendar tasks meetings record exportall library read compare "
          "datacalls graphics assign verify requirements evalcrit custqa matrix crosswalk prove impact outline setups effortfmt storyboards authors "
          "acronyms acrlist lists techedit stylesheet readability truth rules graphicsreview drafts markups reviews redline rcheck "
          "deliverables finalcheck qa checks postsub keywords styles prodstd formatstd layoutstd designs qpstd studio templates profiles tplsets refs "
          "team activity backup settings efforts mywork safe keys").split()     # 4.60.0: the menu's order; 4.175.0: the standards' order; MP1: the pillars, then Drafts, Redlining, Submit
_pos, _last = {}, -1.0
for _n, _t in enumerate(TOPICS):
    _last = float(_ORDER.index(_t[0])) if _t[0] in _ORDER else _last + 0.001
    _pos[id(_t)] = _last
TOPICS.sort(key=lambda t: _pos[id(t)])
