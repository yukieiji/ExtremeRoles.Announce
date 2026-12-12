"""アプリケーション起動用のエントリポイント。"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from PySide6.QtWidgets import QApplication, QFileDialog

from announce_gui.gui.main_window import MainWindow
from announce_gui.gui.theme import MAIN_QSS
from announce_gui.store import AnnounceStore


def find_default_root(start: Path | None = None) -> Path | None:
    """現在のディレクトリから Announce ディレクトリ (allInfo.json を含む) を探す。"""
    cwd = (start or Path.cwd()).resolve()
    for directory in (cwd, *cwd.parents):
        candidate = directory / "Announce"
        if candidate.is_dir() and (candidate / "allInfo.json").exists():
            return candidate
        if directory.name == "Announce" and (directory / "allInfo.json").exists():
            return directory
    return None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="announce-gui",
        description="ExtremeRoles.Announce の Announce JSON を作成・管理し、TextMeshPro 風にプレビューする GUI",
    )
    parser.add_argument(
        "root",
        nargs="?",
        help="Announce ディレクトリ (allInfo.json を含むフォルダ)。省略時はカレントから探索する",
    )
    args = parser.parse_args(argv)

    if args.root is not None:
        root: Path | None = Path(args.root).resolve()
        if not root.is_dir():
            print(f"ディレクトリが存在しません: {root}", file=sys.stderr)
            return 2
    else:
        root = find_default_root()

    app = QApplication(sys.argv[:1] if argv is None else [sys.argv[0], *argv])
    app.setApplicationName("announce-gui")
    app.setStyleSheet(MAIN_QSS)

    if root is None:
        chosen = QFileDialog.getExistingDirectory(None, "Announce ディレクトリを選択")
        if not chosen:
            return 1
        root = Path(chosen)

    window = MainWindow(AnnounceStore(root))
    window.resize(1400, 860)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
