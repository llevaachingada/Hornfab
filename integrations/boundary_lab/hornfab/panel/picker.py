"""The lists in the HornFab panel: a search box over rows with a small picture. Double-click or Enter picks one.

Plain Qt. A row is a dictionary: ``title``, ``lines``, ``picture`` (a file, or None), ``find`` (the words the search looks in),
``head`` (True for a heading) and ``why`` (the reason it can't be picked, or None).
"""
from pathlib import Path

from PySide6.QtCore import QAbstractListModel, QModelIndex, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPixmap
from PySide6.QtWidgets import QLabel, QLineEdit, QListView, QPushButton, QVBoxLayout, QWidget

PICTURE = 72


class Rows(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.all, self.shown, self.icons = [], [], {}
        empty = QPixmap(PICTURE, PICTURE)
        empty.fill(Qt.transparent)                         # a new pixmap holds whatever was in memory
        self.blank = QIcon(empty)

    def fill(self, rows):
        self.all, self.icons = rows, {}
        self.search("")

    def search(self, text):
        words, kept, head = text.lower().split(), [], None
        for r in self.all:
            if r.get("head"):
                head = r                                   # shown only when something under it is
            elif all(w in r["find"] for w in words):
                kept += [head, r] if head else [r]
                head = None
        self.beginResetModel()
        self.shown = kept
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):  # noqa: B008, N802 - Qt's own signature
        return 0 if parent.isValid() else len(self.shown)

    def flags(self, index):
        r = self.shown[index.row()]
        return Qt.NoItemFlags if r.get("head") else Qt.ItemIsEnabled | Qt.ItemIsSelectable

    def data(self, index, role=Qt.DisplayRole):
        r = self.shown[index.row()]
        if role == Qt.DisplayRole:
            return "\n".join([r["title"], *r.get("lines", ())])
        if role == Qt.ToolTipRole:
            return r.get("why") or "\n".join([r["title"], *r.get("lines", ())])
        if role == Qt.DecorationRole and not r.get("head"):
            return self.icon(r.get("picture"))
        if role == Qt.FontRole and r.get("head"):
            font = QFont()
            font.setBold(True)
            return font
        if role == Qt.ForegroundRole and r.get("why"):
            return QColor(128, 128, 128)
        if role == Qt.SizeHintRole:
            return QSize(0, 34 if r.get("head") else PICTURE + 8)
        return None

    def icon(self, path):
        """Read when a row comes on screen, kept from then on. A picture still being drawn is looked for again."""
        if not path:
            return self.blank
        if path not in self.icons:
            if not Path(path).is_file():
                return self.blank
            self.icons[path] = QIcon(path)
        return self.icons[path]


class Picker(QWidget):
    def __init__(self, hint, button, picked, refresh):
        super().__init__()
        self.picked = picked
        col = QVBoxLayout(self)
        self.box = QLineEdit()
        self.box.setPlaceholderText(hint)
        self.box.setAccessibleName(hint)
        self.box.setClearButtonEnabled(True)
        self.rows, self.list = Rows(self), QListView()
        self.list.setModel(self.rows)
        self.list.setIconSize(QSize(PICTURE, PICTURE))
        self.list.setVerticalScrollMode(QListView.ScrollPerPixel)
        self.list.setAccessibleName(button)
        self.note = QLabel("Getting the list from HornFab. The first time takes a little longer.")
        self.note.setWordWrap(True)
        self.use, self.again = QPushButton(button), QPushButton("Refresh")
        self.use.setEnabled(False)
        for w in (self.box, self.list, self.note, self.use, self.again):
            col.addWidget(w)
        self.box.textChanged.connect(self.search)
        self.box.returnPressed.connect(self.first)
        self.list.activated.connect(self.pick)             # double-click, or Enter
        self.list.selectionModel().currentChanged.connect(self.chosen)
        self.use.clicked.connect(lambda: self.pick(self.list.currentIndex()))
        self.again.clicked.connect(refresh)

    def fill(self, rows):
        at = self.list.verticalScrollBar().value()
        self.rows.fill(rows)
        self.search(self.box.text())
        self.list.verticalScrollBar().setValue(at)

    def search(self, text):
        self.rows.search(text)
        n = sum(1 for r in self.rows.shown if not r.get("head"))
        self.note.setText(f"{n} shown. Double-click one to load it." if n else "Nothing by that name. Try fewer letters.")
        self.use.setEnabled(False)

    def row(self, index):
        return self.rows.shown[index.row()] if index.isValid() and index.row() < len(self.rows.shown) else {}

    def chosen(self, index, _before=None):
        r = self.row(index)
        self.use.setEnabled(bool(r) and not r.get("head") and not r.get("why"))
        if r.get("why"):
            self.note.setText(r["why"])

    def pick(self, index):
        r = self.row(index)
        if r.get("why"):
            self.note.setText(r["why"])
        elif r and not r.get("head"):
            self.picked(r)

    def first(self):
        for i, r in enumerate(self.rows.shown):
            if not r.get("head") and not r.get("why"):
                self.list.setCurrentIndex(self.rows.index(i))
                return self.pick(self.rows.index(i))


def _day(iso):
    """``2026-12-16`` as ``16 December``."""
    from datetime import date
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%B}"


def horn_rows(got):
    """HornFab's list of horns as rows, the starred ones first, then by day."""
    def row(h):
        held, size = h.get("held"), h.get("size_mm")
        beam = f"{held[0]:.0f}° ±{held[1]:.1f} wide, {held[2]:.0f}° ±{held[3]:.1f} high" if held else "beam not stored for this goal's range"
        score = "no score" if h.get("score") is None else f"score {h['score']:.2f}"
        return {"title": ("★ " if h.get("star") else "") + str(h["name"]), "ask": {"run": h["run"], "design": h["design"]},
                "lines": [beam + (f", {size[0]} × {size[1]} × {size[2]} mm" if size else ""), f"{score} for {h['goal'] or 'its own goal'}, {h['day']}"],
                "picture": f"{got['pictures']}/{h['design']}.png", "find": f"{h['name']} {h['goal']} {h['design']} {h['day']}".lower()}
    def ready(h):
        return {"title": h["name"], "open": h["file"], "lines": [f"score {h['score']:.2f} for {h['goal']}", "already solved, opens with its plots drawn"],
                "picture": f"{got['pictures']}/{h['design']}.png", "find": f"{h['name']} {h['goal']} {h['design']} night {night['night']}".lower()}
    night = got.get("night")
    last = [{"title": f"From the night of {_day(night['night'])}, best first", "head": True}, *map(ready, night["horns"])] if night else []
    stars, rest = ([h for h in got["horns"] if bool(h.get("star")) == s] for s in (True, False))
    out = last + [{"title": "Starred", "head": True}, *map(row, stars)] if stars else last
    return [*out, {"title": "Newest first, the best horn of each run", "head": True}, *map(row, rest)]


def type_rows(got):
    out, group = [], None
    for t in got["types"]:
        if t["group"] != group:
            group = t["group"]
            out.append({"title": group, "head": True})
        why = t.get("why")
        out.append({"title": t["name"], "lines": ["Can't be used here yet"] if why else [], "ask": {"type": t["id"]}, "why": why,
                    "picture": f"{got['pictures']}/type_{t['id']}.png", "find": f"{t['name']} {group} {t['id']}".lower()})
    return out
