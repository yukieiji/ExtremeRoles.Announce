# announce-gui

[ExtremeRoles.Announce](https://github.com/yukieiji/ExtremeRoles.Announce) の Announce JSON を
作成・管理し、Unity **TextMeshPro** の描画を再現したプレビューを表示する GUI ツールです。

![プレビュー例](shots/preview.png)

## 必要なもの

- [uv](https://docs.astral.sh/uv/) のみ (Python 本体は uv が用意したバージョンも使えます)

## 使い方

### 起動 bat (おすすめ)

リポジトリ直下の **`announce-gui起動.bat`** をダブルクリックするだけで、
同じ階層の `Announce` を開いた状態で GUI が起動します。
第 1 引数に別の Announce ディレクトリのパスを渡すこともできます。

```powershell
.\announce-gui起動.bat "D:\別のAnnounce"
```

### コマンドから起動

```powershell
cd announce-gui
uv sync                       # 依存 (pydantic / PySide6) と開発ツールをインストール
uv run announce-gui ..\Announce   # このリポジトリの Announce ディレクトリを指定
```

`Announce` ディレクトリ (allInfo.json を含むフォルダ) は引数で渡すか、
カレントディレクトリから自動探索されます。

### 画面

| 左 | 中 | 右 |
|---|---|---|
| 告知一覧 (ゲーム内と同じ 日付 + ShortTitle 表示) | 編集フォーム + TMP タグ挿入ボタン + 検証ログ | ゲーム内「AMONG USの通知」画面のプレビュー |

- **新規 / 複製 / 保存 / 削除 / allInfo 再生成 / 再読み込み** はツールバー (Ctrl+N / Ctrl+D / Ctrl+S / Del / F5)
- ファイル名は編集フォームの **日時** から `YYYYMMDDTHHMMSS.json` に自動生成されます
- 保存・削除時は `allInfo.json` も自動的に更新されます
- プレビューは入力に追従してリアルタイム更新されます (幅・文字サイズ・フォント変更可)

## サポートする TextMeshPro タグ

`<b>` `<i>` `<u>` `<s>` `<sup>` `<sub>` `<br>` `<noparse>` `<color=#RRGGBB[AA]>`
`<size=80%>` `<size=36>` `<align="left|center|right|justify">` `<link="URL">`
`<font="Family">` `<mark=color>`

未知のタグや閉じ忘れは、TMP と同じく「そのまま表示 / 自動補完」した上で、
検証ログに警告として表示されます。

## JSON 形式

```json
{
    "Title": "第二回 ユーザーアンケート",
    "ShortTitle": "みんなの声を力へ",
    "Bio": "1人の力を、ExtremeRolesを変えれる力へ",
    "Body": "...(TextMeshPro リッチテキスト)..."
}
```

## 開発 (uv / ty / ruff / pytest)

```powershell
uv run ruff check .        # リント
uv run ruff format .       # フォーマット
uv run ty check src tests  # 型チェック (ty)
uv run pytest              # テスト (unittest.mock を使用)
uv run python scripts/make_preview_shot.py ..\Announce   # 描画検証用スクリーンショット
```

## 構成

```
src/announce_gui/
  models.py    # pydantic による Announce JSON の検証
  store.py     # Announce / allInfo.json の読み書き
  datetimes.py # ファイル名 <-> 日時 / allInfo 形式変換
  tmp.py       # TextMeshPro リッチテキストのパーサ & HTML レンダラ
  app.py       # エントリポイント
  gui/         # PySide6 GUI (一覧・編集・プレビュー)
```
