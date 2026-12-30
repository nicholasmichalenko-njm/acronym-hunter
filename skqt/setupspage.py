"""Setup (3.56.0, claude/stationkeeper-setup-decisions-2026-11-04.md): the starting draft each author writes in, made from
a structure, layers and a template, and made again whenever one of them changes. A structure is the least it needs:
headings typed, from a Word outline or from an RFP's headings, before or without a Review. Each section: its lead and
contributors, due date, pages, Management guidance, references for authors and notes (3.83.0, the shared section
panel), and what it will print. Layers say what fills the sections. Make the setup writes it on each volume's template
(Production > Templates); Plain setup writes it with no template; Changes for authors writes one Word file per person
with what changed in their sections. Rules only (setupmake, setupdoc); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QFileDialog, QFormLayout, QHBoxLayout, QLineEdit, QPlainTextEdit, QSizePolicy, QVBoxLayout, QWidget

import diag
import pagebudget as PB
import setupmake as SM
from . import design as D
from .adaptive import FlowLayout
from counted import s as _pl


class SetupsPage(QWidget):
    """3.74.0 (decision 12, and the eight rules of claude/stationkeeper-simplify-decisions-2026-11-06.md): one page. The
    command bar (Make the setup, Bring in an outline..., Choose the Word template..., Add elements..., + Volume; More; Export), a
    line saying the template and what fills each section, then the sections: the Structure Builder's tree, its
    right-click menu and keys, its placing, and the selected section's lead, contributors, due date, pages and PM
    direction. With no sections yet, one card: drop a file, bring one in, or type them."""

    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.cur = None
        self.setAcceptDrops(True)                                    # 3.73.0: drop a file to bring it in
        v = QVBoxLayout(self)
        v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        v.setSpacing(D.SPACE["s"])
        from .commandbar import CommandBar
        bar = self.bar = CommandBar()
        bar.add("Bring in an outline...", lambda: self.bring_in(),         # 4.63.0: each named for what it brings
                "The sections, from a file. Excel: its columns are read (What's in your workbook). Word: its headings. PDF: the RFP's sections.")
        bar.add("Choose the Word template...", lambda: self.template_file(),
                "The look: your team's Word template, picked before or after the sections")
        self.b_order = bar.add("Order under each heading...", lambda: __import__("skqt.setuporderview", fromlist=["x"]).open_order(self),   # 4.63.0
                "Which kind of text comes first under a heading: the RFP text, management guidance, notes and the rest")
        self.b_studio = bar.add("Template Studio...", lambda: self.host.go("studio"),   # MP1: was Setup's third tab
                                "One volume's template in one place: what it is made of, its sections and numbering, and your field recipes")
        # 4.63.0: Add elements... and + Volume are Outline's (4.3.0 hid them here); kept as buttons off the bar for the code that names them
        self.b_elements = D.button("Add elements...", None, lambda: self.builder.add_elements()); self.b_elements.setParent(self); self.b_elements.hide()
        self.b_volume = D.button("+ Volume", None, lambda: self.builder.add_volume()); self.b_volume.setParent(self); self.b_volume.hide()
        self.b_make = bar.primary("Make the setup", lambda: self.make(),
                                  "Each volume's template with the setup written on it: the customer's words and your notes in "
                                  "hidden reference styles")
        bar.more("Exact preview in Word", lambda: self.exact_in_word(),          # 4.64.0
                 "Word on this PC lays the volume out: its own pages, from a dated copy of the template and the setup")
        bar.more("Templates for the volumes...", lambda: __import__("skqt.namedtplpage", fromlist=["x"]).volume_templates(self),
                 "Each volume takes a template you named in Template Sets > Other Templates, or the effort's own formatting")
        bar.more("Edit as text / Start from", lambda: self.builder.show_text(not self.builder.text_panel.isVisible()),
                 "The sections as text, one per line, and Start from the RFP or a Word outline")
        bar.more("Sort in document order", lambda: self.builder.sort_order(),
                 "The items in every section in the order they appear in the customer documents")
        self.a_show = bar.more("Show what is placed", lambda on: self.builder.show_items.setChecked(on),
                               "Each section's requirements, support, captures and library items under it", checkable=True)
        bar.more_sep()
        bar.more("What fills each section...", lambda: self.show_layers(not self.layers.isVisible()))
        bar.more("Setup styles...", lambda: self.styles(), "The setup's own styles: name, font, size, color, bold, italic, hidden")
        bar.more("Section designs...", lambda: self.pick_designs(),                 # 3.87.0
                 "The cover, title page and front matter designs this effort uses, from Standards > Parts")
        bar.more("Outline versions...", lambda: self.versions(),
                 "Every version of the outline brought in: compare any two, write the workbook back out")
        bar.more("Outline layouts...", lambda: self.layouts(), "Set an outline's column names and how mixed text is told apart")
        bar.export("Plain setup...", lambda: self.plain(), "One plain Word document per volume, no template")
        bar.export("Changes for authors...", lambda: self.packets(),
                   "One Word file per person: what changed in their sections since the last setup")
        bar.export("Changes only (one file)...", lambda: self.host.setup_page.export_changes(), "Just what changed since the last export")
        self.a_kickoff = bar.export("Send author packets...", lambda: self.builder.kickoff(),          # 4.100.0 (101)
                                    "Opens Authors, which sends one Word file per author: their assignment, tasks and what to know")
        bar.export("Strip setup...", lambda: self.strip_files(),
                   "Before a volume goes out: a clean copy with the setup's reference text, styles and file properties taken out")
        self.start_more = [a for a in map(bar.action, ("Edit as text / Start from", "Setup styles...", "Outline layouts...")) if a]
        v.addWidget(bar)
        # ---- one line: the counts, the template, what fills each section
        top = QHBoxLayout(); top.setSpacing(D.SPACE["m"]); v.addLayout(top)
        self.p_secs = D.Pill("0 sections", "accent")
        self.p_lead = D.Pill("0 without a lead", "ok")
        self.p_due = D.Pill("0 without a due date", "ok")
        for p in (self.p_secs, self.p_lead, self.p_due):
            top.addWidget(p)
        self.tmpl = D.label("", "muted"); top.addWidget(self.tmpl, 1)
        fl = QHBoxLayout(); fl.setSpacing(D.SPACE["s"]); v.addLayout(fl)
        self.fills = D.label("", "muted"); fl.addWidget(self.fills, 1)
        self.note = D.label("", "muted"); fl.addWidget(self.note)
        self.layers = QWidget(); lw = FlowLayout(self.layers, D.SPACE["m"])   # opened from More or the line above
        self.layer_boxes = {}
        for key, title, _kinds, _on in SM.LAYERS:
            cb = QCheckBox(title); cb.toggled.connect(lambda on, k=key: self.set_layer(k, on))
            self.layer_boxes[key] = cb; lw.addWidget(cb)
        self.layers.setVisible(False)
        v.addWidget(self.layers)

        # ---- the sections, when there are none yet (3.73.0, decision 11: bring in any file, or type them)
        self.start_card = D.Card("Sections", "Drop a file here (Excel, Word or PDF) or bring one in, and the app finds the "
                                 "sections in it. Or type them, one per line (numbers first, two spaces deeper per level). No "
                                 "shred needed, and the template can be picked before or after the sections.", key=True)
        self.heads = QPlainTextEdit(); self.heads.setPlaceholderText("1 Technical Approach\n  1.1 Understanding\n2 Management Approach")
        self.heads.setMinimumHeight(110)
        # 4.368.0 (D83): in a short window the box gives way, so its button stays on the screen
        self.heads.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        self.start_card.body.addWidget(self.heads, 1)
        sr = QHBoxLayout(); sr.setSpacing(D.SPACE["s"]); sr.addStretch(1)
        sr.addWidget(D.button("Use these sections", "primary", lambda: self.use_headings()))
        self.start_card.body.addLayout(sr)
        v.addWidget(self.start_card)

        # ---- the selected section: who writes it and when (shown inside the builder's Section panel)
        self.who = QWidget(); self.who.setProperty("sk_keep", True)
        wv = QVBoxLayout(self.who); wv.setContentsMargins(0, 0, 0, D.SPACE["s"])
        f = QFormLayout(); f.setSpacing(D.SPACE["s"])
        self.f_lead, self.f_with, self.f_due, self.f_pages = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        self.f_lead.setPlaceholderText("Set on Matrix")
        self.f_lead.setReadOnly(True)                          # 4.116.0 (M2, his "Agreed" of 2026-12-05): the lead is set on the matrix only
        self.f_lead.setToolTip("Who leads this section. It is set on Matrix, in the Lead column (one place to assign); shown here")
        self.f_with.setPlaceholderText("Names, with commas")
        self.f_due.setPlaceholderText("2026-11-20, or Pink Team")
        self.f_pages.setPlaceholderText("5, or 2.5")
        for lab, w in (("Lead", self.f_lead), ("Contributors", self.f_with), ("Due", self.f_due), ("Pages", self.f_pages)):
            f.addRow(lab, w)
            w.editingFinished.connect(lambda: self.save_section(quiet=True))     # 3.83.0: saved as you leave the box
        from PySide6.QtWidgets import QComboBox                # 3.87.1: the section's Design, from Section designs
        self.f_design = QComboBox(); self.f_design.setToolTip("The design this section uses, from Standards > Parts")
        self.f_design.activated.connect(lambda _i: self.set_design())
        f.addRow("Design", self.f_design)
        self.design_form = f
        wv.addLayout(f)
        # 3.83.0: the shared section panel (Management guidance saved as typed, references for authors, notes and context)
        from .sectionpanel import SectionPanel
        import effortrec as RR
        self.panel = SectionPanel(host, self._M, lambda: RR.Record(self.host.ws.root) if self.host.ws is not None else None,
                                  on_saved=lambda _l: self.after_panel())
        self.f_dir = self.panel.guide
        wv.addWidget(self.panel)
        wv.addWidget(D.label("What it prints", "label"))
        self.prev = D.label("", "muted"); self.prev.setTextFormat(Qt.RichText)
        wv.addWidget(self.prev)
        from .setupblocks import BlockList                 # 3.86.0: each printed block, in print order; act on the row
        self.blocks = BlockList(self)
        self.blocks.setToolTip("Right-click a block: Earlier, Later, Move to another section..., Print the reference only, Show it in Shred")
        wv.addWidget(self.blocks)

        # ---- the sections: the Structure Builder's tree, menu, keys and placing (3.74.0)
        self.builder = host.structure_page.embed(section_card=self.section_card, on_text=self.on_text, on_change=self.counts)
        self.main = self.builder
        v.addWidget(self.builder, 1)
        __import__("skqt.setuppreviewview", fromlist=["x"]).install(self, v, v.indexOf(self.builder))   # 4.64.0: Setup opens on the preview
        for x in (self.b_volume, self.b_elements):      # 4.3.0: the outline is built on Matrix & Outline > Outline
            x.setVisible(False)

    def showEvent(self, e):
        """4.3.0: the sections' builder sits on whichever of Setup and Matrix & Outline > Outline is open."""
        if self.builder.parent() is not self:
            self.layout().addWidget(self.builder, 1)
            self.builder.show()
            try:
                self.refresh()
            except Exception:  # noqa: BLE001
                import diag
                diag.swallowed()
        super().showEvent(e)

    def pick_designs(self, run=True):
        M = self._M()
        if M is None:
            self.host.status("Start the sections first: the designs go with the setup.")
            return None
        from .designpick import DesignPick
        d = DesignPick(self, M, self.host.config_dir)
        if not run:
            return d
        if d.exec():
            self.host.changed()
        return d

    def on_text(self, on):
        """The sections as text (Edit as text / Start from) shows even before there are sections."""
        M = self._M()
        has = M is not None and bool(M.outline)
        self.builder.setVisible(bool(on) or has)
        self.start_card.setVisible(not on and not has)

    def section_card(self, label):
        self.pick(label)
        return self.who

    def show_view(self, view):
        """4.64.0: Preview (the volume as it will be written) or Sections (who writes each and when)."""
        self.view = view if view in ("preview", "sections") else "preview"
        self.refresh()
        return self.view

    def exact_in_word(self):
        """4.64.0: Word's own pages, shown on the Sections view's Preview tab."""
        self.show_view("sections")
        b = self.builder
        b.mid_tabs.setCurrentIndex(next((i for i in range(b.mid_tabs.count()) if b.mid_tabs.tabText(i) == "Preview"), 0))
        return b.exact_preview()

    def show_layers(self, on=True):
        self.layers.setVisible(on)
        return on

    # ------------------------------------------------------------ state
    def _M(self):
        R = self.host.review
        return R.M if R is not None else None

    # ------------------------------------------------------------ 3.71.0: the outline workbook and the setup styles
    def setup_opts(self):
        import prodrules as PRL
        import setuptemplate as ST
        try:
            std = PRL.for_effort(self.host.config_dir, self.host.ws)
        except Exception:  # noqa: BLE001  no standard yet: the kinds' defaults
            diag.swallowed(); std = None
        return ST.options(self._M(), std)

    def set_setup_opts(self, opts):
        import setuptemplate as ST
        M = self._M()
        if self.host.ws is not None:
            ST.set_options(M, opts, self.host.ws)
        elif M is not None:
            ST.set_options(M, opts)
            M.pending = True

    def styles(self, modal=True):
        from .setupstyles import SetupStyles
        dlg = SetupStyles(self)
        if modal:
            dlg.exec()
        return dlg

    # ------------------------------------------------------------ 3.73.0: bring in a file, or drop one (decision 11)
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and any(u.isLocalFile() for u in e.mimeData().urls()):
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [os.path.normpath(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]   # Windows separators
        if paths:
            e.acceptProposedAction()
            self.bring_in(paths[0])

    def bring_in(self, path=None, as_=None, accept=None):
        """Any file: Excel is the outline (What's in your workbook); a Word template is the template; a Word document is
        its headings or the template (asked when there are no sections yet and it has headings); a PDF is the RFP's
        sections. as_ (tests): "sections" or "template". Returns what it did, or None."""
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, "Bring in an outline", "", "Excel, Word or PDF (*.xlsx *.xlsm *.docx *.dotx *.dotm *.pdf)")
            if not path:
                return None
        ext = os.path.splitext(path)[1].lower()
        M = self._M()
        has = M is not None and bool(M.outline)
        diag.activity("setup_file_brought_in")
        if ext in (".xlsx", ".xlsm"):
            if accept is None:                                       # 3.91.0: the workbook on the page, the page Word gets
                from .workbookpage import open_page
                open_page(self, path)
                return "outline"
            self.from_outline(path, accept=accept)
            return "outline"
        if ext in (".dotx", ".dotm"):
            self.template_file(path=path, modal=accept is None)
            return "template"
        if ext == ".docx":
            if as_ is None:
                as_ = "template" if has else self.word_is(path)
            if as_ == "template":
                self.template_file(path=path, modal=accept is None)
                return "template"
            if has:
                self.host.status("There are sections already: change them here (right-click a section), or bring in Excel for a new version.")
                return None
            return "sections" if self.from_docx(path) else None
        if ext == ".pdf":
            if has:
                self.host.status("There are sections already: change them here (right-click a section).")
                return None
            return "sections" if self.from_rfp(path) else None
        self.host.status("Bring in an Excel workbook, a Word document or template, or a PDF.")
        return None

    def word_is(self, path):
        """A Word document with headings could be the sections or the template: asked. With none, it is the template."""
        try:
            heads = SM.structure_from_docx(path)
        except Exception:  # noqa: BLE001  read again, with its message, by from_docx
            diag.swallowed()
            heads = ""
        if not heads:
            return "template"
        if os.environ.get("AH_TEST"):
            return "sections"
        from PySide6.QtWidgets import QMessageBox
        box = QMessageBox(self); box.setWindowTitle("Bring in an outline")
        box.setText(f"{os.path.basename(path)} has headings. Use it as:")
        b_sec = box.addButton("The sections (its headings)", QMessageBox.AcceptRole)
        box.addButton("The template", QMessageBox.ActionRole)
        box.exec()
        return "sections" if box.clickedButton() is b_sec else "template"

    def from_outline(self, path=None, profile=None, accept=None):
        from .outlineimport import import_outline
        return import_outline(self, path, profile, accept)

    def use_outline(self, parsed, file_name, path=None, headers=None, layout="", accept=None):
        """The outline's structure and blocks into the effort (a new compliance matrix when it has none). 3.73.0: the first
        workbook is version 1; a later one is compared first (New version of the outline)."""
        import outlinexl as OX
        import outlineversions as OV
        R = self.host.review
        if R is not None and OV.current(R.M) is not None:
            from .versionsview import new_version
            return new_version(self, parsed, path or file_name, headers, layout, accept=accept)
        if R is not None:
            R.snap()
            M = R.M
        else:
            if self.host.ws is None or not self.host.effort_path:
                self.host.status("Pick an effort first.")
                return None
            mpath = self.host.out_path("compliance_matrix")
            os.makedirs(os.path.dirname(mpath), exist_ok=True)
            stem, ext = os.path.splitext(mpath)
            k = 2
            while os.path.exists(mpath):
                mpath = f"{stem} ({k}){ext}"; k += 1
            M = SM.start(mpath, (self.host.effort_name or "Effort"), "")
            self.host.set_matrix(M, new=True)
            M = self.host.review.M
        n = OX.apply(M, parsed, file_name, who=getattr(self.host, "my_name", None) or None)
        OV.record(M, parsed, path or file_name, self.host.effort_path or "", headers, layout)    # 3.73.0: version 1
        M.pending = True
        diag.activity("setup_outline_used", n=n["requirements"])
        self.host.changed()
        try:
            self.host.assign_page.fill_tree()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        self.refresh()
        self.host.toast(f"From {file_name}: {n['sections']} section{_pl(n['sections'])}, {n['requirements']} requirement{_pl(n['requirements'])}, {n['support'] + n['customer']} "
                        f"supporting and customer block{_pl(n['support'] + n['customer'])}, {n['guidance']} guidance note{_pl(n['guidance'])}")
        return n

    def refresh(self):
        M = self._M()
        has = M is not None and bool(M.outline)
        if has and self.host.ws is not None:                        # 3.73.0: a template picked before the sections
            import templatesetup as TS
            if TS.adopt(M, self.host.ws):
                M.pending = True
        texting = not self.builder.text_panel.isHidden()
        self.start_card.setVisible(not has and not texting)
        __import__("skqt.setuppreviewview", fromlist=["x"]).apply(self, has, texting)   # 4.64.0: the preview or the sections (3.74.0: one area at a time)
        for b in (self.b_elements, self.b_volume, self.b_make):
            b.setEnabled(has)
        self.show_next(has)
        for cb in self.layer_boxes.values():
            cb.setEnabled(has)
        self.a_kickoff.setVisible(self._kickoff_on())
        self.a_show.blockSignals(True); self.a_show.setChecked(self.builder.show_items.isChecked()); self.a_show.blockSignals(False)
        if not has:
            self.builder.refresh()
            self.note.setText(""); self.fills.setText("")
            self.prev.setText(""); self.tmpl.setText(self.waiting_text())
            return
        self.counts()
        on = SM.layers(M)
        for k, cb in self.layer_boxes.items():
            cb.blockSignals(True); cb.setChecked(on[k]); cb.blockSignals(False)
        self.tmpl.setText(self.templates_text(M))
        self.note.setText("Make it again whenever the sections, what fills them or a template changes."
                          if M.setup and M.setup.get("exports") else "No setup made yet.")
        self.builder.refresh()

    def show_next(self, has):
        """4.357.0 (I7, his pick "One main button on Setup"): with no sections the page shows the ways to get them and nothing
        else: no counts, no Make the setup, no command that needs a section. With sections, all of it."""
        self.p_secs.setVisible(has)
        for b in (self.b_order, self.b_studio, self.b_make, self.bar.b_export):
            b.setVisible(has)
        for a in self.bar.more_menu.actions():
            a.setVisible(has or a in self.start_more)

    def counts(self):
        """The counts and the line saying what fills each section (also after a change in the sections)."""
        M = self._M()
        if M is None or not M.outline:
            return
        g = SM.gaps(M)
        self.p_secs.setText(f"{len(SM.sections(M))} sections")
        self.p_lead.setText(f"{len(g['no_lead'])} without a lead"); self.p_lead.set_tone("warn" if g["no_lead"] else "ok")
        self.p_due.setText(f"{len(g['no_due'])} without a due date"); self.p_due.set_tone("warn" if g["no_due"] else "ok")
        on = SM.layers(M)
        self.fills.setText("What fills each section: " + (", ".join(t for k, t, _kk, _o in SM.LAYERS if on.get(k)) or "nothing")
                           + " (More > What fills each section...)")

    def _kickoff_on(self):
        import menufocus as MF
        from .modes import settings
        return "kickoff" not in MF.hidden(settings())

    def waiting_text(self):
        import templatesetup as TS
        w = TS.waiting(self.host.ws)
        return ("Template picked: " + os.path.basename(w["*"]["file"]) + ". The setup is made on it once there are sections."
                if w.get("*") else "")

    def templates_text(self, M):
        import templatesetup as TS
        tf = TS.choice(M)                                         # 3.72.0: a template file the team brought
        if tf:
            own = {k: os.path.basename(v["file"]) for k, v in tf.items()}
            return "Made on your template: " + "; ".join(("every volume" if k == "*" else k) + f": {n}" for k, n in own.items()) \
                + ". Choose the Word template... to change it or go back to the app's own."
        try:
            import setuptemplate as ST
            info = self.host.efforts.get(self.host.effort_name) or {}
            pl = ST.plan(M, self.host.config_dir, self.host.ws, self.host.effort_name or "", info)
        except Exception:  # noqa: BLE001
            diag.swallowed()
            return "Templates: set in Template Sets > Other Templates > More > Effort Profiles."
        return ("Made with the setup, each volume's template: "               # 4.20.0: one plain line
                + "; ".join(f"{p['template_name']}, version {p['version']}" for p in pl)
                + ". Its formatting is on Formatting; its profile is in Template Sets > Other Templates > More > Effort Profiles.")

    def pick(self, label):
        self.cur = label
        M = self._M()
        if M is None or not label:
            for w in (self.f_lead, self.f_with, self.f_due, self.f_pages):
                w.clear()
            self.panel.show_section(None); self.prev.setText("")
            return
        lead, with_ = SM.people(M, label)
        pg = PB.pages(M, label)
        self.f_lead.setText(lead); self.f_with.setText(with_); self.f_due.setText(SM.due(M, label))
        self.f_pages.setText(f"{pg:g}" if pg else "")
        self.fill_design(M, label)
        self.panel.show_section(label)
        self.show_preview(M, label)

    def shelf_of(self, M, label):
        """3.87.1: the Section designs shelf a section takes its design from (its element's source or part), or None."""
        import compliance as C
        import responseelements as RE
        o = next((x for x in M.outline if C.outline_label(x) == label), None)
        if not o or not o.get("element"):
            return None
        e = RE.get(RE.load(self.host.config_dir), o["element"]) or {}
        src, part = e.get("source", ""), e.get("part", "")
        return {"toc": "toc", "acronyms": "acronyms", "units": "units", "cover": "cover", "backer": "back"}.get(src) \
            or {"cover": "cover", "title": "title", "back": "back"}.get(part)

    def fill_design(self, M, label):
        import sectiondesigns as SDZ
        shelf = self.shelf_of(M, label) if M is not None and label else None
        self.design_form.setRowVisible(self.f_design, bool(shelf))
        self.f_design.clear()
        self._design_shelf = shelf
        if not shelf:
            return
        self.f_design.addItem("(not set)", "")
        if shelf in SDZ.OPTIONAL:
            self.f_design.addItem("None: leave this section out", "none")
        for x in SDZ.designs(self.host.config_dir, shelf):
            self.f_design.addItem(x["name"], x["id"])
        self.f_design.setCurrentIndex(max(0, self.f_design.findData(SDZ.picked(M, shelf))))

    def set_design(self, did=None):
        import sectiondesigns as SDZ
        M, shelf = self._M(), getattr(self, "_design_shelf", None)
        if M is None or not shelf:
            return False
        did = self.f_design.currentData() if did is None else did
        self.host.review.snap()
        ok = SDZ.pick(M, shelf, did or "")
        if ok:
            self.host.changed()
            self.host.status(f"{SDZ.SHELF_NAME[shelf]}: " + ("left out." if did == "none" else
                             ("its design is set; Make the setup places it." if did else "no design.")))
        return ok

    def after_panel(self):
        M = self._M()
        if M is not None and self.cur:
            self.show_preview(M, self.cur)

    def show_preview(self, M, label):
        import html
        self.prev.setText("<br>".join(f"<b>{html.escape(t)}</b>: {html.escape(x)}" for t, x in SM.preview(M, label))
                          or "Every layer is off.")
        if getattr(self, "blocks", None) is not None:
            self.blocks.fill(label)

    # ------------------------------------------------------------ edits
    def save_section(self, quiet=False):
        """Lead, contributors, due date and pages (saved as each box is left), and the guidance typed so far."""
        M = self._M()
        if M is None or not self.cur:
            return False
        pages = self.f_pages.text().strip()
        if pages:
            try:
                float(pages)
            except ValueError:
                self.host.status("Pages is a number, like 5 or 2.5.")
                return False
        self.panel.flush()
        lab = self.cur
        lead, with_ = SM.people(M, lab)
        new_pages = float(pages) if pages else None
        if ((self.f_lead.text().strip(), self.f_with.text().strip(), self.f_due.text().strip()) == (lead, with_, SM.due(M, lab))
                and new_pages == (PB.pages(M, lab) or None)):
            return True
        self.host.review.snap()
        SM.set_people(M, lab, self.f_lead.text(), self.f_with.text())
        SM.set_due(M, lab, self.f_due.text())
        if new_pages != (PB.pages(M, lab) or None):
            PB.set_pages(M, lab, new_pages or 0, "team")
        diag.activity("setup_section_saved", n=1)
        self.host.changed()
        if quiet:
            self.counts(); self.show_preview(M, lab)
        else:
            self.refresh()
        return True

    def set_layer(self, key, on):
        M = self._M()
        if M is None:
            return
        self.host.review.snap()
        SM.set_layer(M, key, on)
        diag.activity("setup_layer_set", n=int(bool(on)))
        self.counts()
        self.host.changed()
        if self.cur:
            self.show_preview(M, self.cur)

    # ------------------------------------------------------------ the structure
    def from_docx(self, path=None):
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, "A Word outline", "", "Word (*.docx)")
            if not path:
                return ""
        try:
            text = SM.structure_from_docx(path)
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self.host.status(f"That file could not be read ({type(e).__name__}).")
            return ""
        if not text:
            self.host.status("No headings found: the outline needs Word's Heading styles.")
        self.heads.setPlainText(text)
        return text

    def from_rfp(self, path=None):
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, "An RFP", "", "Documents (*.docx *.pdf)")
            if not path:
                return ""
        try:
            text = SM.structure_from_rfp(path)
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self.host.status(f"That file could not be read ({type(e).__name__}).")
            return ""
        if not text:
            self.host.status("No structure found in that file. Type the headings instead.")
        self.heads.setPlainText(text)
        return text

    def use_headings(self, text=None):
        text = self.heads.toPlainText() if text is None else text
        if not SM.structure_from_text(text):
            self.host.status("Type at least one heading, like 1 Technical Approach.")
            return None
        R = self.host.review
        if R is not None:
            R.snap()
            R.M.outline = SM.structure_from_text(text)
            R.M.pending = True
            M = R.M
        else:
            if self.host.ws is None or not self.host.effort_path:
                self.host.status("Pick an effort first.")
                return None
            path = self.host.out_path("compliance_matrix")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            stem, ext = os.path.splitext(path)
            k = 2
            while os.path.exists(path):
                path = f"{stem} ({k}){ext}"; k += 1
            M = SM.start(path, (self.host.effort_name or "Effort"), text)
            self.host.set_matrix(M, new=True)
        diag.activity("setup_structure_started", n=len(M.outline))
        self.host.changed()
        self.refresh()
        self.host.toast(f"Structure set: {len(M.outline)} section{_pl(len(M.outline))}")
        return M

    # ------------------------------------------------------------ outputs
    def make(self, opts=None, go=None, folder=None):
        M = self._M()
        if M is None or not M.outline:
            self.host.status("No sections yet: bring in a file or type them.")
            return None
        SM.ensure_skip(M)
        import templatesetup as TS
        if not TS.choice(M):
            got = self.host.setup_page.make_on_templates(opts=opts, go=go)
            self.refresh()                                           # 4.313.0 (G11): it said No setup made yet after one was made
            return got
        return self.make_on_file(folder)

    # ------------------------------------------------------------ 3.72.0: a template file the team brought
    def volume_names(self):
        import setupdoc as SD
        M = self._M()
        return [v for v, _e in SD.volume_groups(M)] if M is not None and M.outline else []

    def changed(self):
        M = self._M()
        if M is not None:
            M.pending = True
            self.host.changed()
        self.refresh()

    def versions(self, modal=True):
        from .versionsview import history
        M = self._M()
        if M is None:
            self.host.status("No sections yet: bring in a file or type them.")
            return None
        return history(self, modal)

    def layouts(self, name=None, modal=True):
        from .outlinelayoutsview import edit
        return edit(self, name, modal)

    def template_file(self, volume="*", path=None, modal=True):
        from .templatefileview import choose
        return choose(self, volume, path, modal)                    # 3.73.0: before or after the sections

    def make_on_file(self, folder=None):
        """Every volume with a template file made on it and checked; the others on the app's own template."""
        import templatesetup as TS
        M = self._M()
        if folder is None:
            folder = self.host.out_path("setup_documents") if self.host.effort_path else os.path.dirname(M.path)
            folder = folder if os.path.isdir(folder) else os.path.dirname(folder)
        info = self.host.efforts.get(self.host.effort_name) or {}
        try:
            import ctxdocs as CX
            ctx = CX.section_context(self.host.ws.root) if self.host.ws is not None else None
            from . import offthread as OT                   # 4.375.0 (E42)
            h = self.host
            res = OT.run(h, "Making the setup", "On your template", lambda: TS.make(M, folder, h.config_dir, h.ws, h.effort_name or "", info,
                                                                                   context=ctx, effort_path=h.effort_path or ""))
        except PermissionError:
            self.host.status("A file with that name is open in Word: close it, then make again.")
            return None
        except (ValueError, OSError):
            diag.swallowed()
            self.host.status("The template file could not be read: pick it again in Choose the Word template...")
            return None
        others = [v for v in self.volume_names() if not TS.for_volume(M, v, self.host.effort_path or "")]
        if others:
            self.host.setup_page.make_on_templates(folder=folder, volumes=others)
        self.last_check = res
        diag.activity("setup_on_template_file", files=len(res))
        M.pending = True
        self.host.changed()
        bad = sum(1 for x in res for r in x["check"] if not r["ok"])
        self.host.toast(f"{len(res)} setup{_pl(len(res))} made on your template in {folder}. " + (f"{bad} thing{_pl(bad)} to look at in the check." if bad else
                                                                                       "The check found nothing to look at."))
        if not os.environ.get("AH_TEST"):
            from .templatefileview import CheckView
            CheckView(self, res).exec()
        return res

    def plain(self, folder=None):
        M = self._M()
        if M is None or not M.outline:
            self.host.status("No sections yet: bring in a file or type them.")
            return None
        SM.ensure_skip(M)
        return self.host.setup_page.export(folder)

    def strip_files(self, paths=None):
        """3.60.0: a stripped copy of each volume, beside it; the volume itself is never changed."""
        import setupstrip as SS
        from . import filewarn
        if paths is None:
            start = self.host.out_path("setup_documents") if self.host.effort_path else ""
            paths, _ = QFileDialog.getOpenFileNames(self, "Volumes to strip", os.path.dirname(start) if start else "", "Word (*.docx)")
        out = []
        for p in paths or []:
            filewarn.say(self.host, [p])
            try:
                out.append(SS.strip(p))
            except Exception as e:  # noqa: BLE001
                diag.swallowed()
                self.host.status(f"{os.path.basename(p)} could not be stripped ({type(e).__name__}).")
        if out:
            n = sum(r["paragraphs"] for r in out)
            self.host.toast(f"{len(out)} stripped cop{'y' if len(out) == 1 else 'ies'} made: {n} setup paragraph{_pl(n)} taken out")
            diag.activity("setup_stripped", n=n)
        return out

    def packets(self, folder=None):
        M = self._M()
        if M is None:
            return None
        got = SM.changes_by_person(M)
        if got is None:
            self.host.toast("Make the setup once first; changes are counted from it")
            return None
        if not got:
            self.host.toast("Nothing changed since the last setup")
            return []
        if folder is None:
            start = self.host.out_path("setup_documents") if self.host.effort_path else os.path.dirname(M.path)
            folder = QFileDialog.getExistingDirectory(self, "Folder for the authors' changes",
                                                      start if os.path.isdir(start) else os.path.dirname(start))
            if not folder:
                return None
        try:
            paths = SM.author_packets(M, folder)
        except PermissionError:
            self.host.status("A file with that name is open in Word: close it, then try again.")
            return None
        diag.activity("setup_author_changes", n=len(paths))
        self.host.toast(f"{len(paths)} author file{_pl(len(paths))} written")
        return paths
