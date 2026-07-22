@echo off
chcp 65001 >nul
title 音视频合成工具

set "FFMPEG=%APPDATA%\VClaw\npm-global\node_modules\@ffmpeg-installer\ffmpeg\node_modules\@ffmpeg-installer\win32-x64\ffmpeg.exe"

if not exist "%FFMPEG%" (
    where ffmpeg >nul 2>nul
    if %errorlevel% equ 0 ( set "FFMPEG=ffmpeg" ) else (
        echo [错误] 未找到 ffmpeg
        echo 请先运行: npm install -g @ffmpeg-installer/ffmpeg
        pause
        exit /b 1
    )
)

echo ========================================
echo       音视频自动合成工具
echo ========================================
echo.
echo 规则：遍历当前目录下所有同名的 .mp4 和 .mp3 文件
echo       合成后输出为：原文件名(合成).mp4
echo.
echo 例如：1.mp4 + 1.mp3 -  1(合成).mp4
echo.
echo 按任意键开始处理...
pause >nul
echo.

set COUNT=0
set SUCCESS=0
set FAIL=0

for %%F in (*.mp4 *.MP4) do (
    setlocal enabledelayedexpansion
    set "NAME=%%~nF"
    set "VIDEO=%%F"
    set "AUDIO=!NAME!.mp3"

    echo !NAME! | find "(合成)" >nul
    if !errorlevel! equ 0 ( endlocal & continue )

    if exist "!AUDIO!" (
        set /a COUNT+=1
        echo [处理] !NAME!
        "!FFMPEG!" -i "!VIDEO!" -i "!AUDIO!" -c:v copy -c:a aac -map 0:v:0 -map 1:a:0 -shortest "!NAME!(合成).mp4" -y >nul 2>&1
        if exist "!NAME!(合成).mp4" ( set /a SUCCESS+=1 & echo   OK ) else ( set /a FAIL+=1 & echo   失败 )
    )
    echo.
    endlocal
)

echo ========================================
echo 完成！成功 %SUCCESS% 个，失败 %FAIL% 个
echo ========================================
pause
