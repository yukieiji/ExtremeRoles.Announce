"""プレビューパネル: ゲーム内の Announce 画面 (TextMeshPro 描画) を再現する。"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from announce_gui import datetimes
from announce_gui.gui import theme
from announce_gui.models import AnnounceContent
from announce_gui.tmp import render_tmp_html

#: プレビューに使うフォント候補 (無いフォントは Qt のフォールバックに任せる)
FONT_CANDIDATES = (
    "Yu Gothic UI",
    "Meiryo",
    "Noto Sans JP",
    "MS PGothic",
    "MS PMincho",
    "MS Gothic",
)

_DATE_RATIO = 0.8
_TITLE_RATIO = 1.5
_BIO_RATIO = 1.05


class PreviewPanel(QWidget):
    """編集中の内容をゲーム内と同じレイアウト / スタイルで表示する。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._dt: datetime | None = None
        self._content: AnnounceContent | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # --- コントロール行 ---
        controls = QFrame()
        row = QHBoxLayout(controls)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel("プレビュー幅"))
        self.width_spin = QSpinBox()
        self.width_spin.setRange(300, 900)
        self.width_spin.setSingleStep(10)
        self.width_spin.setValue(560)
        row.addWidget(self.width_spin)
        row.addWidget(QLabel("文字サイズ"))
        self.size_spin = QSpinBox()
        self.size_spin.setRange(8, 40)
        self.size_spin.setValue(16)
        row.addWidget(self.size_spin)
        row.addWidget(QLabel("フォント"))
        self.font_combo = QComboBox()
        self.font_combo.addItems(FONT_CANDIDATES)
        row.addWidget(self.font_combo)
        row.addStretch(1)
        layout.addWidget(controls)

        # --- ゲーム画面風フレーム ---
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(self.scroll_area, stretch=1)

        self.game_frame = QFrame()
        self.game_frame.setObjectName("gameFrame")
        self.scroll_area.setWidget(self.game_frame)

        frame_layout = QVBoxLayout(self.game_frame)
        frame_layout.setContentsMargins(14, 10, 14, 14)
        frame_layout.setSpacing(8)

        header = QLabel("AMONG USの通知")
        header.setObjectName("gameHeaderText")
        header.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        frame_layout.addWidget(header)

        # 詳細面 (ゲームではここが TMP で描画される)
        self.game_body = QFrame()
        self.game_body.setObjectName("gameBody")
        frame_layout.addWidget(self.game_body, stretch=1)
        frame_layout.setAlignment(self.game_body, Qt.AlignmentFlag.AlignHCenter)

        body_layout = QVBoxLayout(self.game_body)
        body_layout.setContentsMargins(18, 14, 18, 18)
        body_layout.setSpacing(6)

        self.date_label = QLabel("")
        self.date_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body_layout.addWidget(self.date_label)

        self.title_label = QLabel("")
        self.title_label.setWordWrap(True)
        body_layout.addWidget(self.title_label)

        self.bio_label = QLabel("")
        self.bio_label.setWordWrap(True)
        bio_font = QFont(self.bio_label.font())
        bio_font.setItalic(True)
        self.bio_label.setFont(bio_font)
        body_layout.addWidget(self.bio_label)

        # 本文: リッチテキストの QLabel。リンクはクリックで外部ブラウザを開く。
        self.body_label = QLabel("")
        self.body_label.setObjectName("bodyLabel")
        self.body_label.setWordWrap(True)
        self.body_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextBrowserInteraction
            | Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.body_label.setOpenExternalLinks(True)
        body_layout.addWidget(self.body_label)
        body_layout.addStretch(0)

        self.width_spin.valueChanged.connect(self._apply_width)
        self.size_spin.valueChanged.connect(self._render)
        self.font_combo.currentTextChanged.connect(self._render)
        self._apply_width(self.width_spin.value())

    # ------------------------------------------------------------------
    def set_content(self, dt: datetime | None, content: AnnounceContent | None) -> list[str]:
        """表示内容を更新し、TMP タグに関する警告を返す。"""
        self._dt = dt
        self._content = content
        return self._render()

    def _apply_width(self, value: int) -> None:
        self.game_body.setFixedWidth(value)

    def _render(self, *_args: object) -> list[str]:
        base = float(self.size_spin.value())
        family = self.font_combo.currentText()
        warnings: list[str] = []

        if self._content is None or self._dt is None:
            self.date_label.setText("")
            self.title_label.setText("<新規 Announce (未保存)>")
            self.bio_label.setText("")
            self.body_label.setText("")
            return warnings

        self.date_label.setText(datetimes.format_game_date(self._dt))
        self.date_label.setStyleSheet(
            f"color: {theme.GAME_LIST_DATE}; font-size: {base * _DATE_RATIO:.1f}px;"
        )

        title = render_tmp_html(
            self._content.Title,
            base_px=base * _TITLE_RATIO,
            font_family=family,
            text_color=theme.GAME_TEXT,
            default_align="center",
        )
        self.title_label.setText(title.html)
        warnings.extend(title.doc.warnings)

        bio = render_tmp_html(
            self._content.Bio,
            base_px=base * _BIO_RATIO,
            font_family=family,
            text_color=theme.GAME_TEXT,
            default_align="center",
        )
        self.bio_label.setText(bio.html)
        warnings.extend(bio.doc.warnings)

        body = render_tmp_html(
            self._content.Body,
            base_px=base,
            font_family=family,
            text_color=theme.GAME_TEXT,
        )
        self.body_label.setText(body.html)
        warnings.extend(body.doc.warnings)

        short = render_tmp_html(self._content.ShortTitle)
        warnings.extend(short.doc.warnings)
        return _unique(warnings)


def _unique(items: list[str]) -> list[str]:
    seen: dict[str, None] = {}
    for item in items:
        seen.setdefault(item, None)
    return list(seen)
