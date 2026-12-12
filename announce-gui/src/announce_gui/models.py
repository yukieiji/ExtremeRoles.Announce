"""Announce JSON のデータモデル (pydantic)。

実際の JSON 例::

    {
        "Title": "第二回 ユーザーアンケート",
        "ShortTitle": "みんなの声を力へ",
        "Bio": "1人の力を、ExtremeRolesを変えれる力へ",
        "Body": "...TMPリッチテキスト..."
    }
"""

from __future__ import annotations

import json

from pydantic import BaseModel, ConfigDict, Field, ValidationError

#: JSON / 保存ファイルで使われるキーの順序
FIELD_ORDER = ("Title", "ShortTitle", "Bio", "Body")


class AnnounceFormatError(Exception):
    """Announce JSON がパース / 検証できないことを表す。"""


class AnnounceContent(BaseModel):
    """Announce JSON 1 ファイル分のコンテンツ。"""

    model_config = ConfigDict(extra="forbid")

    Title: str = Field(min_length=1, description="詳細画面のタイトル")
    ShortTitle: str = Field(
        min_length=1, description="一覧に表示される短いタイトル (TMP タグ使用可)"
    )
    Bio: str = Field(min_length=1, description="タイトルの下に表示されるサブタイトル")
    Body: str = Field(min_length=1, description="本文 (TextMeshPro リッチテキスト)")

    @classmethod
    def from_json_text(cls, text: str) -> AnnounceContent:
        """JSON 文字列からパースする。失敗時は AnnounceFormatError。"""
        try:
            return cls.model_validate_json(text)
        except ValidationError as exc:
            raise AnnounceFormatError(str(exc)) from exc

    def to_json_text(self) -> str:
        """リポジトリ既存ファイルと同じスタイル (インデント 4、日本語は非エスケープ) で書き出す。"""
        data = {name: getattr(self, name) for name in FIELD_ORDER}
        return json.dumps(data, ensure_ascii=False, indent=4)

    def as_dict(self) -> dict[str, str]:
        return {name: getattr(self, name) for name in FIELD_ORDER}
