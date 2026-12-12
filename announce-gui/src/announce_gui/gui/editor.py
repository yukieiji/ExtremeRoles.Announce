"""編集パネル: Announce JSON の各フィールドを入力し、TMP タグの挿入補助を提供する。"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QDateTime, Qt, Signal
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QDateTimeEdit,
    QGridLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

#: ラベル, 開始タグ, 閉じタグ, プレースホルダ (閉じタグなしは単独挿入)
TAG_BUTTONS: tuple[tuple[str, str, str, str], ...] = (
    ("B", "<b>", "</b>", "太字"),
    ("I", "<i>", "</i>", "斜体"),
    ("U", "<u>", "</u>", "下線"),
    ("S", "<s>", "</s>", "取り消し線"),
    ("赤", "<color=#FF4040>", "</color>", "赤文字"),
    ("青", "<color=#4C9AFF>", "</color>", "青文字"),
    ("小", "<size=80%>", "</size>", "小さく"),
    ("大", "<size=125%>", "</size>", "大きく"),
    ("中央", '<align="center">', "</align>", "中央揃え"),
    ("右", '<align="right">', "</align>", "右揃え"),
    ("左", '<align="left">', "</align>", "左揃え"),
    ("リンク", '<link="https://example.com">', "</link>", "こちら"),
    ("<br>", "<br>", "", ""),
    ("<noparse>", "<noparse>", "</noparse>", "解釈させない文字列"),
)

_TAG_BUTTONS_PER_ROW = 7

_FIELD_LABELS: tuple[tuple[str, str], ...] = (
    ("Title", "Title (タイトル)"),
    ("ShortTitle", "ShortTitle (一覧表示)"),
    ("Bio", "Bio (サブタイトル)"),
)


class EditorPanel(QWidget):
    """Announce 1 件分の編集 UI。"""

    #: いずれかのフィールドが編集された
    changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._loading = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(6)
        layout.addLayout(grid)

        grid.addWidget(QLabel("日時 (ファイル名)"), 0, 0)
        self.dt_edit = QDateTimeEdit()
        self.dt_edit.setCalendarPopup(True)
        self.dt_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        grid.addWidget(self.dt_edit, 0, 1)
        self.file_label = QLabel("")
        self.file_label.setStyleSheet("color: #b8c0c2;")
        grid.addWidget(self.file_label, 0, 2)

        self._inputs: dict[str, QLineEdit] = {}
        for row, (key, label) in enumerate(_FIELD_LABELS, start=1):
            grid.addWidget(QLabel(label), row, 0)
            edit = QLineEdit()
            edit.setObjectName(key)
            self._inputs[key] = edit
            grid.addWidget(edit, row, 1, 1, 2)

        layout.addWidget(QLabel("Body (本文 / TextMeshPro リッチテキスト)"))

        tag_grid = QGridLayout()
        tag_grid.setSpacing(4)
        layout.addLayout(tag_grid)
        for index, (text, open_tag, close_tag, placeholder) in enumerate(TAG_BUTTONS):
            button = QPushButton(text)
            button.setToolTip(f"{open_tag} ... {close_tag}".strip())
            button.clicked.connect(
                lambda _=False, o=open_tag, c=close_tag, p=placeholder: self.insert_tag(o, c, p)
            )
            tag_grid.addWidget(button, index // _TAG_BUTTONS_PER_ROW, index % _TAG_BUTTONS_PER_ROW)

        self.body_edit = QPlainTextEdit()
        self.body_edit.setObjectName("bodyEdit")
        font = QFont("Consolas")
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.body_edit.setFont(font)
        self.body_edit.setPlaceholderText(
            "Body 本文を入力 (例: こんにちは <b>ExtremeRoles</b> です)"
        )
        layout.addWidget(self.body_edit, stretch=1)

        layout.addWidget(QLabel("検証 / TMP タグの警告"))
        self.validation_list = QListWidget()
        self.validation_list.setObjectName("validationList")
        self.validation_list.setMaximumHeight(96)
        layout.addWidget(self.validation_list)

        for edit in self._inputs.values():
            edit.textChanged.connect(self._on_changed)
        self.body_edit.textChanged.connect(self._on_changed)
        self.dt_edit.dateTimeChanged.connect(self._on_changed)

    # ------------------------------------------------------------------
    def _on_changed(self, *_args: object) -> None:
        if not self._loading:
            self.changed.emit()

    def set_content(self, dt: datetime, content: dict[str, str] | None) -> None:
        """フィールドへ値を流し込む (change シグナルは発火しない)。"""
        self._loading = True
        try:
            self.dt_edit.setDateTime(
                QDateTime(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)
            )
            values = content or {"Title": "", "ShortTitle": "", "Bio": "", "Body": ""}
            for key, edit in self._inputs.items():
                edit.setText(values.get(key, ""))
            self.body_edit.setPlainText(values.get("Body", ""))
        finally:
            self._loading = False

    def values(self) -> dict[str, str]:
        """現在の入力値 (JSON フィールド名の dict)。"""
        data = {key: edit.text() for key, edit in self._inputs.items()}
        data["Body"] = self.body_edit.toPlainText()
        return data

    def current_datetime(self) -> datetime:
        """編集されている日時 (ファイル名用、naive)。"""
        value = self.dt_edit.dateTime().toPython()
        assert isinstance(value, datetime)
        return value

    def set_file_label(self, text: str) -> None:
        self.file_label.setText(text)

    def set_problems(self, problems: list[str]) -> None:
        self.validation_list.clear()
        self.validation_list.addItems(problems)

    def body_edit_text(self) -> str:
        return self.body_edit.toPlainText()

    # ------------------------------------------------------------------
    def insert_tag(self, open_tag: str, close_tag: str, placeholder: str) -> None:
        """カーソル位置 (選択範囲) に TMP タグを挿入する。"""
        cursor = self.body_edit.textCursor()
        selected = cursor.selectedText()
        cursor.beginEditBlock()
        cursor.removeSelectedText()
        start = cursor.position()
        if not close_tag:
            cursor.insertText(open_tag)
        else:
            inner = selected if selected else placeholder
            cursor.insertText(f"{open_tag}{inner}{close_tag}")
            if not selected:
                cursor.setPosition(start + len(open_tag))
                cursor.setPosition(
                    start + len(open_tag) + len(inner), QTextCursor.MoveMode.KeepAnchor
                )
        cursor.endEditBlock()
        self.body_edit.setFocus(Qt.FocusReason.OtherFocusReason)
