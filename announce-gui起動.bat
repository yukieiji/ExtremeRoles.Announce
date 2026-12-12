@echo off
setlocal

rem ============================================================
rem  ExtremeRoles Announce GUI 起動スクリプト
rem
rem  ダブルクリック : この bat と同じ階層の Announce を開いて起動します
rem  引数付き       : 第1引数の Announce ディレクトリを開きます
rem                  例) announce-gui起動.bat "D:\別のAnnounce"
rem ============================================================

where uv >nul 2>nul
if errorlevel 1 (
    echo [エラー] uv が見つかりません。 https://docs.astral.sh/uv/ からインストールしてください。
    echo          インストール後はターミナルまたはエクスプローラーを開き直してください。
    pause
    exit /b 1
)

cd /d "%~dp0announce-gui"
if errorlevel 1 (
    echo [エラー] announce-gui フォルダが見つかりません: %~dp0announce-gui
    pause
    exit /b 1
)

if "%~1"=="" (
    uv run announce-gui "%~dp0Announce"
) else (
    uv run announce-gui %*
)

if errorlevel 1 (
    echo.
    echo 異常終了しました。上のメッセージを確認してください。
    pause
)
