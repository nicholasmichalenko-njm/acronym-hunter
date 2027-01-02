"""Style Sheet (4.229.0, TE1 of claude/stationkeeper-technical-editing-direction.md; his card of 2026-12-18 19:15 MT,
"Section with three pages"): the effort's own editing decisions on one page under Technical Editing. Terms, words known
and rules on or off (once Technical Edit's second tab, 3.54.0), with Keep together and Proper nouns added. Copy Review
reads it, and Stationkeeper Macros in Word reads the same list from the effort's data (effortdata.rules), so the app
and Word judge the same way. Export the style sheet... gives authors a Word file. Rules only; nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QFileDialog, QGridLayout, QHBoxLayout, QHeaderView, QInputDialog, QListWidget,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import techedit as T
import techsheet as TS
from . import design as D
from .adaptive import Fold
from counted import s as _pl


class StyleSheetPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        v.setSpacing(D.SPACE["m"])
        top = QHBoxLayout(); v.addLayout(top)
        top.addWidget(D.label("The effort's own decisions, on top of the starter rules and the Global lists. Copy Review reads "
                              "them, and so do the Technical Edit tools in Word.", "muted"), 1)
        self.b_export = D.button("Export the style sheet...", "primary", lambda: self.export_sheet(),
                                 "A Word file of the effort's decisions, for authors")
        top.addWidget(self.b_export, 0, Qt.AlignTop)
        self.none = D.EmptyState("No effort open", "Open an effort to keep its style sheet.", "Efforts and Programs",   # 4.309.0
                                 lambda: self.host.go("efforts"))
        v.addWidget(self.none, 1)
        self.rest = top
        self.body = QWidget(); g = QGridLayout(self.body); g.setContentsMargins(0, 0, 0, 0); g.setSpacing(D.SPACE["m"])
        v.addWidget(self.body, 1)
        terms = D.Card("Terms", "Written one way in this effort: the left form is flagged and the right one suggested.")
        self.terms = QTableWidget(0, 2); self.terms.setHorizontalHeaderLabels(["Written", "Write"])
        self.terms.verticalHeader().setVisible(False)
        self.terms.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); terms.add(self.terms)
        terms.add(self._pair("Add a term...", self.add_term, self.remove_term))
        g.addWidget(terms, 0, 0)
        words = D.Card("Words known", "Not flagged by the spelling check (program names, terms of art).")
        self.words = QListWidget(); self.words.setSelectionMode(QListWidget.ExtendedSelection); words.add(self.words)
        words.add(self._pair("Add words...", self.add_words, self.remove_words))
        g.addWidget(words, 0, 1)
        rules = D.Card("Rules", "Which rules are on, and their values, are on the Rules page (Technical Editing and Style and Voice), for every "
                       "effort or this one.")              # RU2 (4.244.0): his card of 2026-12-18 20:30 MT moves them there
        self.b_rules = D.button("Open Rules", None, lambda: self.open_rules()); rules.add(self.b_rules)
        self.rules_said = D.label("", "muted"); rules.add(self.rules_said)
        g.addWidget(rules, 0, 2)
        keep = D.Card("Keep together", "Kept on one line in Word, with numbers and units, initials, Section L.4 and the like. "
                      "Acronyms with a space or slash are added for you.")
        self.keep = QTableWidget(0, 2); self.keep.setHorizontalHeaderLabels(["Words", "Kind"])
        self.keep.verticalHeader().setVisible(False)
        self.keep.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch); self.keep.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents); keep.add(self.keep)
        keep.add(self._pair("Add words to keep together...", self.add_keep, self.remove_keep))
        g.addWidget(keep, 1, 0)
        proper = D.Card("Proper nouns", "Capitalized wherever they fall. The capitals check leaves them alone; the acronym "
                        "list's meanings count too. People's names you kept as right are here as well.")
        self.proper = QTableWidget(0, 2); self.proper.setHorizontalHeaderLabels(["Word", "From"])
        self.proper.verticalHeader().setVisible(False)
        self.proper.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch); self.proper.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents); proper.add(self.proper)
        proper.add(self._pair("Add proper nouns...", self.add_proper, self.remove_proper))
        g.addWidget(proper, 1, 1)
        weak = D.Card("Weak promise words", "Flagged by Copy Review's voice check where we or the company promises "
                      "something (we may provide). The author rewrites.")      # 4.267.0 (V1)
        self.weak = QListWidget(); self.weak.setSelectionMode(QListWidget.ExtendedSelection); weak.add(self.weak)
        weak.add(self._pair("Add words...", self.add_weak, self.remove_weak))
        g.addWidget(weak, 1, 2)
        self.cards = (terms, words, rules, keep, proper, weak)
        self.fold = Fold(self.body, g, need=self._three_across, turn=self._stack)       # 4.364.0 (I8)

    def _three_across(self):
        return 3 * max(c.minimumSizeHint().width() for c in self.cards) + 2 * D.SPACE["m"]

    def _stack(self, on):
        """Two cards a row in a small window, three when there is room."""
        g, n = self.body.layout(), 2 if on else 3
        for i, c in enumerate(self.cards):
            g.addWidget(c, i // n, i % n)

    def _pair(self, add_text, add, remove):
        w = QWidget(); h = QHBoxLayout(w); h.setContentsMargins(0, 0, 0, 0)
        h.addWidget(D.button(add_text, None, lambda: add())); h.addWidget(D.button("Remove", "ghost", lambda: remove()))
        h.addStretch(1)
        return w

    # ------------------------------------------------------------ the sheet
    def sheet(self):
        return TS.sheet(self.host.ws)

    def save_sheet(self, s):
        TS.save(self.host.ws, s)

    def acronyms(self):
        s = getattr(getattr(self.host, "acronym_page", None), "session", None)
        if s is not None and s.effort is not None:
            return {t: r.get("Definition", "") for t, r in s.effort.rows.items()}
        return {}

    def refresh(self):
        has = self.host.ws is not None
        self.none.setVisible(not has); self.body.setVisible(has)
        from .emptyview import _widgets
        for w in _widgets(self.rest):
            w.setVisible(has)
        if has:
            self.take_in_word()
            self.fill_sheet()

    def take_in_word(self):
        """Proper nouns added from Word (Add as a Proper Noun) come onto the list."""
        path = getattr(self.host, "effort_path", "") or ""
        if not path:
            return []
        import effortdata as ED
        new = TS.take_in_word(self.host.ws, ED.folder(path))
        TS.take_in_names(self.host.ws, ED.folder(path))            # 4.382.0 (NC-1)
        if new:
            self.host.status(f"{len(new)} proper noun{_pl(len(new))} added from Word: {', '.join(new[:5])}.")
        return new

    def fill_sheet(self):
        s = self.sheet()
        self.terms.setRowCount(0)
        for a, b in sorted(s["terms"].items()):
            r = self.terms.rowCount(); self.terms.insertRow(r)
            self.terms.setItem(r, 0, QTableWidgetItem(a)); self.terms.setItem(r, 1, QTableWidgetItem(b))
        try:
            import ruleset as RS
            off = RS.writing_off(self.host.config_dir, self.host.ws)
            self.rules_said.setText(f"{len(off)} writing rule{_pl(len(off))} off in this effort." if off else "Every writing rule is on.")
        except Exception:  # noqa: BLE001
            self.rules_said.setText("")
        self.words.clear(); self.words.addItems(s["words"])
        self.weak.clear(); self.weak.addItems(s["weak"])
        acr = self.acronyms()
        rows = [(k["text"], k["kind"], True) for k in s["keep"]]
        rows += [(t, "Acronym (from the list)", False) for t in TS.acronym_keeps(acr)
                 if not any(k["text"].casefold() == t.casefold() for k in s["keep"])]
        self._fill(self.keep, rows)
        rows = [(w, f, f == "Added") for w, f in TS.proper_nouns(s, acr).items()]
        rows += [(x["name"], "Name, " + TS.MACRO if x["from"] == TS.MACRO else "Name kept as right", True) for x in s["names_right"]]     # 4.382.0 (NC-1)
        self._fill(self.proper, sorted(rows, key=lambda x: x[0].casefold()))
        self._none_yet()

    def _none_yet(self):
        """4.309.0: a list with nothing on it is one line, not an empty box."""
        for t in (self.terms, self.words, self.keep, self.proper, self.weak):
            if getattr(t, "none_yet", None) is None:
                t.none_yet = D.label("None yet.", "muted")
                lay = t.parentWidget().body
                lay.insertWidget(lay.indexOf(t), t.none_yet)
            n = t.rowCount() if hasattr(t, "rowCount") else t.count()
            t.setVisible(bool(n)); t.none_yet.setVisible(not n)

    def _fill(self, t, rows):
        t.setRowCount(0)
        for a, b, own in rows:
            r = t.rowCount(); t.insertRow(r)
            for c, v in enumerate((a, b)):
                it = QTableWidgetItem(v); it.setFlags(it.flags() & ~Qt.ItemIsEditable); it.setData(Qt.UserRole, own)
                if not own:
                    it.setForeground(D.color("muted"))
                t.setItem(r, c, it)

    def _picked(self, t):
        """The editor's own rows that are selected (a row from the acronym list or the terms stays)."""
        return [t.item(r, 0).text() for r in sorted({i.row() for i in t.selectedIndexes()}) if t.item(r, 0).data(Qt.UserRole)]

    # ------------------------------------------------------------ changes
    def open_rules(self):
        """The Rules page, Technical Editing, for this effort."""
        self.host.go("rules")
        rp = getattr(self.host, "rules_page", None)
        if rp is not None:
            rp.show_family(0)
            rp.view.scope = "effort"; rp.view.refresh(); rp.view.show_tab("Technical Editing")
        return rp

    def add_term(self, written=None, write=None):
        if written is None:
            written, ok = QInputDialog.getText(self, "Add a term", "Written (flagged):")
            if not ok or not written.strip():
                return None
            write, ok = QInputDialog.getText(self, "Add a term", f"Write instead of {written}:")
            if not ok or not write.strip():
                return None
        s = self.sheet(); s["terms"][" ".join(written.split()).lower()] = " ".join(write.split()); self.save_sheet(s)
        self.fill_sheet()
        return s["terms"]

    def remove_term(self):
        s = self.sheet()
        for i in sorted({x.row() for x in self.terms.selectedIndexes()}, reverse=True):
            s["terms"].pop(self.terms.item(i, 0).text(), None)
        self.save_sheet(s); self.fill_sheet()

    def add_words(self, words=None):
        if words is None:
            text, ok = QInputDialog.getText(self, "Add words", "Words known in this effort (separated by spaces or commas):")
            if not ok:
                return None
            words = [w for w in text.replace(",", " ").split() if w]
        s = self.sheet(); s["words"] = sorted(set(s["words"]) | set(words)); self.save_sheet(s)
        self.fill_sheet()
        return s["words"]

    def remove_words(self):
        gone = {i.text() for i in self.words.selectedItems()}
        s = self.sheet(); s["words"] = [w for w in s["words"] if w not in gone]; self.save_sheet(s); self.fill_sheet()

    def add_weak(self, words=None):
        """Weak promise words for this effort (4.267.0): a word or a short phrase per line, separated by commas."""
        if words is None:
            text, ok = QInputDialog.getText(self, "Weak promise words", "Words or phrases flagged where we promise "
                                            "(separated by commas, such as aim to, may):")
            if not ok:
                return None
            words = [w for w in text.split(",") if w.strip()]
        s = self.sheet()
        have = {w.casefold() for w in s["weak"]}
        s["weak"] = s["weak"] + [" ".join(w.split()).lower() for w in words if " ".join(w.split()).casefold() not in have]
        self.save_sheet(s); self.fill_sheet()
        return s["weak"]

    def remove_weak(self, words=None):
        gone = set(words) if words is not None else {i.text() for i in self.weak.selectedItems()}
        s = self.sheet(); s["weak"] = [w for w in s["weak"] if w not in gone]; self.save_sheet(s); self.fill_sheet()
        return s["weak"]

    def add_keep(self, text=None, kind=None):
        if text is None:
            text, ok = QInputDialog.getText(self, "Keep together", "Words Word keeps on one line (a document name, a term):")
            if not ok or not text.strip():
                return None
        s = self.sheet()
        if not TS.add_keep(s, text, kind or TS.keep_kind_of(" ".join(text.split()), self.acronyms())):
            self.host.status("Keep together needs two or more words, not already on the list.")
            return None
        self.save_sheet(s); self.fill_sheet()
        return s["keep"]

    def remove_keep(self):
        gone = {t.casefold() for t in self._picked(self.keep)}
        s = self.sheet(); s["keep"] = [k for k in s["keep"] if k["text"].casefold() not in gone]; self.save_sheet(s)
        self.fill_sheet()

    def add_proper(self, words=None):
        if words is None:
            text, ok = QInputDialog.getText(self, "Proper nouns", "Words always capitalized in this effort (separated by commas):")
            if not ok:
                return None
            words = [w for w in text.split(",") if w.strip()]
        s = self.sheet(); new = TS.add_proper(s, words); self.save_sheet(s); self.fill_sheet()
        return new

    def remove_proper(self):
        gone = set(self._picked(self.proper))
        s = self.sheet(); s["proper"] = [w for w in s["proper"] if w not in gone]
        s["names_right"] = [x for x in s["names_right"] if x["name"] not in gone]; self.save_sheet(s); self.fill_sheet()

    def export_sheet(self, path=None):
        import volcheck as V
        s = self.sheet()
        rows = [(a, b) for a, b in sorted(s["terms"].items())] + [(w, "known word") for w in s["words"]]
        rows += [(k["text"], "kept together on one line") for k in s["keep"]]
        rows += [(w, "proper noun: capitalized") for w in s["proper"]]
        rows += [(x["name"], "a person's name, right as written") for x in s["names_right"]]
        rows += [(w, "weak promise word: say what we will do") for w in s["weak"]]
        import ruleset as RS                               # RU2: the rules and values in use, from the Rules page
        off = RS.writing_off(self.host.config_dir, self.host.ws)
        vals = RS.writing_values(self.host.config_dir, self.host.ws)
        rows += [(T.RULE[r]["finds"], "off in this effort") for r in off if r in T.RULE]
        caps = vals.get("numbered_parts") != "Lower case"
        rows += [("Numbers", "one to nine spelled out; 10 and up as numerals; numerals with units"),
                 ("Percent", ("15%" if vals.get("percent", "%") == "%" else "15 percent") + ", the same way throughout"),
                 ("Numbered parts", "Section L.4, Volume II, Figure 3 capitalized; the section, this figure in lower case" if caps
                  else "section L.4, volume II, figure 3 in lower case"),
                 *([("Writing of ourselves", RS.PERSON_WORDS[vals["voice_person"]][3:])]          # 4.267.0
                   if vals.get("voice_person") in ("We", "The company name") else []),
                 ("Sentences", f"at most {vals.get('long_sentence', T.SENTENCE_MAX)} words"), ("Lists of three or more", "a comma before and or or")]
        if path is None:
            cur = getattr(getattr(self.host, "techedit_page", None), "cur", None)
            start = os.path.join(os.path.dirname(cur) if cur else os.path.expanduser("~"), "Style sheet.docx")
            path, _ = QFileDialog.getSaveFileName(self, "Export the style sheet", start, "Word (*.docx)")
            if not path:
                return None
        V.write_docx(rows, path)
        return path
