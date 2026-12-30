"""Response Setup in Qt (2.61.0): the Word documents your writers start from, one per volume: under each section of
your structure, the RFP text assigned to it (its reference first) and its context. Here: Export, Export changes only
(just what changed since the last export), and Make on the templates. What goes where is on the Setups page."""
import datetime, os
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFileDialog, QVBoxLayout
import diag
import setupdoc as SD
from . import design as D
from counted import s as _pl


class SetupMaker:
    """The window's `setup_page`: what the Setups page, the Structure Builder and Make Templates call to write the setup.
    The old Response Setup screen (2.61.0) had no way in after 3.30.0 and was taken out in 4.372.0."""

    def __init__(self, host):
        self.host = host
        self.last_made = None

    def export(self, folder=None):
        R = self.host.review
        if R is None or not R.M.outline:
            return None
        if folder is None:
            folder = QFileDialog.getExistingDirectory(self.host, "Folder for the setup documents", (self.host.out_path("setup_documents") if self.host.effort_path else "") or os.path.dirname(R.M.path))
            if not folder:
                return None
        try:
            os.makedirs(folder, exist_ok=True)
            import ctxdocs as CX
            import structparts as SP
            import setuptemplate as ST
            info = self.host.efforts.get(self.host.effort_name) or {}
            paths = SD.export(R.M, folder, bins=SD.review_bins(self.host.ws.root), context=CX.section_context(self.host.ws.root),
                              part_rules=lambda vol: SP.summaries(self.host.config_dir, self.host.ws, R.M, vol),   # 3.19.0
                              extras=dict(ST.element_extras(self.host.config_dir, info, self.host.ws.root),     # 3.30.1
                                          skip_kinds=set(SD.setup_of(R.M).get("layer_skip") or ())))           # 3.56.0: layers
        except PermissionError:
            self.host.status("A file with that name is open in Word: close it, then export again.")
            return None
        diag.activity("setup_exported", files=len(paths))
        R.M.pending = True
        self.host.changed()
        self.host.toast(f"Setup exported: {len(paths)} document{_pl(len(paths))}. RFP text is purple, direction green.")
        return paths

    def make_on_templates(self, folder=None, opts=None, go=None, starts=None, volumes=None):
        """3.24.0: Ready to make, then a template per volume and the setup written on each. go (tests): whether to make
        with items still open; opts: styles to keep first (4.55.0: Make otherwise uses the saved ones, set in Effort
        Formatting > More > Reference text in the setup...). Returns the results."""
        import setuptemplate as ST
        import effortrec as RR
        R = self.host.review
        if R is None or not R.M.outline or self.host.ws is None:
            return None
        rec = RR.Record(self.host.ws.root)
        rd = ST.ready(R.M, rec)
        if go is None:                                  # 4.55.0: readiness and Make; the reference text is set in Effort Formatting
            d = MakeDialog(self.host, rd + [__import__("skqt.datummark", fromlist=["x"]).ready_row(self.host)])   # 4.47.1
            self._make_dlg = d
            if d.exec() != QDialog.Accepted:
                return None
            go = True
        if not go and not all(ok for ok, _w, _n in rd):
            return None
        if opts is not None:                            # given (tests, older callers): kept as this effort's change, as before
            ST.set_options(R.M, opts, self.host.ws)     # 3.33.0: this effort's change to the profile's content map
        if folder is None:
            folder = self.host.out_path("setup_documents") if self.host.effort_path else os.path.dirname(R.M.path)
            folder = folder if os.path.isdir(folder) else os.path.dirname(folder)
        info = self.host.efforts.get(self.host.effort_name) or {}
        try:
            import ctxdocs as CX
            word = None
            import prodwordgate as WG
            if WG.available():
                import prodword
                word = prodword.update_fields
            from . import offthread as OT                   # 4.375.0 (E42): Word took 43 s for five volumes on the window's thread
            h, ctx = self.host, CX.section_context(self.host.ws.root)
            out = OT.told(h, "Making the setup", "Starting", lambda say: ST.make_all(
                R.M, folder, h.config_dir, h.ws, h.effort_name or "", info, context=ctx, word=word, progress=say, starts=starts, volumes=volumes))
        except PermissionError:
            self.host.status("A file with that name is open in Word: close it, then make again.")
            return None
        diag.activity("setup_on_templates", files=len(out))
        SD._log(R.M, "(setup)", f"setup made: {len(out)} file{_pl(len(out))}")         # 3.96.0: the path's Setup step is done
        R.M.pending = True
        self.host.changed()
        self.host.toast(f"{len(out)} template{_pl(len(out))} and setup{_pl(len(out))} made in {folder}. Show/Hide shows the RFP's words and your notes.")
        self.last_made = out
        return out

    def export_changes(self, path=None):
        R = self.host.review
        if R is None:
            return None
        ch = SD.changes_since_last(R.M)
        if ch is None:
            self.host.toast("Export the setup once first; changes are counted from that export")
            return None
        if not ch:
            self.host.toast("Nothing changed since the last export")
            return []
        if path is None:
            stem = os.path.splitext(os.path.basename(R.M.path))[0]
            path, _ = QFileDialog.getSaveFileName(self.host, "Setup changes", self.host.out_path("setup_changes", Matrix=stem) if self.host.effort_path else os.path.join(
                os.path.dirname(R.M.path), f"{stem}_Setup_changes_{datetime.datetime.now():%Y-%m-%d_%H%M}.docx"), "Word (*.docx)")
            if not path:
                return None
        try:
            SD.export_changes(R.M, path)
        except PermissionError:
            self.host.status("A file with that name is open in Word: close it, then export again.")
            return None
        diag.activity("setup_changes_exported", n=len(ch))
        R.M.pending = True
        self.host.changed()
        self.host.toast(f"{len(ch)} change{_pl(len(ch))} exported")
        return ch


FIX_AT = {"Every piece is decided or ignored": "assign", "Every requirement is in a section of the structure": "place",
          "The response structure has sections": "outline"}        # 4.55.0: an open line links to where it is fixed


class MakeDialog(QDialog):
    """3.24.0: Ready to make (what is still open). 4.55.0 (UX decision 14): the reference-text rows moved to Effort
    Formatting > More > Reference text in the setup...; here one line says what will be used, with a link there. An
    open line links to the page where it is fixed, when the dialog can tell which page that is."""

    def __init__(self, parent, ready, host=None):
        super().__init__(parent)
        from . import reftext as RT
        self.host = host or parent
        self.goto = None
        self.setWindowTitle("Make templates and setup"); self.setMinimumWidth(560)
        v = QVBoxLayout(self)
        v.addWidget(D.label("Ready to make", "title"))
        self.lines = []
        for ok, what, n in ready:
            text = ("\u2713 " if ok else "\u2022 ") + what + ("" if ok else f" ({n} still open)")
            key = None if ok else FIX_AT.get(what)
            lab = D.label(text + (f" <a href='{key}'>Fix it</a>" if key else ""), None if ok else "muted")
            if key:
                lab.linkActivated.connect(lambda k: self.go_fix(k))
            v.addWidget(lab); self.lines.append(lab)
        self.ref_line = RT.line(self, self.host)
        v.addWidget(self.ref_line)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Make" if all(ok for ok, _w, _n in ready) else "Make anyway")
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def go_fix(self, key):
        """Close without making and open the page where the open line is fixed."""
        self.goto = key
        self.reject()
        self.host.go(key)
        return key
