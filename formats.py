"""Every file Stationkeeper saves, and the format number it writes (3.38.1). One place to look before changing a saved
file: a change that is not purely additive (a key renamed, removed, or its meaning changed) raises the format number
here and in the writer, adds the step that reads the old format, and adds a golden set (tools/make_golden.py) so every
later version is tested to open it. tests/test_formats.py checks each writer still writes the number listed.

Readers take missing keys from defaults, so adding a key needs no new number. A reader that meets a newer number than
it knows keeps what it can and says so; it never drops data."""

# file kind: (where it is written, the key holding the number, the number)
FORMATS = {
    "production standards": ("prodrules.save -> production_standards.json", "version", 3),
    "rules": ("rulebook.save -> rules.json", "format", 1),
    "template library": ("templatelib.Library.save -> template_library/index.json", "format", 1),
    "author list": ("authorlist -> author_list.json", "format", 1),
    "effort package": ("effortpkg.save -> manifest.json in the .skpkg", "format", 1),
    "team pack": ("teampack.make -> pack.json in the .skteam", "format", "sk-team-1"),
    "Stationkeeper Data file": ("teamdata.export -> manifest.json in the .skdata", "format", "sk-data-1"),
    "update pack": ("updatepack -> update.json in the .skupdate", "format", 1),
    "effort record": ("effortrec.Record.save -> record.json", "v", 1),
    "effort acronym list": ("effort.EffortList.save -> the workbook's About sheet", "Format", 5),   # 5 in 4.211.1 (UO-B): the status Written out; a format 4 list reads as it is.   # 3.76.0 (3): In the list or Not a term; no approval. 4 in 4.183.0 (ER3): the same sheets, kept as the app's copy (effort_list.xlsx in the effort's working folder) once the effort is opened; a Format 3 workbook beside the effort's folders is read as it is and carried over once (effort.retire); people type the Acronyms tab of the effort's workbook
    "effort marker": ("effortrelink.write_marker -> Open this effort.skeffort in the effort's folder", "format", 1),   # 3.68.0
    "named layouts": ("pagelayouts.save -> layouts_named.json", "format", 1),   # 4.42.0: page layouts and numbering a template picks
    "outline layouts": ("outlinelayouts.save -> outline_layouts.json", "format", 1),   # 3.73.0
    "button use": ("skqt.usage.save -> button_use.json", "format", 1),   # 3.74.0: on this PC only
    "training samples": ("efftrain.add -> training_samples.json in the effort's working folder", "format", 1),   # 3.76.0
    "picture readings": ("picreadings.flush -> picture_readings.json in the effort's working folder", "format", 1),   # 3.80.0
    "picture text": ("pictext.flush -> picture_text.json in the effort's working folder", "format", 1),   # 4.119.0
    "acronym checks": ("acrchecks.add -> acronym_checks.json in the effort's working folder", "format", 2),   # 4.123.0 (AC3); 2 in 4.178.0 (DC2): one reading per version of a draft on Documents (doc, version); a format 1 file is tied to its versions when first read (acrreadings.upgrade)
    "acronym flags": ("acrflags.add -> acronym_flags.json in the effort's working folder", "format", 1),   # 4.137.0 (FL1)
    "program document": ("programdocs.open_session -> program_documents/<document>/document.json in a program's working folder", "format", 1),   # 4.295.0 (PB-B): the name the document's finds and list were last kept under; beside it, its own session.json, list, choices and flags
    "program not terms": ("programdocs.note -> program_documents/not_terms.json in a program's working folder", "format", 1),   # 4.295.0 (PB-B): Not a term for every document of the program, with the documents that said so
    "acronym skips": ("acrskip.add -> acronym_skips.json in the Stationkeeper Data folder (this PC)", "format", 3),   # 4.139.0 (SK1); 2 in 4.168.2 (LO2): each entry has its forms, and a term and the term with a final period are one entry (a format 1 file is read by acrskip.load); 3 in 4.188.0 (EL1): Part of a word rules only, the whole-term entries of a format 1 or 2 file moved once to Exclusion Lists.xlsx (acrskip.load), the file as it was kept as acronym_skips.before-4.188.0.json
    "exclusion lists workbook": ("exclusionlists.add -> Exclusion Lists.xlsx in the Global Standards folder; the Read me tab", "Format", 2),   # 4.188.0 (EL1): tabs Acronyms, Abbreviations, Units and Terminology; 2 in 4.280.0 (OM1): the Only as one meaning tab (made with its first row; a format 1 file has none and reads as it did)
    "global wall of truth workbook": ("teamsheet.add -> Global Wall of Truth.xlsx in the Global Standards folder; the Read me tab", "Format", 2),   # 4.248.0: one tab, Terms (Write it as, Never write, Kind, Note, Added from, Added); 2 in 4.260.0 (WT4): the Facts tab (What, Kind, Write it as, Beside these words, Never write, Source, Notes, Confirmed, Added from), a format 1 workbook given it when next written (teamsheet._upgrade) and read with no facts until then
    "ordinary words workbook": ("exclusionlists.add(TERMINOLOGY) -> Ordinary Words.xlsx beside Exclusion Lists.xlsx; the Read me tab", "Format", 1),   # 4.233.0 (OW1): one tab, Ordinary Words; the Terminology tab of Exclusion Lists.xlsx moved there once (carry_ordinary)
    "exclusion carried": ("exclusionlists.carry_database -> Exclusion Lists carried.json beside Exclusion Lists.xlsx", "format", 1),   # 4.188.0 (EL1): the database's Exclude terms carried once to Terminology, known to every PC that shares the folder
    "acronym databases": ("acrdbs._save -> acronym_databases.json in the Stationkeeper Data folder (this PC)", "format", 1),   # 4.252.0 (AM2): The Acronym Database ticked or not, and the databases added (read where they are), each ticked
    "acronym not terms": ("notterms.note -> acronym_not_terms.json in the Stationkeeper Data folder (this PC)", "format", 1),   # 4.167.0 (LR4)
    "work record": ("workrecord.Record -> work_record.json in the effort's working folder", "format", 1),   # 4.298.0 (BD-A): Copy Review's answers by their words, and each job's lines and counts by document and draft
    "verify": ("verifystate.Store.save -> verify.json in the effort's working folder", "format", 1),   # 3.84.0
    "verify menu": ("verifyroles.save_team -> verify_menu.json in the config folder", "format", 1),   # 3.84.0
    "scan readings": ("ocrpdf.save_readings -> <page copy>.readings.json beside the copy", "format", 1),   # 3.84.0
    "section designs": ("sectiondesigns -> section_designs/index.json in the config folder", "format", 1),   # 3.87.0
    "piece types": ("shredtypes.save -> piece_types.json in the config folder", "format", 1),   # 4.1.0
    "resume headings": ("resumeheads.save -> resume_headings.json in the config folder", "format", 1),   # 4.369.0 (RP-1): the headings a resume should have, one list for every effort
    "resume check": ("resumecheck.Store.save -> resume_check.json in the effort's working folder", "format", 1),   # 4.369.0 (RP-1): the resumes listed, the words under each heading as last read, and the answer on each
    "note topics": ("notetopics -> note_topics.json in the config folder", "format", 1),   # 4.330.0 (NT-1): the Global topics a note can have
    "Company Standards workbook": ("standardsbook.write -> Company Standards.xlsx in the team library, and an effort's "
                                   "Effort Standards.xlsx; the Read me sheet", "Format", 5),   # 4.7.0; 2 in 4.10.0: an effort's
    # workbook has a Volume column (a Format 1 workbook has none: every row is every volume) and the team's has the Theme
    # and Suggestion rules sheets (a Format 1 workbook has neither: nothing to read). 3 in 4.58.0: the plain column
    # names and Word's words (bookwrite); a Format 2 workbook is read by bookshape and copied once before it is written.
    # 4 in 4.59.0: the Read me tab says what it is and holds the format; the About tab goes (bookreadme). 5 in 4.109.0
    # (FS3): a style's 18 more values, Tab stops and borders in the forms agreed with the macros on 2026-12-03, Type in
    # Word's words (stylecells); a Format 4 workbook is read as before (bookshape), and a copy before 4.109.0 refuses a 5
    "team library state": ("teamlib -> team_library_state.json in the config folder", "format", 1),   # 4.7.0
    "home folders": ("homefolders -> home.json in the data folder", "format", 1),   # 4.184.0 (ER4): where Efforts and Global Standards are
    "own document types": ("owntypes._save -> own_types.json in the config folder", "format", 1),   # 4.337.0 (AD-1): the person's own labels, one list for efforts and one for programs
    "matrix base": ("matrixlive.keep_base -> matrix_base.json in the effort's app data folder", "format", 1),   # 4.185.0 (ER5): the matrix workbook's cells as last read or written
    "outside matrix columns": ("outsidematrix.remember -> outside_matrix.json in the config folder", "format", 1),   # 4.366.0 (OX-1): on this PC only, what each column of a matrix made outside the app was read as, by its headings
    "matrix answers": ("overanswers.Answers -> matrix_answers.json in the effort's working folder", "format", 1),   # 4.370.0 (MO-1): a row covers a requirement or not, and what goes in the new version, by a fingerprint of the words
    "suggestion scores": ("teamlib.sync_scores -> suggestion_scores.json in the config folder and Lists, Suggestion "
                          "scores, <PC>.json in the team library", "format", 1),   # 4.10.0
    "redline copy": ("redlinecopy.build -> <copy>.skredline.json beside the Word copy in the Redlines folder", "format", 1),   # 4.8.0
    "effort redlines workbook": ("redlinesbook.write -> <effort> Effort Redlines.xlsx in the effort's folder; the Read me tab", "Format", 1),   # 4.354.0 (RL-A): one row for each redline or comment, the hidden ID saying where its words are
    "redlines waiting": ("redlinework.Keeper -> redlines_waiting.json in the effort's working folder", "format", 1),   # 4.354.0 (RL-A): changes made while the workbook was open in Excel, written and removed when it is free
    "effort data": ("effortdata.publish -> Stationkeeper Data\\manifest.json in the effort's folder (Stationkeeper Macros reads it)",
                    "schema_version", "1.0"),   # 4.9.0: contract stationkeeper.effort-data
    "team roles": ("roleaccess._save -> Stationkeeper roles.json in the Global Standards folder", "format", 1),   # 4.283.0 (PR-A): each role's changes from the version's tools (add, drop) and the roles the team added
    "roles lock": ("rolelock.set_lock -> Stationkeeper roles lock.json in the Global Standards folder", "format", 1),   # 4.284.0 (PR-B): the admins' names and a salted PBKDF2 of the password, never the password
    "global standards": ("globalstd.take -> global_standards.json in the config folder", "format", 1),   # 4.30.0: the version this PC is on
    "global standards version": ("globalfolder.update -> vNNNN\\manifest.json and current.json in the Global Standards folder", "format", 2),   # 4.31.0; 4.34.0: 2, each file once in files\\ (a version of format 1 is still read)
    "first use answers": ("firstusefix.write_shared -> Stationkeeper Data\\first_use_fixes.json in the effort's folder (Stationkeeper Macros reads it)",
                          "format", 2),   # 4.155.0 (FU1) 1: the fixes answered Fix; 2 in 4.197.0 (FU4): every finding with its key, answer and time (a format 1 file is read by firstusefix._read). The Word form writes first_use_word.json beside it (format 1, read by firstusefix.merge_word)
    "choices made on purpose": ("onpurpose.write_shared -> Stationkeeper Data\\on_purpose.json in the effort's folder (Stationkeeper Macros and the Overview board read it)",
                                "format", 1),   # 4.315.0 (BD-E): by volume, the draft, the choices it still has with their place and comment, and how many it undid are left to answer
    "cross-reference fixes": ("xrefreview.write_fixes -> Stationkeeper Data\\xref_fixes.json in the effort's folder, or beside the draft "
                              "with no effort (Stationkeeper Macros' Apply Cross-reference Fixes reads it)", "format", 1),   # 4.253.0 (XR3): by draft, the accepted fixes: update, relink or link, each with its sentence, old bookmark and target; range since 4.345.0, with its parts
    "technical edit for Word": ("techword.write_open -> Stationkeeper Data\\tech_edit_open.json in the effort's folder (Stationkeeper Macros' Technical Edit "
                                "window reads it)", "format", 1),   # 4.341.0 (TW-3): by draft, Copy Review's open findings no macro fixes. Word writes tech_edit_word.json beside it (format 1, read by techword.word_of): counts by rule, no words of the document
    "names kept as right in Word": ("Stationkeeper Macros, This Is Right on a person's name -> Stationkeeper Data\\names_right_word.json in the effort's folder "
                                    "(techsheet.take_in_names reads it)", "format", 1),   # 4.382.0 (NC-1): each name as written, the document and when; the effort's rules.json has the people and the names kept as right
    "Quick Parts for Word": ("effortdata.publish (partdata.build) -> Stationkeeper Data\\designs\\designs.json in the effort's folder (Stationkeeper Macros' Quick Parts, "
                             "Fix This Table, Update Field Codes and Insert Field Code read it)", "schema_version", "1.0"),   # 4.344.0 (QP-4), its fields by what they do and what the last filed drafts' cross-references point to since 4.347.0, our outline's headings since 4.353.0: the effort's template names, Quick Parts, table designs, caption and page number rules. Word writes parts_word.json beside the manifest (format 1, read by partcapture.take)
    "effort standards": ("effortset.start -> effort_standards\\set.json in the effort's working folder", "format", 2),   # 2 in 4.332.0 (TS-1): the Global set it starts from, and which value came from where (a format 1 file reads as it is; globalsets.adopt names its set); 4.32.0: the effort's own set
    "template sets": ("globalsets._save -> template_sets.json in the config folder", "format", 1),   # 4.332.0 (TS-1): the Global sets by name; each but the first has its files in template_sets\<id>
    "datum values": ("datumvalues.keep -> datum_values.json in the config folder", "format", 1),   # 4.48.0: the values the code carried, kept in the Global version
    "global standards notice": ("globalfile.take -> global_notice.json in the config folder", "format", 1),   # 4.33.0: what a version changed on this PC
    "effort record workbook": ("effortbookfile.write -> <effort>_Effort_Record.xlsx beside the effort's list; the Read me tab", "Format", 3),   # 3 in 4.330.0 (NT-1): the Notes tab has Name, Topics and Sent To (a format 2 workbook has none of them and reads as it is); 4.177.0 (ER1): the Effort and Calendar tabs; 2 in 4.320.0 (QA-1): the Customer Q&A tab's Status takes Not Sending (a format 1 workbook reads as it is and is written again as 2)
    "effort record base": ("effortbook._keep_base -> effort_record_base.json in the effort's working folder", "format", 1),   # 4.177.0 (ER1): the effort as the app and the workbook last agreed
    "review file": ("grstore.Store.save -> efforts\\<id>\\review.json in Graphics Review's folder (one effort)", "format", 4),   # 4 in 4.323.0 (GV-1): each version has an id (an older file's are made from who uploaded it and when, grjoin.upgrade), a thread's answers on later versions (Fixed or Not Fixed), a comment's version when it was written on a later one, a color somebody picked, how wide a picture is printed; 4.285.0 (GI-A): inside Stationkeeper the same files sit in the effort's working folder, graphics_review\\ (no new number: the same format); 3 (Scribble): a freehand mark, its geometry its points x1, y1, x2, y2, ...; 2 GR1: pictures, versions, marks with threads, decisions per person; 1 was GR1's first .skreview (skreviewfile), read by grstore.import_skreview
    "review settings": ("grstore.Store._save_settings -> settings.json in Graphics Review's folder (this PC)", "format", 2),   # GR1: my name, the efforts, the one open, the roles
    "review window": ("skqt.winfit.review_save -> window.json in Graphics Review's folder (this PC)", "format", 1),   # 4.205.0 (WS1, WS2): its Size and its window as it was closed
    "review here": ("grhere.Here._change -> review_here.json in Graphics Review's folder, or the config folder inside Stationkeeper (this PC)", "format", 1),   # 4.360.0 (item 286): the folder Send Review saves to, by effort, and each person's pictures still to look at
    "review pack": ("grstore.Store.export_pack -> pack.json in the .skrpack (Graphics Review)", "format", 3),   # 3 in 4.323.0 (GV-1): a review of format 4; 2 (Scribble): may carry Scribble marks; 1 GR1: one effort's review and its pictures by fingerprint
    "effort documents": ("docversions.Library.save -> documents\\index.json in the effort's working folder", "v", 5),   # 5 in 4.377.0 (CD-1): "made_from" on our copy of a customer's file (ourcopy.link: the document, the version and its bytes); a 4 has no copies and reads as it is.   # 2 from 2.83.0; 3 in 4.193.0 (DV2): a draft's volume "*whole" is the whole response (draftof.WHOLE); a 2's "" volume reads as before, never asked. 4 in DF1: a folder gives a type only by folder_types (or as the customer's folder), with folder_colors beside it; a 3's Drafts, To redline, Forms and files to submit and Reference are written into folder_types when read (docversions.Library.load)
    "folder plan": ("folderplan.save -> folder_plan.json in the config folder", "format", 2),   # 2.95.0 (no number: 1); 2 in DF1: each folder of the tree has a type and a color ("" for none); a 1's customer folder gives Customer document, the rest none
    "re-shred queue": ("reshred.Queue.save -> changes/reshred.json in the effort's working folder", "format", 1),   # 4.1.0
}


def number(kind):
    return FORMATS[kind][2]
