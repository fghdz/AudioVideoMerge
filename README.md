# AudioVideoMerge

A lightweight audio-video merging tool. Automatically matches MP4 and MP3 files with the same name in a directory, merges them into a complete video with both audio and video tracks.

## Features

- Auto-scan directory for same-name .mp4 + .mp3 pairs
- Parallel merging (3 concurrent tasks by default)
- Real-time progress bar with percentage and speed
- Table-formatted file list with format and size info
- Support for multiple formats: mp4/avi/mkv/mov/flv/wmv + mp3/wav/flac/aac/ogg/m4a
- Audio offset adjustment for sync issues
- Delete source files option with confirmation
- Automatic output filename dedup
- Operation log (merge_log.txt)
- Preference saving (merge_config.json)
- Drag-and-drop folder support
- Standalone executable (no Python required)

## Usage

### Python

```bash
pip install -r requirements.txt
python merge_tool.py
```

### Standalone EXE

Download the latest release, double-click to run.

Drag a folder onto the exe to process that directory.

## Build from Source

```bash
pip install pyinstaller
pyinstaller --onefile --console --name merge_tool --add-data "ffmpeg.exe;." merge_tool.py
```

## Requirements

- Python 3.7+
- ffmpeg (bundled in release builds)

## License

MIT License