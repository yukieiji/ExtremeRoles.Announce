"""メインウィンドウ: Announce 一覧 + 編集パネル + プレビューパネル。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QRect, QSize, Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QCloseEvent,
    QColor,
    QFont,
    QKeySequence,
    QPainter,
)
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListView,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
)

from announce_gui import datetimes
from announce_gui.gui import theme
from announce_gui.gui.editor import EditorPanel
from announce_gui.gui.preview import PreviewPanel
from announce_gui.models import AnnounceContent
from announce_gui.store import AnnounceFile, AnnounceStore
from announce_gui.tmp import tmp_to_plain

_DATE_ROLE = Qt.ItemDataRole.UserRole
_SHORT_ROLE = Qt.ItemDataRole.UserRole + 1
_FILE_ROLE = Qt.ItemDataRole.UserRole + 2


class AnnounceItemDelegate(QStyledItemDelegate):
    """ゲーム内一覧風のアイテム描画 (日付 + ShortTitle の中央揃え)。"""

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        rect = option.rect
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        painter.save()
        painter.fillRect(rect, QColor(theme.GAME_LIST_SELECTED if selected else theme.GAME_LIST_BG))
        painter.setPen(QColor(theme.GAME_LIST_LINE))
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())

        date_font = QFont()
        date_font.setPixelSize(12)
        title_font = QFont()
        title_font.setPixelSize(16)
        title_font.setWeight(QFont.Weight.DemiBold)

        inner_width = rect.width() - 16
        y = rect.top() + 10
        painter.setFont(date_font)
        painter.setPen(QColor(theme.GAME_LIST_DATE))
        painter.drawText(
            QRect(rect.left() + 8, y, inner_width, date_font.pixelSize() + 6),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            str(index.data(_DATE_ROLE) or ""),
        )
        y += date_font.pixelSize() + 12

        painter.setFont(title_font)
        painter.setPen(QColor(theme.GAME_LIST_TEXT))
        metrics = painter.fontMetrics()
        lines = [line for line in str(index.data(_SHORT_ROLE) or "").split("\n") if line]
        for line in lines:
            elided = metrics.elidedText(line, Qt.TextElideMode.ElideRight, inner_width)
            painter.drawText(
                QRect(rect.left() + 8, y, inner_width, metrics.height()),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                elided,
            )
            y += metrics.height() + 2
        painter.restore()

    def sizeHint(
        self, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex
    ) -> QSize:
        view = self.parent()
        width = view.viewport().width() if isinstance(view, QListView) else 240
        return QSize(width, 84)


class MainWindow(QMainWindow):
    """ExtremeRoles Announce 編集ツール本体。"""

    def __init__(self, store: AnnounceStore, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.store = store
        self._current: AnnounceFile | None = None
        self._dirty = False
        self._updating = False

        self.setWindowTitle("ExtremeRoles Announce Editor")
        self._build_toolbar()

        central = QWidget()
        central.setObjectName("central")
        central_layout = QVBoxLayout(central)
        central_layout.setContentsMargins(6, 6, 6, 6)
        self.setCentralWidget(central)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        central_layout.addWidget(splitter)

        # --- 左: 一覧 ---
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        lang_row = QHBoxLayout()
        lang_row.addWidget(QLabel("言語"))
        self.lang_combo = QComboBox()
        lang_row.addWidget(self.lang_combo, stretch=1)
        left_layout.addLayout(lang_row)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("announceList")
        self.list_widget.setViewMode(QListView.ViewMode.ListMode)
        self.list_widget.setUniformItemSizes(True)
        self.list_widget.setSelectionMode(QListView.SelectionMode.SingleSelection)
        self.list_widget.setItemDelegate(AnnounceItemDelegate(self.list_widget))
        left_layout.addWidget(self.list_widget, stretch=1)
        splitter.addWidget(left)

        # --- 中: 編集 ---
        self.editor = EditorPanel()
        splitter.addWidget(self.editor)

        # --- 右: プレビュー ---
        self.preview = PreviewPanel()
        splitter.addWidget(self.preview)

        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 1)
        splitter.setSizes([260, 520, 580])

        # --- シグナル ---
        self.list_widget.currentItemChanged.connect(self._on_selection_changed)
        self.lang_combo.currentTextChanged.connect(self._on_language_changed)
        self.editor.changed.connect(self._on_editor_changed)

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(250)
        self._debounce.timeout.connect(self._update_preview)

        self.statusBar().showMessage(str(store.root))
        self._reload_all()

    # ------------------------------------------------------------------
    # ツールバー
    # ------------------------------------------------------------------
    def _build_toolbar(self) -> None:
        toolbar = self.addToolBar("main")
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        toolbar.setMovable(False)

        def add(text: str, slot: Any, shortcut: str | None = None) -> QAction:
            action = QAction(text, self)
            if shortcut:
                action.setShortcut(QKeySequence(shortcut))
            action.triggered.connect(slot)
            toolbar.addAction(action)
            return action

        add("フォルダを開く", self._open_folder)
        toolbar.addSeparator()
        add("新規", self._new_announce, "Ctrl+N")
        add("複製", self._duplicate_announce, "Ctrl+D")
        add("保存", self._save, "Ctrl+S")
        add("削除", self._delete_announce, "Del")
        toolbar.addSeparator()
        add("allInfo 再生成", self._regenerate_all_info)
        add("再読み込み", self._reload_all, "F5")

    # ------------------------------------------------------------------
    # 一覧 / 選択
    # ------------------------------------------------------------------
    @property
    def current_file(self) -> AnnounceFile | None:
        return self._current

    def _current_lang(self) -> str:
        return self.lang_combo.currentText() or "Japanese"

    def _reload_all(self, *_args: object) -> None:
        self._updating = True
        try:
            languages = self.store.languages() or ["Japanese"]
            previous = self.lang_combo.currentText()
            self.lang_combo.blockSignals(True)
            self.lang_combo.clear()
            self.lang_combo.addItems(languages)
            if previous in languages:
                self.lang_combo.setCurrentText(previous)
            self.lang_combo.blockSignals(False)
            self._reload_list()
        finally:
            self._updating = False

    def _reload_list(self, keep_path: Path | None = None) -> None:
        lang = self._current_lang()
        self._updating = True
        try:
            self.list_widget.clear()
            for announce in self.store.list_announces(lang):
                dt = announce.dt
                if dt is None:
                    date_text = announce.name
                    short_text = "(不正なファイル名)"
                else:
                    date_text = datetimes.format_game_date(dt)
                    short_text = (
                        tmp_to_plain(announce.content.ShortTitle, br="\n")
                        if announce.content is not None
                        else "(読み込みエラー)"
                    )
                item = QListWidgetItem()
                item.setData(_DATE_ROLE, date_text)
                item.setData(_SHORT_ROLE, short_text)
                item.setData(_FILE_ROLE, announce)
                if announce.error:
                    item.setToolTip(announce.error)
                self.list_widget.addItem(item)
            if self.list_widget.count() > 0:
                if keep_path is not None and self.select_file(keep_path):
                    pass
                else:
                    self.list_widget.setCurrentRow(0)
                # _updating 中は選択シグナルが無視されるため、明示的に反映する
                self._load_current_from_list()
            else:
                self._load_announce(None)
        finally:
            self._updating = False

    def _load_current_from_list(self) -> None:
        item = self.list_widget.currentItem()
        if item is None:
            self._load_announce(None)
            return
        data = item.data(_FILE_ROLE)
        if isinstance(data, AnnounceFile):
            self._load_announce(data)

    def _on_language_changed(self, _text: str) -> None:
        if not self._updating:
            self._reload_list()

    def _on_selection_changed(
        self, current: QListWidgetItem | None, _previous: QListWidgetItem | None
    ) -> None:
        if self._updating or current is None:
            return
        data = current.data(_FILE_ROLE)
        if isinstance(data, AnnounceFile):
            self._load_announce(data)

    def select_file(self, path: Path) -> bool:
        """指定パスのアイテムを選択する (保存後の追従用)。"""
        for row in range(self.list_widget.count()):
            data = self.list_widget.item(row).data(_FILE_ROLE)
            if isinstance(data, AnnounceFile) and data.path == path:
                self.list_widget.setCurrentRow(row)
                return True
        return False

    # ------------------------------------------------------------------
    # 編集 <-> プレビュー
    # ------------------------------------------------------------------
    def _load_announce(self, announce: AnnounceFile | None) -> None:
        self._current = announce
        if announce is None:
            self.editor.set_content(datetime.now(), None)
            self.editor.set_file_label("(新規 / 未保存)")
            self.preview.set_content(None, None)
            self.editor.set_problems([])
            self._dirty = False
            return
        dt = announce.dt or datetime.now()
        values = announce.content.as_dict() if announce.content else None
        self.editor.set_content(dt, values)
        self.editor.set_file_label(f"{announce.lang}/{announce.name}")
        problems: list[str] = []
        if announce.error:
            problems.append(f"読み込みエラー: {announce.error}")
        warnings = self.preview.set_content(dt, announce.content)
        problems.extend(f"警告: {w}" for w in warnings)
        self.editor.set_problems(problems)
        self._dirty = False

    def _on_editor_changed(self) -> None:
        self._dirty = True
        self._debounce.start()

    def _validated_content(self) -> AnnounceContent | None:
        try:
            return AnnounceContent.model_validate(self.editor.values())
        except ValidationError as exc:
            problems = [f"エラー: {message}" for message in _pydantic_messages(exc)]
            self.editor.set_problems(problems)
            return None

    def _update_preview(self) -> None:
        """編集中の内容を即時プレビューする (入力が不正なら最後の正常表示を維持)。"""
        content = self._validated_content()
        if content is None:
            return
        dt = self.editor.current_datetime()
        warnings = self.preview.set_content(dt, content)
        self.editor.set_problems([f"警告: {w}" for w in warnings])

    # ------------------------------------------------------------------
    # アクション
    # ------------------------------------------------------------------
    def _new_announce(self) -> None:
        if not self._confirm_discard():
            return
        self.list_widget.clearSelection()
        self._current = None
        self.editor.set_content(datetime.now(), None)
        self.editor.set_file_label("(新規 / 未保存)")
        self.preview.set_content(None, None)
        self.editor.set_problems([])
        self._dirty = False

    def _duplicate_announce(self) -> None:
        item = self.list_widget.currentItem()
        data = item.data(_FILE_ROLE) if item is not None else None
        if not isinstance(data, AnnounceFile) or data.content is None:
            self.statusBar().showMessage("複製できる Announce が選択されていません", 4000)
            return
        if not self._confirm_discard():
            return
        self.list_widget.clearSelection()
        self._current = None
        self.editor.set_content(datetime.now(), data.content.as_dict())
        self.editor.set_file_label("(複製 / 未保存)")
        self._update_preview()
        self._dirty = True

    def _save(self) -> None:
        content = self._validated_content()
        if content is None:
            self.statusBar().showMessage("検証エラーがあるため保存できません", 5000)
            return
        dt = self.editor.current_datetime()
        lang = self._current.lang if self._current is not None else self._current_lang()
        target = self.store.path_for(lang, dt)
        if target.exists() and (self._current is None or self._current.path != target):
            answer = QMessageBox.question(
                self,
                "確認",
                f"同じ日時のファイルが既に存在します:\n{target.name}\n上書きしますか？",
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        previous = self._current.path if self._current is not None else None
        try:
            path = self.store.save(lang, dt, content, previous=previous)
        except OSError as exc:
            QMessageBox.critical(self, "保存に失敗", str(exc))
            return
        self._dirty = False
        self._reload_list(keep_path=path)
        self.statusBar().showMessage(f"保存しました: {path}", 5000)

    def _delete_announce(self) -> None:
        item = self.list_widget.currentItem()
        data = item.data(_FILE_ROLE) if item is not None else None
        if not isinstance(data, AnnounceFile):
            return
        answer = QMessageBox.question(
            self,
            "確認",
            f"この Announce を削除しますか？\n{data.lang}/{data.name}",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.store.delete(data)
        except OSError as exc:
            QMessageBox.critical(self, "削除に失敗", str(exc))
            return
        self._reload_list()
        self.statusBar().showMessage(f"削除しました: {data.name}", 5000)

    def _regenerate_all_info(self) -> None:
        stamps = self.store.regenerate_all_info()
        QMessageBox.information(self, "allInfo.json", f"{len(stamps)} 件の日時を書き出しました。")
        self.statusBar().showMessage(f"allInfo.json を再生成しました ({len(stamps)} 件)", 5000)

    def _open_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Announce ディレクトリを選択", str(self.store.root)
        )
        if not chosen:
            return
        self.store = AnnounceStore(Path(chosen))
        self.statusBar().showMessage(chosen)
        self._reload_all()

    # ------------------------------------------------------------------
    def _confirm_discard(self) -> bool:
        if not self._dirty:
            return True
        answer = QMessageBox.question(
            self,
            "確認",
            "保存していない変更があります。変更を破棄しますか？",
        )
        return answer == QMessageBox.StandardButton.Yes

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self._confirm_discard():
            event.ignore()
            return
        super().closeEvent(event)


def _pydantic_messages(exc: ValidationError) -> list[str]:
    messages: list[str] = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", ())) or "内容"
        messages.append(f"{loc}: {err.get('msg', '')}")
    return messages
