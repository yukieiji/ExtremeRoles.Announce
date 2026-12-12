"""GUI スモークテスト (オフスクリーン)。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QDateTime
from PySide6.QtWidgets import QMessageBox

from announce_gui.gui.main_window import _DATE_ROLE, MainWindow
from announce_gui.store import AnnounceStore
from conftest import SAMPLE_TITLE


def make_window(announce_root: Path) -> MainWindow:
    return MainWindow(AnnounceStore(announce_root))


def test_list_and_selection(qapp: object, announce_root: Path) -> None:
    win = make_window(announce_root)
    try:
        assert win.list_widget.count() == 2
        assert win.list_widget.item(0).data(_DATE_ROLE) == "2026年01月17日"
        # 最初の行が選択され、編集欄とプレビューに反映されている
        assert win.editor.values()["Title"] == SAMPLE_TITLE
        html = win.preview.body_label.text()
        assert "本音" in html
        assert "https://example.com/form" in html
    finally:
        win.deleteLater()


def test_editor_updates_preview(qapp: object, announce_root: Path) -> None:
    win = make_window(announce_root)
    try:
        win.editor.body_edit.setPlainText("テスト<b>太字</b>です")
        win._update_preview()
        html = win.preview.body_label.text()
        assert "太字" in html
        assert win.editor.validation_list.count() == 0
    finally:
        win.deleteLater()


def test_invalid_tag_shows_warning(qapp: object, announce_root: Path) -> None:
    win = make_window(announce_root)
    try:
        win.editor.body_edit.setPlainText("閉じない<b>本文")
        win._update_preview()
        items = [
            win.editor.validation_list.item(i).text()
            for i in range(win.editor.validation_list.count())
        ]
        assert any("<b>" in item for item in items)
    finally:
        win.deleteLater()


def test_insert_tag_button(qapp: object, announce_root: Path) -> None:
    win = make_window(announce_root)
    try:
        win.editor.body_edit.setPlainText("")
        win.editor.insert_tag("<b>", "</b>", "太字")
        assert win.editor.body_edit_text() == "<b>太字</b>"
    finally:
        win.deleteLater()


def test_save_renames_and_updates_allinfo(qapp: object, announce_root: Path) -> None:
    win = make_window(announce_root)
    try:
        assert win.list_widget.count() == 2
        old_path = announce_root / "Japanese" / "20260117T130000.json"
        assert old_path.exists()
        # 日時を変更して保存 → ファイル名も変わる (リネーム)
        win.editor.dt_edit.setDateTime(QDateTime(2026, 2, 1, 20, 30, 0))
        win._save()
        new_path = announce_root / "Japanese" / "20260201T203000.json"
        assert new_path.exists()
        assert not old_path.exists()
        all_info = (announce_root / "allInfo.json").read_text(encoding="utf-8")
        assert "2026-02-01T20:30:00" in all_info
    finally:
        win.deleteLater()


def test_delete_with_confirmed_dialog(qapp: object, announce_root: Path) -> None:
    win = make_window(announce_root)
    try:
        path = announce_root / "Japanese" / "20260117T130000.json"
        assert path.exists()
        with mock.patch.object(
            QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes
        ):
            win._delete_announce()
        assert not path.exists()
        assert win.list_widget.count() == 1
        all_info = (announce_root / "allInfo.json").read_text(encoding="utf-8")
        assert "2026-01-17T13:00:00" not in all_info
    finally:
        win.deleteLater()


def test_delete_cancelled_keeps_file(qapp: object, announce_root: Path) -> None:
    win = make_window(announce_root)
    try:
        path = announce_root / "Japanese" / "20260117T130000.json"
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            win._delete_announce()
        assert path.exists()
    finally:
        win.deleteLater()


def test_new_announce_clears_editor(qapp: object, announce_root: Path) -> None:
    win = make_window(announce_root)
    try:
        win._new_announce()
        assert win.editor.values()["Title"] == ""
        assert win.current_file is None
        # dt は現在日時 (~ 現在から数分以内)
        assert abs((win.editor.current_datetime() - datetime.now()).total_seconds()) < 300
    finally:
        win.deleteLater()
