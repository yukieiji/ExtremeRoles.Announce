"""datetimes.py のテスト。"""

from __future__ import annotations

from datetime import datetime

import pytest

from announce_gui import datetimes


def test_filename_round_trip() -> None:
    dt = datetime(2026, 1, 17, 13, 0, 0)
    assert datetimes.filename_stem(dt) == "20260117T130000"
    assert datetimes.parse_filename_stem("20260117T130000") == dt


def test_filename_invalid() -> None:
    with pytest.raises(ValueError):
        datetimes.parse_filename_stem("allInfo")
    with pytest.raises(ValueError):
        datetimes.parse_filename_stem("2026-01-17T13-00-00")


def test_allinfo_round_trip() -> None:
    dt = datetime(2026, 1, 17, 13, 0, 0)
    assert datetimes.to_allinfo(dt) == "2026-01-17T13:00:00"
    assert datetimes.from_allinfo("2026-01-17T13:00:00") == dt


def test_allinfo_invalid() -> None:
    with pytest.raises(ValueError):
        datetimes.from_allinfo("2026-01-17 13:00:00")
    with pytest.raises(ValueError):
        datetimes.from_allinfo("2026-01-17T13:00:00.123")


def test_game_date_format() -> None:
    assert datetimes.format_game_date(datetime(2026, 1, 17, 13)) == "2026年01月17日"
    assert datetimes.format_game_date(datetime(2025, 12, 5, 0)) == "2025年12月05日"
