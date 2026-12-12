"""pytest 共通フィクスチャ。

GUI 系テストはオフスクリーン (--platform offscreen) で実行するため、
PySide6 を import する前に QT_QPA_PLATFORM を設定する。
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from datetime import datetime
from pathlib import Path

import pytest

from announce_gui.models import AnnounceContent
from announce_gui.store import AnnounceStore

SAMPLE_TITLE = "第二回 ユーザーアンケート"
SAMPLE_SHORT = "みんなの声を力へ"
SAMPLE_BIO = "1人の力を、ExtremeRolesを変えれる力へ"
SAMPLE_BODY = (
    "ExtremeRolesは今年、5周年を迎えます。<br>"
    "皆様の<b>【本音】</b>をぜひお聞かせください。<br><br>"
    '<align="center"><u>アンケートは<link="https://example.com/form">こちら</link></u></align><br>'
    '<align="right">開発者：yukieiji'
)


@pytest.fixture(scope="session")
def qapp():
    """セッション共通の QApplication (オフスクリーン)。"""
    from PySide6.QtWidgets import QApplication

    from announce_gui.gui.theme import MAIN_QSS

    existing = QApplication.instance()
    app = existing if isinstance(existing, QApplication) else QApplication([])
    app.setStyleSheet(MAIN_QSS)
    yield app


@pytest.fixture
def sample_content() -> AnnounceContent:
    return AnnounceContent(
        Title=SAMPLE_TITLE,
        ShortTitle=SAMPLE_SHORT,
        Bio=SAMPLE_BIO,
        Body=SAMPLE_BODY,
    )


@pytest.fixture
def announce_root(tmp_path: Path, sample_content: AnnounceContent) -> Path:
    """テスト用 Announce リポジトリ (Japanese 配下に 2 件) を作る。"""
    store = AnnounceStore(tmp_path / "Announce")
    store.save("Japanese", datetime(2026, 1, 17, 13, 0, 0), sample_content)
    other = AnnounceContent(
        Title="2026年 新年のご挨拶",
        ShortTitle="あけましておめでとうございます",
        Bio="今年も何卒よろしくお願いします",
        Body='新年あけましておめでとうございます<br><align="right">開発者：yukieiji',
    )
    store.save("Japanese", datetime(2026, 1, 1, 0, 0, 0), other)
    return store.root
