"""store.py のテスト。ファイル I/O は unittest.mock で模倣する。"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from unittest import mock

from announce_gui.models import AnnounceContent
from announce_gui.store import AnnounceStore


def make_content(title: str = "タイトル") -> AnnounceContent:
    return AnnounceContent(Title=title, ShortTitle="短縮", Bio="サブ", Body="本文")


def test_languages_and_json_files(tmp_path: Path) -> None:
    store = AnnounceStore(tmp_path)
    (tmp_path / "Japanese").mkdir()
    (tmp_path / "English").mkdir()
    (tmp_path / "Japanese" / "20260117T130000.json").write_text("{}", encoding="utf-8")
    (tmp_path / "Japanese" / "20260101T000000.json").write_text("{}", encoding="utf-8")
    (tmp_path / "English" / "20260117T130000.json").write_text("{}", encoding="utf-8")
    (tmp_path / "empty").mkdir()
    assert store.languages() == ["English", "Japanese"]
    names = [p.name for p in store.json_files("Japanese")]
    # 新しい順
    assert names == ["20260117T130000.json", "20260101T000000.json"]


def test_load_file_parses(tmp_path: Path) -> None:
    store = AnnounceStore(tmp_path)
    path = tmp_path / "20260117T130000.json"
    with mock.patch("announce_gui.store.read_text", return_value=make_content().to_json_text()):
        announce = store.load_file(path, "Japanese")
    assert announce.loaded
    assert announce.dt == datetime(2026, 1, 17, 13, 0, 0)
    assert announce.content is not None and announce.content.Title == "タイトル"


def test_load_file_reports_bad_name(tmp_path: Path) -> None:
    store = AnnounceStore(tmp_path)
    announce = store.load_file(tmp_path / "not-a-date.json", "Japanese")
    assert not announce.loaded
    assert announce.dt is None
    assert announce.error is not None


def test_load_file_reports_bad_json(tmp_path: Path) -> None:
    store = AnnounceStore(tmp_path)
    path = tmp_path / "20260117T130000.json"
    with mock.patch("announce_gui.store.read_text", return_value="{ broken"):
        announce = store.load_file(path, "Japanese")
    assert not announce.loaded
    assert announce.error is not None


def test_read_all_info_empty_when_missing(tmp_path: Path) -> None:
    store = AnnounceStore(tmp_path)
    assert store.read_all_info() == []


def test_read_all_info_parses(tmp_path: Path) -> None:
    store = AnnounceStore(tmp_path)
    raw = json.dumps(["2026-01-17T13:00:00", "bad", 42, "2026-01-01T00:00:00"])
    with (
        mock.patch.object(Path, "exists", return_value=True),
        mock.patch("announce_gui.store.read_text", return_value=raw),
    ):
        result = store.read_all_info()
    assert result == [datetime(2026, 1, 1, 0, 0), datetime(2026, 1, 17, 13, 0, 0)]


def test_save_calls_write_and_regenerates(tmp_path: Path) -> None:
    store = AnnounceStore(tmp_path / "Announce")
    target = store.path_for("Japanese", datetime(2026, 1, 17, 13))
    assert target.name == "20260117T130000.json"
    written: list[tuple[Path, str]] = []

    def fake_write(path: Path, text: str) -> None:
        written.append((path, text))

    with mock.patch("announce_gui.store.write_text", side_effect=fake_write):
        result = store.save("Japanese", datetime(2026, 1, 17, 13), make_content())
    assert result == target
    # 本体 + allInfo.json の 2 回書き込まれる
    assert written[0][0] == target
    assert written[1][0].name == "allInfo.json"
    assert "2026-01-17T13:00:00" in written[1][1]


def test_save_rename_removes_previous(tmp_path: Path) -> None:
    store = AnnounceStore(tmp_path / "Announce")
    old = store.path_for("Japanese", datetime(2026, 1, 1, 0))
    removed: list[Path] = []
    with (
        mock.patch("announce_gui.store.write_text"),
        mock.patch("announce_gui.store.remove_file", side_effect=removed.append),
    ):
        store.save("Japanese", datetime(2026, 1, 2, 0), make_content(), previous=old)
    assert removed == [old]


def test_save_same_target_keeps_previous(tmp_path: Path) -> None:
    store = AnnounceStore(tmp_path / "Announce")
    same = store.path_for("Japanese", datetime(2026, 1, 1, 0))
    with (
        mock.patch("announce_gui.store.write_text"),
        mock.patch("announce_gui.store.remove_file") as remove_mock,
    ):
        store.save("Japanese", datetime(2026, 1, 1, 0), make_content(), previous=same)
    remove_mock.assert_not_called()


def test_delete_removes_file(tmp_path: Path) -> None:
    store = AnnounceStore(tmp_path / "Announce")
    path = store.path_for("Japanese", datetime(2026, 1, 17, 13))
    announce = store.load_file(path, "Japanese")
    with (
        mock.patch("announce_gui.store.remove_file") as remove_mock,
        mock.patch("announce_gui.store.write_text"),
    ):
        store.delete(announce)
    remove_mock.assert_called_once_with(path)


def test_save_then_list_roundtrip_real_fs(announce_root: Path) -> None:
    store = AnnounceStore(announce_root)
    files = store.list_announces("Japanese")
    assert [f.name for f in files] == ["20260117T130000.json", "20260101T000000.json"]
    assert all(f.loaded for f in files)
    all_info = json.loads((announce_root / "allInfo.json").read_text(encoding="utf-8"))
    assert all_info == ["2026-01-01T00:00:00", "2026-01-17T13:00:00"]
