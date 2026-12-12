"""メインウィンドウを描画し、検証用 PNG を生成するスクリプト。

既定では通常のウィンドウプラットフォーム (フォント有効) で描画する。
画面に表示しないためのフラグ:

    uv run python scripts/make_preview_shot.py [AnnounceDir] [out_dir] [--offscreen]

--offscreen はヘッドレス環境用 (システムフォントが使えないため日本語が豆腐になる)。
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from announce_gui.app import find_default_root
from announce_gui.gui.main_window import MainWindow
from announce_gui.gui.theme import MAIN_QSS
from announce_gui.store import AnnounceStore


def main() -> int:
    argv = list(sys.argv[1:])
    offscreen = False
    if "--offscreen" in argv:
        offscreen = True
        argv.remove("--offscreen")
    if offscreen:
        import os

        os.environ["QT_QPA_PLATFORM"] = "offscreen"

    root_arg = argv[0] if len(argv) > 0 else None
    out_dir = Path(argv[1] if len(argv) > 1 else "shots")
    root = Path(root_arg) if root_arg else find_default_root()
    if root is None or not root.is_dir():
        print("Announce ディレクトリが見つかりません", file=sys.stderr)
        return 2
    out_dir.mkdir(parents=True, exist_ok=True)

    app = QApplication([sys.argv[0]])
    app.setStyleSheet(MAIN_QSS)
    window = MainWindow(AnnounceStore(root))
    window.resize(1600, 900)

    # 20260117T130000.json を選択 (無ければ先頭)
    target = root / "Japanese" / "20260117T130000.json"
    if not window.select_file(target):
        window.list_widget.setCurrentRow(0)

    if offscreen:
        window.show()
    app.processEvents()

    full = out_dir / "mainwindow.png"
    preview = out_dir / "preview.png"
    window.grab().save(str(full))
    window.preview.grab().save(str(preview))
    print(full)
    print(preview)
    return 0


if __name__ == "__main__":
    sys.exit(main())
