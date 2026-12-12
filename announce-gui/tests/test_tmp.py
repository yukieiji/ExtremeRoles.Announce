"""tmp.py (TextMeshPro パータ / HTML レンダラ) のテスト。"""

from __future__ import annotations

from announce_gui.tmp import (
    DEFAULT_LINK_COLOR,
    parse_tmp,
    render_tmp_html,
    tmp_to_plain,
)


def _runs(text: str, base_px: float = 16.0):
    doc = parse_tmp(text, base_px=base_px)
    return doc, [run for line in doc.lines for run in line.runs]


def test_plain_text_single_line() -> None:
    doc, runs = _runs("こんにちは")
    assert len(doc.lines) == 1
    assert [(r.text, r.style.bold) for r in runs] == [("こんにちは", False)]


def test_bold_italic_underline_strike() -> None:
    _, runs = _runs("<b>B</b><i>I</i><u>U</u><s>S</s>")
    styles = [
        (r.text, r.style.bold, r.style.italic, r.style.underline, r.style.strike) for r in runs
    ]
    assert styles == [
        ("B", True, False, False, False),
        ("I", False, True, False, False),
        ("U", False, False, True, False),
        ("S", False, False, False, True),
    ]


def test_bold_spanning_br_persists() -> None:
    doc, _ = _runs("<b>x<br>y</b>")
    assert len(doc.lines) == 2
    assert doc.lines[1].runs[0].style.bold is True


def test_color_hex_and_rgba() -> None:
    _, runs = _runs("<color=#FF0000>a</color><color=#00FF0080>b</color><color=red>c</color>")
    colors = [r.style.color for r in runs]
    assert colors[0] == "#ff0000"
    assert colors[1].startswith("rgba(0, 255, 0, ")
    assert colors[2] == "red"


def test_size_percent_and_absolute() -> None:
    _, runs = _runs("<size=80%>a</size><size=72>b</size>", base_px=16.0)
    assert runs[0].style.size_px == 16.0 * 0.8
    assert runs[1].style.size_px == 16.0 * 72 / 36


def test_size_percent_nests_multiplicatively() -> None:
    _, runs = _runs("<size=50%><size=50%>a</size></size>", base_px=16.0)
    assert runs[0].style.size_px == 4.0


def test_align_applies_until_close() -> None:
    doc, _ = _runs('a<align="center">b<br>c</align>d')
    assert [line.align for line in doc.lines] == ["left", "center", "center", "left"]
    assert doc.lines[0].runs[0].text == "a"
    assert doc.lines[3].runs[0].text == "d"


def test_align_unclosed_persists_to_end_without_warning() -> None:
    doc, _ = _runs('<align="right">x<br>y')
    assert [line.align for line in doc.lines] == ["right", "right"]
    assert doc.warnings == ()


def test_link_default_color_and_href() -> None:
    html = render_tmp_html('<link="https://example.com/form">こちら</link>').html
    assert 'href="https://example.com/form"' in html
    assert DEFAULT_LINK_COLOR in html
    assert "こちら" in html


def test_link_with_explicit_color() -> None:
    html = render_tmp_html('<link="https://e.com/"><color=#00FF00>x</color></link>').html
    assert "#00ff00" in html


def test_br_and_newline_break_lines() -> None:
    doc, _ = _runs("a<br>b\nc")
    assert len(doc.lines) == 3
    assert doc.lines[0].runs[0].text == "a"
    assert doc.lines[1].runs[0].text == "b"
    assert doc.lines[2].runs[0].text == "c"


def test_noparse_treats_tags_literally() -> None:
    _doc, runs = _runs("<noparse><b>tag</b></noparse>")
    assert "".join(r.text for r in runs) == "<b>tag</b>"
    assert all(r.style.bold is False for r in runs)


def test_unknown_tag_is_literal_with_warning() -> None:
    doc, runs = _runs("<foobar>x</foobar>")
    assert any("<foobar>" in r.text for r in runs)
    assert any("未知のタグ" in w for w in doc.warnings)


def test_unclosed_tag_warns() -> None:
    doc, _ = _runs("<b>x")
    assert any("<b>" in w for w in doc.warnings)


def test_stray_close_tag_warns_and_ignored() -> None:
    doc, runs = _runs("x</i>y")
    assert any("</i>" in w for w in doc.warnings)
    assert "".join(r.text for r in runs) == "xy"


def test_invalid_values_warn_and_ignore() -> None:
    doc, runs = _runs('<align="middle">a</align><color=#GGGGGG>b</color><size=abc>c</size>')
    assert all(r.style.color is None for r in runs)
    assert runs[0].style.size_px == 16.0
    # 不正な開始タグ 3 件 + 対応する開始タグが消失した </align> の警告 1 件
    assert any('"middle"' in w for w in doc.warnings)
    assert any("#GGGGGG" in w for w in doc.warnings)
    assert any('"abc"' in w for w in doc.warnings)
    assert len(doc.warnings) == 4


def test_html_escapes_entities() -> None:
    html = render_tmp_html("a & b < c").html
    assert "a &amp; b &lt; c" in html


def test_multiple_spaces_preserved_as_nbsp() -> None:
    html = render_tmp_html("a  b").html
    assert "a&nbsp;&nbsp;b" in html


def test_sup_sub_mark_font() -> None:
    html = render_tmp_html("<sup>up</sup><sub>down</sub><mark=yellow>m</mark>").html
    assert "<sup>up</sup>" in html
    assert "<sub>down</sub>" in html
    assert "background-color: yellow" in html
    family_html = render_tmp_html('<font="Arial Black">f</font>').html
    assert "Arial Black" in family_html


def test_default_align_center_used_for_plain_paragraphs() -> None:
    doc = parse_tmp("title line", default_align="center")
    assert doc.lines[0].align == "center"


def test_default_align_restored_after_align_close() -> None:
    doc = parse_tmp('a<align="left">b</align>c', default_align="center")
    assert [line.align for line in doc.lines] == ["center", "left", "center"]


def test_plain_text_strips_tags() -> None:
    assert tmp_to_plain("<b>x</b>y<br>z", br="\n") == "xy\nz"
    assert tmp_to_plain("no tags") == "no tags"


def test_real_announce_body_renders() -> None:
    body = (
        "ExtremeRolesは今年、5周年を迎えます。<br>"
        "皆様の<b>【本音】</b>をぜひお聞かせください。<br><br>"
        '<align="center"><u>アンケートは<link="https://t.co/bzKMFMhKFk">こちら</link>'
        " （外部ブラウザが開きます）</u><br>"
        "<size=80%>(リンクをクリックして回答をお願いします)</size></align><br>"
        '<align="right">開発者：yukieiji'
    )
    doc = parse_tmp(body)
    assert doc.warnings == ()
    html = render_tmp_html(body).html
    assert "text-align: center" in html
    assert "text-align: right" in html
    assert "<b>【本音】</b>" in html
    assert 'href="https://t.co/bzKMFMhKFk"' in html
    assert "font-size: 12.80px" in html  # 16px * 80%
