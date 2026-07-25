# -*- coding: utf-8 -*-
import subprocess
import os
import sys
import time
import signal
import json
import threading
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, 'ffmpeg.exe')

FFMPEG = get_ffmpeg_path()
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'merge_config.json')
MAX_WORKERS = 3

running = True

def signal_handler(sig, frame):
    global running
    running = False

if os.name == 'nt':
    signal.signal(signal.SIGBREAK, signal_handler)
else:
    signal.signal(signal.SIGINT, signal_handler)

progress_lock = threading.Lock()
progress_data = {}
redraw_needed = threading.Event()


def load_config():
    defaults = {
        "default_action": "1",
        "enable_log": True,
        "max_workers": 3,
        "supported_video": [".mp4", ".avi", ".mkv", ".mov", ".flv", ".wmv"],
        "supported_audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"]
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                defaults.update(json.load(f))
        except Exception:
            pass
    return defaults


def save_config(cfg):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def format_size(kb):
    if kb < 1024:
        return f"{kb} KB"
    return f"{kb / 1024:.1f} MB"


def redraw_progress():
    os.system('cls' if os.name == 'nt' else 'clear')
    print("=" * 75)
    print("       AudioVideoMerge v2.0 - Parallel Merge")
    print("=" * 75)
    print()

    with progress_lock:
        items = sorted(progress_data.items(), key=lambda x: x[0])

    if not items:
        return

    print(f"{'#':>3}  {'Filename':<40} {'Status':<6} {'Progress':<20} {'Size'}")
    print("-" * 75)

    for idx, data in items:
        base = data["base"][:38]
        status = data["status"]
        pct = data["pct"]
        speed = data["speed"]
        size_str = data["size"]

        if status == "waiting":
            status_show = "wait"
        elif status == "merging":
            status_show = "merge"
        elif status == "done":
            status_show = "OK"
        elif status == "failed":
            status_show = "FAIL"
        else:
            status_show = status[:4]

        bar_len = 18
        filled = int(round(bar_len * pct / 100))
        bar = "#" * filled + " " * (bar_len - filled)

        if status == "merging":
            progress_str = f"[{bar}] {pct:>5.1f}% {speed}"
        elif status == "done":
            progress_str = f"[{'#' * bar_len}] 100.0%"
        elif status == "failed":
            progress_str = f"[{' ' * bar_len}] FAIL"
        else:
            progress_str = f"[{' ' * bar_len}] {(pct if pct > 0 else 0):.0f}%"

        print(f"{idx + 1:>3}  {base:<40} {status_show:<6} {progress_str:<20} {size_str}")

    print("-" * 75)


def update_progress(index, base, pct=0, speed="", status="waiting", size=""):
    with progress_lock:
        if index not in progress_data:
            progress_data[index] = {"base": base, "pct": 0, "speed": "", "status": "waiting", "size": ""}
        progress_data[index]["pct"] = pct
        progress_data[index]["speed"] = speed
        progress_data[index]["status"] = status
        if size:
            progress_data[index]["size"] = size


def scan_directory(path, cfg):
    files = os.listdir(path)
    video_exts = cfg.get("supported_video", [".mp4"])
    audio_exts = cfg.get("supported_audio", [".mp3"])
    video_map = {}

    for f in files:
        fp = os.path.join(path, f)
        if not os.path.isfile(fp):
            continue
        base, ext = os.path.splitext(f)
        if ext.lower() in video_exts and '(synthetic)' not in base:
            video_map[base] = fp

    pairs = []
    for base, vp in video_map.items():
        for exist_f in files:
            exist_base, exist_ext = os.path.splitext(exist_f)
            if exist_base == base and exist_ext.lower() in [e.lower() for e in audio_exts]:
                ap = os.path.join(path, exist_f)
                if os.path.isfile(ap):
                    pairs.append((base, vp, ap, exist_ext))
                    break
    return pairs


def get_unique_output(path, base):
    out = os.path.join(path, f"{base}(synthetic).mp4")
    if not os.path.exists(out):
        return out
    i = 1
    while os.path.exists(out):
        out = os.path.join(path, f"{base}(synthetic)({i}).mp4")
        i += 1
    return out


def read_stderr(proc, index, base_name):
    time_pattern = re.compile(r'time=(\d+):(\d+):(\d+\.\d+)')
    speed_pattern = re.compile(r'speed=([\d.]+)x')
    duration_pattern = re.compile(r'Duration: (\d+):(\d+):(\d+\.\d+)')
    total_seconds = None

    for line in iter(proc.stderr.readline, ''):
        if not line:
            break

        if total_seconds is None:
            dm = duration_pattern.search(line)
            if dm:
                h, m, s = map(float, dm.groups())
                total_seconds = h * 3600 + m * 60 + s

        tm = time_pattern.search(line)
        if tm and total_seconds and total_seconds > 0:
            h, m, s = map(float, tm.groups())
            current = h * 3600 + m * 60 + s
            pct = min(round(current / total_seconds * 100, 1), 100)
            sp = speed_pattern.search(line)
            speed_str = f"{sp.group(1)}x" if sp else ""
            update_progress(index, base_name, pct, speed_str, "merging")
            redraw_needed.set()

    proc.stderr.close()


def merge_one_with_progress(index, video, audio, output, offset_sec=0):
    base = os.path.basename(video)
    base_name = os.path.splitext(base)[0]
    vsize = format_size(os.path.getsize(video) // 1024)
    asize = format_size(os.path.getsize(audio) // 1024)
    update_progress(index, base_name, 0, "", "merging", f"{vsize}+{asize}")
    redraw_needed.set()

    cmd = [FFMPEG, "-i", video, "-i", audio]
    if offset_sec != 0:
        cmd += ["-itsoffset", str(offset_sec)]
    cmd += ["-c:v", "copy", "-c:a", "aac",
            "-map", "0:v:0", "-map", "1:a:0",
            "-shortest", "-y", output]

    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=0)

        reader = threading.Thread(target=read_stderr, args=(proc, index, base_name), daemon=True)
        reader.start()

        proc.wait()
        reader.join(timeout=5)

        if os.path.exists(output) and os.path.getsize(output) > 0:
            size_kb = os.path.getsize(output) // 1024
            update_progress(index, base_name, 100, "", "done", format_size(size_kb))
            redraw_needed.set()
            return True, size_kb
        else:
            update_progress(index, base_name, 0, "", "failed")
            redraw_needed.set()
            return False, 0
    except Exception:
        update_progress(index, base_name, 0, "", "failed")
        redraw_needed.set()
        return False, 0


def main():
    global running
    if os.name == 'nt':
        os.system('chcp 65001 > nul')

    if not os.path.exists(FFMPEG):
        input("Error: ffmpeg.exe not found\nPress Enter to exit...")
        return

    cfg = load_config()

    target_dir = os.getcwd()
    if len(sys.argv) > 1:
        for a in [a.strip('"') for a in sys.argv[1:]]:
            if os.path.isdir(a):
                target_dir = a
                break
            elif os.path.isfile(a):
                target_dir = os.path.dirname(a)
                break

    os.system('cls' if os.name == 'nt' else 'clear')
    print("=" * 75)
    print("       AudioVideoMerge v2.0 - Parallel Merge")
    print("=" * 75)
    print()
    print(f"  Scan directory: {target_dir}")
    print()

    pairs = scan_directory(target_dir, cfg)
    if not pairs:
        print("  No matching video+audio pairs found.")
        input("\n  Press Enter to exit...")
        return

    print("-" * 75)
    print(f"  Found {len(pairs)} pair(s) to merge:")
    print("-" * 75)
    h = f"  {'#':>3}  {'Filename':<38} {'Video':<8} {'V.Size':<10} {'Audio':<8} {'A.Size':<10}"
    print(h)
    print("  " + "-" * 71)
    for i, (base, v, a, ae) in enumerate(pairs):
        vext = os.path.splitext(v)[1]
        vs = format_size(os.path.getsize(v) // 1024)
        as_ = format_size(os.path.getsize(a) // 1024)
        dn = base if len(base) <= 36 else base[:33] + "..."
        print(f"  [{i + 1:>2}] {dn:<38} {vext:<8} {vs:<10} {ae:<8} {as_:<10}")
    print("  " + "-" * 71)
    print()

    confirm = input("  Confirm merge? (y/Enter=yes, n=no): ").strip().lower()
    if confirm == 'n':
        print("\n  Cancelled.")
        input("\n  Press Enter to exit...")
        return

    offset_input = input("\n  Audio offset (seconds, positive=delay, negative=advance, default=0): ").strip()
    offset_sec = float(offset_input) if offset_input else 0
    print()

    for i, (base, v, a, ae) in enumerate(pairs):
        vs = format_size(os.path.getsize(v) // 1024)
        as_ = format_size(os.path.getsize(a) // 1024)
        update_progress(i, base, 0, "", "waiting", f"{vs}+{as_}")

    redraw_progress()

    max_workers = min(cfg.get("max_workers", MAX_WORKERS), len(pairs))
    success_list = []
    fail_list = []

    def refresh_loop():
        while running:
            redraw_needed.wait(timeout=1)
            if redraw_needed.is_set():
                redraw_needed.clear()
                redraw_progress()

    refresh_thread = threading.Thread(target=refresh_loop, daemon=True)
    refresh_thread.start()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {}
        for i, (base, vp, ap, ae) in enumerate(pairs):
            out = get_unique_output(target_dir, base)
            future = executor.submit(merge_one_with_progress, i, vp, ap, out, offset_sec)
            futures[future] = (i, base, vp, ap)

        for future in as_completed(futures):
            if not running:
                break
            i, base, vp, ap = futures[future]
            try:
                ok, _ = future.result()
                if ok:
                    success_list.append((base, vp, ap))
                else:
                    fail_list.append(base)
            except Exception:
                fail_list.append(base)

    running = False
    redraw_needed.set()
    time.sleep(0.5)
    redraw_progress()

    print(f"\n{'=' * 75}")
    print(f"  Done!  Success: {len(success_list)}  Failed: {len(fail_list)}")
    print(f"  Output: {target_dir}")
    print(f"{'=' * 75}")
    print()

    if len(success_list) == 0:
        print("  No files merged successfully.")
        input("\n  Press Enter to exit...")
        return

    print("  Select next action:")
    print("    1. Keep source files")
    print("    2. Delete source files after merge")
    default_action = cfg.get("default_action", "1")
    action = input(f"\n  Enter [1/2] (default {default_action}): ").strip() or default_action
    cfg["default_action"] = action
    save_config(cfg)

    if action == "2":
        print("\n  [WARNING] Source files will be deleted permanently!")
        confirm_del = input("  Confirm delete? (y=yes, Enter=cancel): ").strip().lower()
        if confirm_del == 'y':
            deleted = 0
            for base, vp, ap in success_list:
                try:
                    os.remove(vp)
                    os.remove(ap)
                    print(f"  Deleted: {base}")
                    deleted += 1
                except Exception as e:
                    print(f"  Delete failed: {base} - {e}")
            print(f"\n  Deleted {deleted} pair(s)")

    if cfg.get("enable_log", True):
        with open(os.path.join(target_dir, "merge_log.txt"), 'a', encoding='utf-8') as f:
            f.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] Merged {len(success_list)}/{len(pairs)}\n")
            for base, vp, ap in success_list:
                f.write(f"  + {base}(synthetic).mp4\n")

    print()
    input("  Press Enter to exit...")


if __name__ == '__main__':
    main()