"""Announce リポジトリ (Announce ディレクトリ) の読み書き管理。

レイアウト::

    Announce/
        allInfo.json          # ["2026-01-17T13:00:00", ...] 全告知の日時の一覧
        Japanese/
            20260117T130000.json
            ...
        English/              # 多言語対応 (サブディレクトリ = 言語)
            ...
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from announce_gui import datetimes
from announce_gui.models import AnnounceContent, AnnounceFormatError

ALL_INFO_NAME = "allInfo.json"

#: 言語ディレクトリとして扱わない名前
_SKIPPED_DIRS = frozenset({".git", "__pycache__"})


def read_text(path: Path) -> str:
    """テキスト読み込み (テストではここをモックする)。"""
    return path.read_text(encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    """テキスト書き込み。親ディレクトリがなければ作る (テストではここをモックする)。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def remove_file(path: Path) -> None:
    """ファイル削除。存在しなくてもエラーにしない (テストではここをモックする)。"""
    path.unlink(missing_ok=True)


@dataclass
class AnnounceFile:
    """1 件の Announce JSON ファイル。"""

    path: Path
    lang: str
    dt: datetime | None
    content: AnnounceContent | None
    error: str | None

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def loaded(self) -> bool:
        return self.error is None and self.content is not None


class AnnounceStore:
    """Announce ルートディレクトリを操作するストア。"""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    # ------------------------------------------------------------------
    # 一覧
    # ------------------------------------------------------------------
    def languages(self) -> list[str]:
        """言語ディレクトリ (JSON を 1 つ以上含むサブディレクトリ) の一覧。"""
        if not self.root.is_dir():
            return []
        names: list[str] = []
        for child in sorted(self.root.iterdir(), key=lambda p: p.name):
            if not child.is_dir() or child.name in _SKIPPED_DIRS or child.name.startswith("."):
                continue
            if any(child.glob("*.json")):
                names.append(child.name)
        return names

    def json_files(self, lang: str) -> list[Path]:
        """指定言語ディレクトリの全 JSON ファイル (ファイル名の日時の新しい順)。"""
        lang_dir = self.root / lang
        if not lang_dir.is_dir():
            return []

        def sort_key(path: Path) -> tuple[int, str]:
            try:
                return (0, datetimes.parse_filename_stem(path.stem).isoformat())
            except ValueError:
                return (1, path.name)

        return sorted(lang_dir.glob("*.json"), key=sort_key, reverse=True)

    def load_file(self, path: Path, lang: str) -> AnnounceFile:
        """1 ファイルを読み込み、内容と日時を検証付きで返す。"""
        dt: datetime | None = None
        try:
            dt = datetimes.parse_filename_stem(path.stem)
        except ValueError as exc:
            return AnnounceFile(path=path, lang=lang, dt=None, content=None, error=str(exc))
        try:
            content = AnnounceContent.from_json_text(read_text(path))
        except (AnnounceFormatError, OSError) as exc:
            return AnnounceFile(path=path, lang=lang, dt=dt, content=None, error=str(exc))
        return AnnounceFile(path=path, lang=lang, dt=dt, content=content, error=None)

    def list_announces(self, lang: str) -> list[AnnounceFile]:
        """指定言語の全 Announce を読み込む (新しい順)。"""
        return [self.load_file(path, lang) for path in self.json_files(lang)]

    # ------------------------------------------------------------------
    # allInfo.json
    # ------------------------------------------------------------------
    def path_for(self, lang: str, dt: datetime) -> Path:
        """指定日時の Announce ファイルの想定パス。"""
        return self.root / lang / f"{datetimes.filename_stem(dt)}.json"

    def all_info_path(self) -> Path:
        return self.root / ALL_INFO_NAME

    def read_all_info(self) -> list[datetime]:
        """allInfo.json を読む。存在しない / 不正な場合は空リスト。"""
        path = self.all_info_path()
        if not path.exists():
            return []
        try:
            raw = json.loads(read_text(path))
        except (OSError, json.JSONDecodeError):
            return []
        if not isinstance(raw, list):
            return []
        result: list[datetime] = []
        for item in raw:
            if not isinstance(item, str):
                continue
            try:
                result.append(datetimes.from_allinfo(item))
            except ValueError:
                continue
        return sorted(result)

    def regenerate_all_info(self) -> list[datetime]:
        """全言語ディレクトリのファイル名から allInfo.json を再生成する。"""
        stamps: set[datetime] = set()
        for lang in self.languages():
            for path in self.json_files(lang):
                try:
                    stamps.add(datetimes.parse_filename_stem(path.stem))
                except ValueError:
                    continue
        ordered = sorted(stamps)
        payload = json.dumps(
            [datetimes.to_allinfo(dt) for dt in ordered], ensure_ascii=False, indent=4
        )
        write_text(self.all_info_path(), payload)
        return ordered

    # ------------------------------------------------------------------
    # 作成 / 更新 / 削除
    # ------------------------------------------------------------------
    def _write_all_info(self, stamps: set[datetime]) -> list[datetime]:
        ordered = sorted(stamps)
        payload = json.dumps(
            [datetimes.to_allinfo(dt) for dt in ordered], ensure_ascii=False, indent=4
        )
        write_text(self.all_info_path(), payload)
        return ordered

    def _stamp_exists_anywhere(self, dt: datetime) -> bool:
        """全言語ディレクトリに指定日時の Announce ファイルが残っているか。"""
        for lang in self.languages():
            for path in self.json_files(lang):
                try:
                    if datetimes.parse_filename_stem(path.stem) == dt:
                        return True
                except ValueError:
                    continue
        return False

    def update_all_info(
        self,
        *,
        added: datetime | None = None,
        removed: datetime | None = None,
    ) -> list[datetime]:
        """既存 allInfo に日時を 1 つ追加 / 削除して書き戻す (他言語で生存中なら削除しない)。"""
        entries = set(self.read_all_info())
        if added is not None:
            entries.add(added)
        if removed is not None and removed != added and not self._stamp_exists_anywhere(removed):
            entries.discard(removed)
        return self._write_all_info(entries)

    def save(
        self,
        lang: str,
        dt: datetime,
        content: AnnounceContent,
        *,
        previous: Path | None = None,
    ) -> Path:
        """指定日時の Announce ファイルを保存し、allInfo.json を更新する。

        ``previous`` (リネーム元の既存パス) を渡すと、保存後に削除する。
        """
        target = self.path_for(lang, dt)
        write_text(target, content.to_json_text())
        removed: datetime | None = None
        if previous is not None and previous != target:
            remove_file(previous)
            try:
                removed = datetimes.parse_filename_stem(previous.stem)
            except ValueError:
                removed = None
        self.update_all_info(added=dt, removed=removed)
        return target

    def delete(self, file: AnnounceFile) -> None:
        """Announce ファイルを削除し、allInfo.json を更新する。"""
        remove_file(file.path)
        self.update_all_info(removed=file.dt)
