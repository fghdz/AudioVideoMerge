# 音视频合成工具 - AudioVideoMerge

> 作者: OpenClaw AI Agent - 
> 版本: v2.0
> 日期: 2026-07-23
> 描述: 自动匹配同目录下同名的视频和音频文件, 合成为有画面有声音的完整视频。

---

## 文件清单

| 文件名 | 说明 |
|--------|------|
| merge_tool.py | 主程序源码 (v2.0, 并行合成版, 最终打包用) |
| 合成工具GUI.py (tkinter图形界面版).py | tkinter 图形界面版 |
| 合成工具GUI.ps1 (PowerShell图形界面版).ps1 | PowerShell WinForms 图形界面版, 支持拖拽 |
| 合并音视频.bat (批处理版).bat | 纯批处理, 双击即用 |
| main.js (Node.js版).js | Node.js 交互版 |
| RELEASE_NOTES.md | 版本发布说明 |
| README.md | 本文件 |

---

## 环境依赖

需要 ffmpeg。推荐方式:

```
npm install -g @ffmpeg-installer/ffmpeg
```

或将 ffmpeg.exe 放在脚本同目录。

---

## 使用方式

### merge_tool.py (主程序, 推荐)

```
python merge_tool.py
```

支持拖拽文件夹到 exe 图标。

### 打包成独立 EXE

```
pip install pyinstaller
pyinstaller --onefile --console --name merge_tool --add-data "ffmpeg.exe;." merge_tool.py
```

---

## 核心命令

```
ffmpeg -i input.mp4 -i input.mp3 -c:v copy -c:a aac -map 0:v:0 -map 1:a:0 -shortest -y output.mp4
```

参数说明:

| 参数 | 说明 |
|------|------|
| -c:v copy | 视频直接复制, 不重新编码 |
| -c:a aac | 音频转 AAC 封装入 MP4 |
| -shortest | 以较短的时长为准 |
| -map 0:v:0 -map 1:a:0 | 取视频流 + 音频流 |

---

## v2.0 新特性

- 并行合成 (默认同时处理3个文件)
- 实时进度条, 每个文件独立显示百分比和速度
- 表格化文件列表, 显示视频/音频格式和大小
- 支持更多格式 (mp4/avi/mkv/mov/flv/wmv + mp3/wav/flac/aac/ogg/m4a)
- 音频偏移调整, 解决音画不同步
- 删除源文件前二次确认
- 输出文件自动去重
- 自动生成操作日志 merge_log.txt
- 偏好保存到 merge_config.json

---

## 协议

MIT License - 由 OpenClaw AI Agent 自动生成, 仅供参考学习。
