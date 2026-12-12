"""Announce ファイル名 / allInfo.json の日時文字列の相互変換。

- 個々の Announce ファイル名: ``20260117T130000.json`` (YYYYMMDDTHHMMSS)
- allInfo.json の要素: ``2026-01-17T13:00:00`` (ISO 形式、秒まで)
"""

from __future__ import annotations

import re
from datetime import datetime

FILENAME_STEM_RE = re.compile(r"^\d{8}T\d{6}$")
ALLINFO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")

_ALLINFO_FMT = "%Y-%m-%dT%H:%M:%S"
_FILENAME_FMT = "%Y%m%dT%H%M%S"


def filename_stem(dt: datetime) -> str:
    """日時から Announce ファイル名 (拡張子なし) を作る。"""
    return dt.strftime(_FILENAME_FMT)


def parse_filename_stem(stem: str) -> datetime:
    """Announce ファイル名 (拡張子なし) から日時を取り出す。"""
    if not FILENAME_STEM_RE.match(stem):
        raise ValueError(
            f"不正な Announce ファイル名です (YYYYMMDDTHHMMSS.json の形式にしてください): {stem}.json"
        )
    return datetime.strptime(stem, _FILENAME_FMT)


def to_allinfo(dt: datetime) -> str:
    """日時を allInfo.json の文字列表現にする。"""
    return dt.strftime(_ALLINFO_FMT)


def from_allinfo(value: str) -> datetime:
    """allInfo.json の文字列を日時へ変換する。"""
    if not ALLINFO_RE.match(value):
        raise ValueError(f"allInfo.json の形式が不正です (YYYY-MM-DDTHH:MM:SS): {value!r}")
    return datetime.strptime(value, _ALLINFO_FMT)


def format_game_date(dt: datetime) -> str:
    """ゲーム内一覧と同じ形式 (2026年01月17日) で日付を表示する。"""
    return f"{dt:%Y年%m月%d日}"
