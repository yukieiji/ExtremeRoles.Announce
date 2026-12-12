"""Announce JSON 用の TextMeshPro リッチテキストのパーサ。

ゲーム内では Unity TextMeshPro が JSON の各フィールドを描画する。
ここでは PySide6 のリッチテキスト (Qt HTML サブセット) に変換し、
TextMeshPro と同じ見栄えのプレビューを再現する。

対応するタグ (ExtremeRoles.Announce の実ファイルで使用実績のあるもの + 主要な TMP タグ):
  <b> <i> <u> <s> <sup> <sub> <br> <noparse> <nobr>
  <color=#RRGGBB> <color=#RRGGBBAA> <color=red>
  <size=80%> <size=36>
  <align="left|center|right|justify">
  <link="https://...">
  <font="Family"> <mark=color> <indent=..> <line-height=..> <margin=..>
それ以外のタグは TMP と同じく警告を出してそのまま文字列として描画する。
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, replace

DEFAULT_BASE_PX = 16.0
DEFAULT_LINK_COLOR = "#5B7CFF"
DEFAULT_TEXT_COLOR = "#161A1D"
#: TextMeshPro の既定フォントサイズ(ポイント)。 <size=36> は既定サイズ相当。
TMP_DEFAULT_POINT = 36.0

_TAG_RE = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9_-]*)(=([^>]*))?/?>")
_TAG_RE_NOVALUE = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9_-]*)\s*/?>")

_SIMPLE_TAGS: dict[str, str] = {
    "b": "bold",
    "i": "italic",
    "u": "underline",
    "s": "strike",
    "sup": "sup",
    "sub": "sub",
}

_ALIGN_MAP: dict[str, str] = {
    "left": "left",
    "center": "center",
    "right": "right",
    "justify": "justify",
    "justified": "justify",
}

#: 対応するが描画上は実質 no-op (閉じタグの整合チェックには必要)
_NOOP_TAGS = frozenset(
    {"nobr", "indent", "line-height", "margin", "cspace", "voffset", "space", "alpha"}
)


@dataclass(frozen=True)
class Style:
    """1 つのテキスト断片 (Run) の描画スタイル。"""

    bold: bool = False
    italic: bool = False
    underline: bool = False
    strike: bool = False
    color: str | None = None
    size_px: float = DEFAULT_BASE_PX
    family: str | None = None
    link: str | None = None
    sup: bool = False
    sub: bool = False
    mark_color: str | None = None


@dataclass(frozen=True)
class Run:
    """同じスタイルの連続テキスト。text はエスケープ前の生の文字列。"""

    text: str
    style: Style


@dataclass(frozen=True)
class Line:
    """<br> / 改行で区切られた 1 行分の_runs。"""

    align: str
    runs: tuple[Run, ...]

    @property
    def is_empty(self) -> bool:
        return not self.runs


@dataclass(frozen=True)
class TmpDoc:
    """パース結果。"""

    lines: tuple[Line, ...]
    warnings: tuple[str, ...]


def parse_tmp(
    text: str,
    *,
    base_px: float = DEFAULT_BASE_PX,
    default_align: str = "left",
) -> TmpDoc:
    """TextMeshPro リッチテキストを Line/Run の列に分解する。

    ``default_align`` は `<align>` タグが無い段落の既定の揃え (ゲーム内では
    Title / Bio が中央揃えで描画されるため、プレビューで指定できる)。
    """
    parser = _Parser(base_px, default_align)
    return parser.parse(text)


class _Parser:
    def __init__(self, base_px: float, default_align: str = "left") -> None:
        self.base_px = base_px
        self.lines: list[Line] = []
        self.cur: list[Run] = []
        self.align = _ALIGN_MAP.get(default_align, "left")
        self.default_align = self.align
        self.align_stack: list[str] = []
        self.stack: list[tuple[str, Style]] = []
        self.warnings: list[str] = []

    # --- スタイル管理 -------------------------------------------------
    @property
    def style(self) -> Style:
        return self.stack[-1][1] if self.stack else Style(size_px=self.base_px)

    def _open(self, name: str, **overrides: object) -> None:
        self.stack.append((name, replace(self.style, **overrides)))

    def _close(self, name: str) -> None:
        for idx in range(len(self.stack) - 1, -1, -1):
            if self.stack[idx][0] == name:
                for k in range(len(self.stack) - 1, idx, -1):
                    if k != idx:
                        self._warn(
                            f"タグ <{self.stack[k][0]}> は閉じられずに </{name}> で終了しました"
                        )
                del self.stack[idx:]
                return
        self._warn(f"開始タグのない閉じタグ </{name}> は無視されました")

    # --- 出力 ----------------------------------------------------------
    def _emit(self, text: str) -> None:
        if not text:
            return
        if self.cur and self.cur[-1].style == self.style:
            self.cur[-1] = Run(self.cur[-1].text + text, self.style)
        else:
            self.cur.append(Run(text, self.style))

    def _newline(self) -> None:
        self.lines.append(Line(self.align, tuple(self.cur)))
        self.cur = []

    def _set_align(self, new_align: str) -> None:
        """現在の行があれば完成させ、新しい揃え状態に移行する。"""
        if new_align == self.align:
            return
        if self.cur:
            self._newline()
        self.align = new_align

    def _warn(self, message: str) -> None:
        if message not in self.warnings:
            self.warnings.append(message)

    # --- 解析本体 ------------------------------------------------------
    def parse(self, text: str) -> TmpDoc:
        i = 0
        n = len(text)
        while i < n:
            ch = text[i]
            if ch == "\n":
                self._newline()
                i += 1
                continue
            if ch == "<":
                match = _TAG_RE.match(text, i) or _TAG_RE_NOVALUE.match(text, i)
                if match is not None:
                    consumed = self._handle(text, match)
                    if consumed is not None:
                        i = consumed
                        continue
                self._emit("<")
                i += 1
                continue
            j = i
            while j < n and text[j] not in "<\n":
                j += 1
            self._emit(text[i:j])
            i = j
        self._newline()
        for name, _ in self.stack:
            # <align> はゲーム内でも閉じずに文末まで使う書き方が普通なので警告しない
            if name != "align":
                self._warn(f"タグ <{name}> が閉じられていません (自動で閉じました)")
        return TmpDoc(tuple(self.lines), tuple(self.warnings))

    def _handle(self, text: str, match: re.Match[str]) -> int | None:
        """タグを処理し、消費した位置を返す。リテラル扱いにする場合は None。"""
        closing = match.group(1) == "/"
        name = match.group(2).lower()
        value = (match.group(4) or "").strip().strip("'\"")
        _start, end = match.span()

        if name == "noparse":
            if closing:
                self._warn("開始タグのない </noparse> は無視されました")
                return end
            stop = text.lower().find("</noparse>", end)
            if stop < 0:
                stop = len(text)
                self._warn("<noparse> が閉じられていません (自動で閉じました)")
            self._emit(text[end:stop])
            return stop + len("</noparse>")

        if closing:
            if name == "align":
                self._set_align(self.align_stack.pop() if self.align_stack else self.default_align)
                self._close(name)
            elif (
                name in _SIMPLE_TAGS
                or name in _NOOP_TAGS
                or name
                in {
                    "color",
                    "size",
                    "font",
                    "link",
                    "mark",
                }
            ):
                self._close(name)
            else:
                self._warn(f"未知の閉じタグ </{name}> はそのまま表示しました")
                self._emit(match.group(0))
            return end

        if name == "br":
            self._newline()
            return end
        if name == "nobr":
            self._open("nobr")
            return end
        if name in _SIMPLE_TAGS:
            self._open(name, **{_SIMPLE_TAGS[name]: True})  # type: ignore[arg-type]
            return end
        if name == "align":
            mapped = _ALIGN_MAP.get(value.lower())
            if mapped is None:
                self._warn(f'<align> の値 "{value}" は不正です (無視されました)')
                return end
            self.align_stack.append(self.align)
            self._set_align(mapped)
            self._open("align")
            return end
        if name == "color":
            self._open("color", color=_parse_color(value, self._warn))
            return end
        if name == "size":
            self._open(
                "size", size_px=_parse_size(value, self.style.size_px, self.base_px, self._warn)
            )
            return end
        if name == "font":
            self._open("font", family=value or None)
            return end
        if name == "link":
            if not value:
                self._warn("<link> の URL が指定されていません (無視されました)")
                return end
            self._open("link", link=value)
            return end
        if name == "mark":
            self._open("mark", mark_color=_parse_color(value or "yellow", self._warn))
            return end
        if name in _NOOP_TAGS:
            self._warn(f"<{name}> タグはプレビューでは近似表示/無視されます")
            self._open(name)
            return end

        self._warn(f"未知のタグ <{name}> は TextMeshPro と同じくそのまま表示されます")
        self._emit(match.group(0))
        return end


# ----------------------------------------------------------------------
# 値のパース
# ----------------------------------------------------------------------
def _parse_color(value: str, warn) -> str | None:
    if not value:
        warn("<color> の値が指定されていません (無視されました)")
        return None
    if value.startswith("#"):
        body = value[1:]
        if re.fullmatch(r"[0-9a-fA-F]{3}", body):
            return "#" + "".join(c * 2 for c in body)
        if re.fullmatch(r"[0-9a-fA-F]{6}", body):
            return "#" + body.lower()
        if re.fullmatch(r"[0-9a-fA-F]{8}", body):
            r = int(body[0:2], 16)
            g = int(body[2:4], 16)
            b = int(body[4:6], 16)
            a = int(body[6:8], 16) / 255
            return f"rgba({r}, {g}, {b}, {a:.3f})"
        warn(f'<color> の値 "{value}" は不正です (無視されました)')
        return None
    if re.fullmatch(r"[a-zA-Z]+", value):
        return value.lower()
    warn(f'<color> の値 "{value}" は不正です (無視されました)')
    return None


def _parse_size(value: str, current_px: float, base_px: float, warn) -> float:
    value = value.strip()
    if not value:
        warn("<size> の値が指定されていません (無視されました)")
        return current_px
    if value.endswith("%"):
        try:
            percent = float(value[:-1])
        except ValueError:
            warn(f'<size> の値 "{value}" は不正です (無視されました)')
            return current_px
        return current_px * percent / 100.0
    try:
        point = float(value)
    except ValueError:
        warn(f'<size> の値 "{value}" は不正です (無視されました)')
        return current_px
    return base_px * point / TMP_DEFAULT_POINT


# ----------------------------------------------------------------------
# HTML レンダリング
# ----------------------------------------------------------------------
_MULTI_SPACE_RE = re.compile(r" {2,}")


def _escape_text(text: str) -> str:
    escaped = html.escape(text, quote=False).replace("\t", "    ")
    # 連続スペースは TMP と同様に描写するため &nbsp; にする (折返しは単一スペースに依存)
    return _MULTI_SPACE_RE.sub(lambda m: "&nbsp;" * len(m.group(0)), escaped)


def _run_to_html(run: Run, link_color: str) -> str:
    text = _escape_text(run.text)
    if not text:
        return ""
    st = run.style
    if st.sup:
        text = f"<sup>{text}</sup>"
    if st.sub:
        text = f"<sub>{text}</sub>"
    if st.strike:
        text = f"<s>{text}</s>"
    if st.underline:
        text = f"<u>{text}</u>"
    if st.italic:
        text = f"<i>{text}</i>"
    if st.bold:
        text = f"<b>{text}</b>"

    css: list[str] = [f"font-size: {st.size_px:.2f}px"]
    color = st.color
    if st.link is not None and color is None:
        color = link_color
    if color is not None:
        css.append(f"color: {color}")
    if st.mark_color is not None:
        css.append(f"background-color: {st.mark_color}")
    if st.family:
        css.append(f"font-family: '{html.escape(st.family, quote=True)}'")
    text = f'<span style="{"; ".join(css)}">{text}</span>'

    if st.link is not None:
        href = html.escape(st.link, quote=True)
        text = f'<a href="{href}" style="text-decoration: none">{text}</a>'
    return text


def render_doc_html(
    doc: TmpDoc,
    *,
    font_family: str | None = None,
    text_color: str = DEFAULT_TEXT_COLOR,
    link_color: str = DEFAULT_LINK_COLOR,
) -> str:
    """解析済みドキュメントを Qt リッチテキスト (HTML) にする。"""
    parts: list[str] = []
    for line in doc.lines:
        align = line.align
        if line.is_empty:
            parts.append(f'<p style="margin: 0px; text-align: {align}"><br /></p>')
            continue
        runs = "".join(_run_to_html(run, link_color) for run in line.runs)
        parts.append(f'<p style="margin: 0px; text-align: {align}">{runs}</p>')
    body = "".join(parts)
    family_css = f"font-family: '{html.escape(font_family, quote=True)}'; " if font_family else ""
    return f'<div style="{family_css}color: {text_color};">{body}</div>'


def render_tmp_html(
    text: str,
    *,
    base_px: float = DEFAULT_BASE_PX,
    font_family: str | None = None,
    text_color: str = DEFAULT_TEXT_COLOR,
    link_color: str = DEFAULT_LINK_COLOR,
    default_align: str = "left",
) -> TmpDocHtml:
    """TMP リッチテキストを解析し、HTML と警告をまとめて返す。"""
    doc = parse_tmp(text, base_px=base_px, default_align=default_align)
    htm = render_doc_html(
        doc, font_family=font_family, text_color=text_color, link_color=link_color
    )
    return TmpDocHtml(doc=doc, html=htm)


@dataclass(frozen=True)
class TmpDocHtml:
    doc: TmpDoc
    html: str


def tmp_to_plain(text: str, *, br: str = " ") -> str:
    """タグを除去してプレーンテキストにする (一覧表示など用)。"""
    doc = parse_tmp(text)
    return br.join("".join(run.text for run in line.runs) for line in doc.lines)
