Desktop 源代码清单
====================

1.  merge_tool.py（控制台版 - 最终打包用）
    最终打包成独立 exe 的 Python 源码。
    功能：自动扫描目录下同名 mp4+mp3，按 y 确认后批量合成。
    依赖：ffmpeg.exe（打包时已内嵌）
    打包命令：
        pyinstaller --onefile --console --name merge_tool --add-data "ffmpeg.exe;." merge_tool.py

2.  合成工具GUI.py（Python tkinter图形界面版）
    带图形界面的版本，支持目录模式/单文件模式，有日志输出。
    依赖：tkinter（Python内置）+ ffmpeg.exe

3.  合成工具GUI.ps1（PowerShell图形界面版）
    用 PowerShell WinForms 写的图形界面工具，支持拖拽文件。
    依赖：PowerShell 5.0+ + ffmpeg.exe（同目录）
    启动方式：powershell -ExecutionPolicy Bypass -File 合成工具GUI.ps1

4.  合并音视频.bat（批处理版）
    纯批处理脚本，双击运行，自动处理当前目录下所有同名 mp4+mp3。
    依赖：ffmpeg.exe（npm全局安装的 @ffmpeg-installer/ffmpeg）
    或者：将 ffmpeg.exe 放在同目录

5.  main.js（Node.js版）
    Node.js 脚本，功能和批处理版类似，交互式确认。
    依赖：@ffmpeg-installer/ffmpeg（npm install -g）
    运行：node main.js

注意：所有 .py 文件使用 UTF-8 编码。Python 3.15+ 用户请注意，
      PyInstaller 打包 tkinter 界面时可能有兼容问题（Tcl 资源路径缺失）。
      控制台版（merge_tool.py）无此问题。
