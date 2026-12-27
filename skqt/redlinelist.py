"""The list beside the page on Redlining (4.354.0, RL-A, open item 275): every redline of the document in page order, its kind,
its place and the words. A click goes to it on the page; Edit and Take It Off are on the row. One whose words are no longer
in the copy is listed at the top as not placed.

MarkList: fill(work, color), pick(id); went, edit, off  Signal(id)"""
import html

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import QAbstractItemView, QFrame, QListWidget, QListWidgetItem, QStyledItemDelegate, QVBoxLayout

import redlinedoc as RD
import redlinesbook as RB
from counted import s as _pl
from . import design as D

NAME = {"Strike": "Struck", "Replace": "Replaced", "Insert": "Inserted", "Comment": "Comment"}
LONG = 180


def _cut(t):
    t = " ".join(t.replace(RD.OBJ, "(a picture)").split())
    return t if len(t) <= LONG else t[:LONG - 1].rstrip() + "\u2026"


class _Row(QStyledItemDelegate):
    def doc(self, i, wide):
        t = D.tokens()
        m = i.data(Qt.UserRole)
        esc, red, link = lambda x: html.escape(_cut(x)), t["crit"], t["accent"]   # noqa: E731
        was, new = m["words"], m["new"]
        body = ""
        if m["kind"] in ("Strike", "Replace"):
            body = f"<span style='color:{red};text-decoration:line-through'>{esc(was)}</span> "
        if m["kind"] in ("Insert", "Replace"):
            body += f"<span style='color:{red};text-decoration:underline'>{esc(new)}</span>"
        if m["kind"] == "Comment":
            body = (f"<span style='color:{t['muted']}'>On: {esc(was)}</span><br>" if was.strip() else "") + esc(m["note"])
        acts = "" if m["kind"] == "Strike" or m.get("lost") else f"<a href='edit' style='color:{link};text-decoration:none'>Edit</a> &nbsp;&nbsp; "
        acts += f"<a href='off' style='color:{link};text-decoration:none'>Take It Off</a>"
        acts = "" if m.get("kept") else "<br>" + acts                # an older version is only looked at
        lost = f"<br><span style='color:{t['warn']}'>Not placed: its words are not in this copy</span>" if m.get("lost") else ""
        by = f", {html.escape(m['author'])}" if m.get("author") and m.get("other") else ""
        d = QTextDocument(); d.setDefaultFont(self.parent().font()); d.setDocumentMargin(8)
        d.setHtml(f"<div style='color:{t['text']}'><b>{NAME[m['kind']]}</b> <span style='color:{t['muted']}'>{html.escape(m['place'])}{by}</span>"
                  f"<br>{body}{lost}{acts}</div>")
        d.setTextWidth(wide)
        return d

    def paint(self, p, opt, i):
        t = D.tokens()
        from PySide6.QtGui import QColor
        from PySide6.QtWidgets import QStyle
        p.save()
        p.fillRect(opt.rect, QColor(t["accent_soft"] if opt.state & QStyle.State_Selected else t["surface"]))
        p.setPen(QColor(t["border_soft"])); p.drawLine(opt.rect.bottomLeft(), opt.rect.bottomRight())
        p.translate(opt.rect.topLeft())
        self.doc(i, opt.rect.width()).drawContents(p, QRectF(0, 0, opt.rect.width(), opt.rect.height()))
        p.restore()

    def sizeHint(self, _opt, i):
        w = self.parent().viewport().width()
        return QSize(w, int(self.doc(i, w).size().height()) + 1)

    def editorEvent(self, e, _model, opt, i):
        if e.type() == QEvent.MouseButtonRelease and e.button() == Qt.LeftButton:
            d = self.doc(i, opt.rect.width())             # held: its layout goes with it
            a = d.documentLayout().anchorAt(e.position() - opt.rect.topLeft().toPointF())
            if a:
                self.parent().act(a, i.data(Qt.UserRole)["id"])
                return True
        return False


class _List(QListWidget):
    def __init__(self, box):
        super().__init__()
        self.box = box
        self.setItemDelegate(_Row(self)); self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel); self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setAccessibleName("Redlines, in page order. Enter goes to one, F2 edits it, Delete takes it off.")
        self.setMouseTracking(True)

    def act(self, what, mid):
        (self.box.edit if what == "edit" else self.box.off).emit(mid)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.scheduleDelayedItemsLayout()

    def keyPressEvent(self, e):
        it = self.currentItem()
        mid = it.data(Qt.UserRole)["id"] if it is not None else ""
        if mid and e.key() == Qt.Key_F2:
            self.box.edit.emit(mid)
        elif mid and e.key() == Qt.Key_Delete:
            self.box.off.emit(mid)
        elif mid and e.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.box.went.emit(mid)
        else:
            super().keyPressEvent(e)


class MarkList(QFrame):
    went = Signal(str)
    edit = Signal(str)
    off = Signal(str)

    def __init__(self):
        super().__init__()
        self.setProperty("card", "true"); self.setFixedWidth(330)
        v = QVBoxLayout(self); v.setContentsMargins(1, 1, 1, 1); v.setSpacing(0)
        self.head = D.label("", "title"); self.head.setContentsMargins(12, 10, 12, 8); v.addWidget(self.head)
        self.none = D.label("No redlines yet. Select words on the page, or click between two words to add some.", "muted")
        self.none.setContentsMargins(12, 4, 12, 12); v.addWidget(self.none)
        self.list = _List(self); v.addWidget(self.list, 1)
        self.end = D.label(""); v.addWidget(self.end, 1)      # keeps the head at the top while there is no list
        self.list.itemClicked.connect(self._clicked)

    def _clicked(self, it):
        m = it.data(Qt.UserRole) if it is not None else None          # None: Take It Off made the list again under the click
        if m and not m.get("lost"):
            self.went.emit(m["id"])

    def fill(self, work, me="", kept=False):
        keep = self.current()
        rows = [{"id": str(r[RB.ID]), "kind": r[RB.MARK], "place": str(r[RB.PLACE] or ""), "words": str(r[RB.THEIRS] or ""), "new": str(r[RB.OURS] or ""),
                 "note": str(r[RB.ASKED] or ""), "author": str(r[RB.BY] or ""), "lost": True} for r in work.unplaced]
        rows += [dict(m, place=work.place(work.where(m))) for m in work.marks]
        self.list.blockSignals(True)
        self.list.clear()
        for m in rows:
            m["other"], m["kept"] = bool(me) and m["author"] != me, kept
            it = QListWidgetItem(); it.setData(Qt.UserRole, m)
            it.setData(Qt.AccessibleTextRole, f"{NAME[m['kind']]}, {m['place']}: {_cut(m['words'])} {_cut(m['new'] or m['note'])}")
            self.list.addItem(it)
        self.list.blockSignals(False)
        n = len(rows)
        self.head.setText(f"{n} redline{_pl(n)}")
        self.none.setVisible(not n); self.end.setVisible(not n); self.list.setVisible(bool(n))
        self.pick(keep)

    def items(self):
        return [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())]

    def current(self):
        it = self.list.currentItem()
        return it.data(Qt.UserRole)["id"] if it is not None else ""

    def pick(self, mid):
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.UserRole)["id"] == mid:
                self.list.setCurrentRow(i); self.list.scrollToItem(self.list.item(i))
                return True
        self.list.setCurrentRow(-1)
        return False
