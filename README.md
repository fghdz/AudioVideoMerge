# AudioVideoMerge
一款轻量级的音视频合成工具，自动匹配同目录下同名的MP4和MP3文件，一键合成为有画面有声音的完整视频，支持批量处理、目录扫描，无需视频编辑经验即可上手。
# 🎬 音视频合成工具 - 源代码

> **作者：** [OpenClaw](https://github.com/openclaw) AI Agent · 
> **版本：** v1.0  
> **日期：** 2026-07-22  
> **描述：** 自动匹配同目录下同名的 `.mp4` 和 `.mp3` 文件，合成为有画面有声音的完整视频，输出为 `原文件名(合成).mp4`。

---

## 📂 文件清单

| # | 文件名 | 类型 | 说明 |
|---|--------|------|------|
| 1 | `merge_tool.py` | 🐍 Python | **控制台版** — 自动扫描目录，列表后按 `y` 批量合成（最终打包用） |
| 2 | `合成工具GUI.py` | 🐍 Python | **tkinter 图形界面版** — 支持目录/单文件模式，有日志输出 |
| 3 | `合成工具GUI.ps1` | ⚡ PowerShell | **WinForms 图形界面版** — 带拖拽支持，免安装直接运行 |
| 4 | `合并音视频.bat` | 🪟 批处理 | **批处理版** — 最精简，双击即用，无需任何操作 |
| 5 | `main.js` | 🟢 Node.js | **Node.js 交互版** — 控制台交互，确认后批量处理 |

---

## 🔧 环境依赖

所有版本均依赖 **ffmpeg**。以下方式任选其一：

### 方式 A：npm 全局安装（推荐）

```bash
npm install -g @ffmpeg-installer/ffmpeg
```

### 方式 B：把 ffmpeg.exe 放在脚本同目录

从 [FFmpeg 官网](https://ffmpeg.org/download.html) 下载 Windows 静态编译版，将 `ffmpeg.exe` 放入脚本所在文件夹。

---

## 🚀 使用说明

### 1️⃣ merge_tool.py（最终打包用）

```bash
# 直接运行 Python 脚本
python merge_tool.py

# 或拖拽文件夹到 exe 上
merge_tool.exe "D:\我的视频"
```

### 2️⃣ 合成工具GUI.py（图形界面版）

```bash
python 合成工具GUI.py
```

### 3️⃣ 合成工具GUI.ps1（PowerShell 图形界面）

```powershell
powershell -ExecutionPolicy Bypass -File "合成工具GUI.ps1"
```

或双击 `启动工具.bat`（需自行创建）。

### 4️⃣ 合并音视频.bat（批处理版）

双击即可，自动处理当前目录下所有同名 mp4+mp3。

### 5️⃣ main.js（Node.js 版）

```bash
node main.js
```

---

## 📦 打包成独立 EXE（使用 PyInstaller）

```bash
pip install pyinstaller
pyinstaller --onefile --console --name merge_tool --add-data "ffmpeg.exe;." merge_tool.py
```

打包后的 exe 在 `dist/` 目录下，约 30 MB，完全独立，不依赖 Python 环境。

---

## ⚙️ 核心原理

合成命令（ffmpeg）：

```bash
ffmpeg -i input.mp4 -i input.mp3 -c:v copy -c:a aac -map 0:v:0 -map 1:a:0 -shortest -y output.mp4
```

| 参数 | 说明 |
|------|------|
| `-c:v copy` | 视频流直接复制，不重新编码（速度快） |
| `-c:a aac` | 音频转 AAC 格式封装入 MP4 |
| `-map 0:v:0 -map 1:a:0` | 取视频的第1个视频流 + 音频的第1个音频流 |
| `-shortest` | 以较短的时长为准，自动对齐 |
| `-y` | 覆盖已有输出文件 |

---

## 📝 注意事项

- 文件名含 `(合成)` 标记的文件会自动跳过，避免重复处理
- 同名文件匹配不区分大小写（.mp4 / .MP4 / .Mp4 均可）
- Python 3.15+ 用户注意：PyInstaller 打包 tkinter GUI 时可能出现 Tcl 资源缺失问题，建议使用控制台版打包

---


