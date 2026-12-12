"""models.py のテスト。"""

from __future__ import annotations

import pytest

from announce_gui.models import AnnounceContent, AnnounceFormatError

VALID_JSON = """{
    "Title": "第二回 ユーザーアンケート",
    "ShortTitle": "みんなの声を力へ",
    "Bio": "1人の力を、ExtremeRolesを変えれる力へ",
    "Body": "ExtremeRolesは今年、5周年を迎えます。"
}"""


def test_parse_valid_json() -> None:
    content = AnnounceContent.from_json_text(VALID_JSON)
    assert content.Title == "第二回 ユーザーアンケート"
    assert content.ShortTitle == "みんなの声を力へ"
    assert content.Bio == "1人の力を、ExtremeRolesを変えれる力へ"
    assert content.Body.startswith("ExtremeRoles")


def test_unknown_field_rejected() -> None:
    text = VALID_JSON.replace('"Body"', '"Bodyyyy": "x", "Body"')
    with pytest.raises(AnnounceFormatError):
        AnnounceContent.from_json_text(text)


def test_missing_field_rejected() -> None:
    text = '{ "Title": "t", "ShortTitle": "s", "Body": "b" }'
    with pytest.raises(AnnounceFormatError):
        AnnounceContent.from_json_text(text)


def test_empty_field_rejected() -> None:
    text = '{ "Title": "", "ShortTitle": "s", "Bio": "b", "Body": "x" }'
    with pytest.raises(AnnounceFormatError):
        AnnounceContent.from_json_text(text)


def test_invalid_json_rejected() -> None:
    with pytest.raises(AnnounceFormatError):
        AnnounceContent.from_json_text("{ not json")


def test_round_trip_and_key_order() -> None:
    content = AnnounceContent.from_json_text(VALID_JSON)
    text = content.to_json_text()
    assert '"Title"' in text
    assert text.index('"Title"') < text.index('"ShortTitle"')
    assert text.index('"ShortTitle"') < text.index('"Bio"')
    assert text.index('"Bio"') < text.index('"Body"')
    # 日本語はエスケープされない
    assert "第二回" in text
    # インデントは 4 スペース (既存ファイルと同じ)
    assert '\n    "Title"' in text
    assert AnnounceContent.from_json_text(text) == content
