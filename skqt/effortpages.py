"""The effort's own pages beside the Overview (4.27.1): Tasks and Calendar, menu entries under the Dashboard, and
Activity, a tab of it. 4.28.2: the templates you name, and Team defaults on the Team page. Made here so the window's
module stays inside its size limit."""


def install(w):
    """Called once while the window is built, before its pages go on the stack."""
    from .activitypage import ActivityPage
    from .calendarpage import CalendarPage
    from .taskspage import TasksPage
    w.tasks_page, w.calendar_page, w.activity_page = TasksPage(w), CalendarPage(w), ActivityPage(w)
    w.pages.update({"tasks": w.tasks_page, "calendar": w.calendar_page, "activity": w.activity_page})
    from .backuppage import BackupPage                     # 4.61.0: Effort Backup, at the foot of the menu
    w.backup_page = BackupPage(w); w.pages["backup"] = w.backup_page
    w.assignto_page = w.matrix_page.grid                   # 4.115.0 (M1): Assign is the Matrix page's By requirement grid;
                                                           # Check is its count line (no tabs; checkview.py is gone)
    from .custinfopage import CustInfoPage                 # 4.75.0: Customer information, a tab of the Overview
    w.custinfo_page = CustInfoPage(w); w.pages["custinfo"] = w.custinfo_page
    from .authorspage import AuthorsPage                   # 4.99.0 (98): who has what out, back and late
    w.authors_page = AuthorsPage(w); w.pages["authors"] = w.authors_page
    from .notespage import NotesPage                       # 4.330.0 (NT-1): every note of the effort, the last tab
    w.notes_page = NotesPage(w); w.pages["notes"] = w.notes_page
    from .namedtplpage import NamedTemplatesPage           # 4.363.0 (B2): one page of templates, reached from Template Sets
    w.named_page = w.pages["templates"] = NamedTemplatesPage(w)
    from .teamview import TeamCard                         # 4.28.2 (answer 12): Team defaults is on the Team page, not in Settings
    w.team_page.team_card = TeamCard(w); w.team_page.layout().insertWidget(w.team_page.layout().count() - 1, w.team_page.team_card)
    from .stylesheetpage import StyleSheetPage             # 4.229.0 (TE1): Technical Editing's Style sheet and Readability
    from .readabilitypage import ReadabilityPage
    w.stylesheet_page, w.readability_page = StyleSheetPage(w), ReadabilityPage(w)
    w.pages.update({"stylesheet": w.stylesheet_page, "readability": w.readability_page})
    from .resumepage import ResumePage                     # 4.369.0 (RP-1): the effort's resumes, a tab of Drafts
    w.resume_page = w.pages["resumes"] = ResumePage(w)
    return w.pages
