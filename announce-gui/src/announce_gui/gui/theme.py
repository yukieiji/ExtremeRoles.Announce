"""外観定義。添付スクリーンショット (ゲーム内 Announce 画面) の色味を参考にした QSS。"""

from __future__ import annotations

# スクリーンショットからサンプルした色
GAME_HEADER_BG1 = "#c8d0d0"
GAME_HEADER_BG2 = "#dce4e4"
GAME_HEADER_TEXT = "#161c20"
GAME_LIST_BG = "#d4dcdd"
GAME_LIST_TEXT = "#14181a"
GAME_LIST_DATE = "#4a5052"
GAME_LIST_SELECTED = "#a9b2b6"
GAME_LIST_LINE = "#c2c9ca"
GAME_BODY_BG1 = "#dfe7e7"
GAME_BODY_BG2 = "#e8efef"
GAME_TEXT = "#161a1d"

WINDOW_BG = "#3a3e40"
PANEL_BG = "#45494b"
PANEL_TEXT = "#eef2f2"

MAIN_QSS = f"""
QMainWindow, QWidget#central {{ background: {WINDOW_BG}; }}
QLabel {{ color: {PANEL_TEXT}; }}
QToolBar {{ background: {WINDOW_BG}; border: 0px; spacing: 4px; padding: 4px; }}
QToolButton {{
    color: {PANEL_TEXT};
    background: {PANEL_BG};
    border: 1px solid #5a6062;
    border-radius: 4px;
    padding: 5px 10px;
}}
QToolButton:hover {{ background: #565c5e; }}
QToolButton:pressed {{ background: #61686a; }}
QToolButton:disabled {{ color: #8a9092; }}
QComboBox, QDateTimeEdit, QLineEdit, QSpinBox, QPlainTextEdit {{
    background: #f4f6f6;
    color: {GAME_TEXT};
    border: 1px solid #6a7375;
    border-radius: 3px;
    padding: 3px 6px;
    selection-background-color: #7fa3a8;
}}
QComboBox QAbstractItemView {{
    background: #f4f6f6;
    color: {GAME_TEXT};
    selection-background-color: #7fa3a8;
}}
QLabel#groupLabel {{ font-weight: bold; color: {PANEL_TEXT}; }}
QListWidget#validationList {{
    background: #2d3132;
    color: #ffd9d9;
    border: 1px solid #5a6062;
    border-radius: 3px;
}}
QListWidget#announceList {{
    background: {GAME_LIST_BG};
    border: 1px solid #23282a;
}}
QStatusBar {{ background: {WINDOW_BG}; color: {PANEL_TEXT}; }}
QStatusBar::item {{ border: 0px; }}
QSplitter::handle {{ background: #2c3032; width: 3px; }}
QScrollArea {{ border: 0px; background: transparent; }}
QFrame#gameFrame {{
    background: #404446;
    border: 2px solid #23282a;
    border-radius: 8px;
}}
QFrame#gameBody {{
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 1,
        stop: 0 {GAME_BODY_BG1}, stop: 1 {GAME_BODY_BG2});
    border-radius: 4px;
}}
QLabel#gameHeaderText {{
    font-size: 20px;
    font-weight: bold;
    color: {GAME_HEADER_TEXT};
}}
QLabel#bodyLabel {{ background: transparent; border: 0px; }}
"""
