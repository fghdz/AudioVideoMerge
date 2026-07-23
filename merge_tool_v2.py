# -*- coding: utf-8 -*-
import subprocess
import os
import sys
import time
import signal
import json
import threading
import re
import queue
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
    defaults = {"default_action": "1", "enable_log": True, "max_workers": 3,
                "supported_video": [".mp4", ".avi", ".mkv", ".mov", ".flv", ".wmv"],
                "supported_audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"]}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                defaults.update(json.load(f))
        except:
            pass
    return defaults

def save_config(cfg):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)

def format_size(kb):
    if kb < 1024:
        return f"{kb} KB"
    return f"{kb/1024:.1f} MB"

def redraw_progress():
    os.system('cls' if os.name == 'nt' else 'clear')
    print("=" * 75)
    print("           音视频合成工具 v3.0 - 并行合成")
    print("=" * 75)
    print()

    with progress_lock:
        items = sorted(progress_data.items(), key=lambda x: x[0])

    if not items:
        return

    # 表头
    print(f"{'#':>3}  {'文件名':<40} {'状态':<6} {'进度':<20} {'大小'}")
    print("-" * 75)

    for idx, data in items:
        base = data["base"][:38]
        status = data["status"]
        pct = data["pct"]
        speed = data["speed"]
        size_str = data["size"]

        if status == "等待中":   status_show = "等待"
        elif status == "合成中": status_show = "合成"
        elif status == "完成":   status_show = "OK"
        elif status == "失败":   status_show = "失败"
        else:                    status_show = status[:4]

        bar_len = 18
        filled = int(round(bar_len * pct / 100))
        bar = "#" * filled + " " * (bar_len - filled)

        if status == "合成中":
            progress_str = f"[{bar}] {pct:>5.1f}% {speed}"
        elif status == "完成":
            progress_str = f"[{'#' * bar_len}] 100.0%"
        elif status == "失败":
            progress_str = f"[{' ' * bar_len}] 失败"
        else:
            progress_str = f"[{' ' * bar_len}] {(pct if pct>0 else 0):.0f}%"

        print(f"{idx+1:>3}  {base:<40} {status_show:<6} {progress_str:<20} {size_str}")

    print("-" * 75)

def update_progress(index, base, pct=0, speed="", status="等待中", size="", force_redraw=False):
    with progress_lock:
        if index not in progress_data:
            progress_data[index] = {"base": base, "pct": 0, "speed": "", "status": "等待中", "size": ""}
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
        if not os.path.isfile(fp): continue
        base, ext = os.path.splitext(f)
        if ext.lower() in video_exts and '(合成)' not in base:
            video_map[base] = fp

    pairs = []
    for base, vp in video_map.items():
        for exist_f in files:
            exist_base, exist_ext = os.path.splitext(exist_f)
            if exist_base == base and exist_ext.lower() in [e.lower() for e in cfg.get("supported_audio", [".mp3"])]:
                ap = os.path.join(path, exist_f)
                if os.path.isfile(ap):
                    pairs.append((base, vp, ap, exist_ext))
                    break
    return pairs

def get_unique_output(path, base):
    out = os.path.join(path, f"{base}(合成).mp4")
    if not os.path.exists(out): return out
    i = 1
    while os.path.exists(out):
        out = os.path.join(path, f"{base}(合成)({i}).mp4")
        i += 1
    return out

def read_stderr(proc, log_queue, index, base_name):
    """子线程读取 stderr，逐行解析进度"""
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
            update_progress(index, base_name, pct, speed_str, "合成中")
            redraw_needed.set()

    proc.stderr.close()

def merge_one_with_progress(index, video, audio, output, offset_sec=0):
    base = os.path.basename(video)
    base_name = os.path.splitext(base)[0]
    vsize = format_size(os.path.getsize(video) // 1024)
    asize = format_size(os.path.getsize(audio) // 1024)
    update_progress(index, base_name, 0, "", "合成中", f"{vsize}+{asize}")
    redraw_needed.set()

    cmd = [FFMPEG, "-i", video, "-i", audio]
    if offset_sec != 0:
        cmd += ["-itsoffset", str(offset_sec)]
    cmd += ["-c:v", "copy", "-c:a", "aac",
            "-map", "0:v:0", "-map", "1:a:0",
            "-shortest", "-y", output]

    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=0)

        # 启动子线程读 stderr
        reader = threading.Thread(target=read_stderr, args=(proc, None, index, base_name), daemon=True)
        reader.start()

        proc.wait()
        reader.join(timeout=5)

        if os.path.exists(output) and os.path.getsize(output) > 0:
            size_kb = os.path.getsize(output) // 1024
            update_progress(index, base_name, 100, "", "完成", format_size(size_kb))
            redraw_needed.set()
            return True, size_kb
        else:
            update_progress(index, base_name, 0, "", "失败")
            redraw_needed.set()
            return False, 0
    except Exception as e:
        update_progress(index, base_name, 0, "", "失败")
        redraw_needed.set()
        return False, 0

# ----- 主程序 -----
def main():
    global running
    if os.name == 'nt':
        os.system('chcp 65001 > nul')

    if not os.path.exists(FFMPEG):
        input("错误: 未找到 ffmpeg.exe\n按回车退出...")
        return

    cfg = load_config()

    target_dir = os.getcwd()
    if len(sys.argv) > 1:
        for a in [a.strip('"') for a in sys.argv[1:]]:
            if os.path.isdir(a): target_dir = a; break
            elif os.path.isfile(a): target_dir = os.path.dirname(a); break

    os.system('cls' if os.name == 'nt' else 'clear')
    print("=" * 75)
    print("           音视频合成工具 v3.0 - 并行合成")
    print("=" * 75)
    print()
    print(f"  扫描目录: {target_dir}")
    print()

    pairs = scan_directory(target_dir, cfg)
    if not pairs:
        print("  未找到匹配的视频+音频文件对")
        input("\n  按回车退出...")
        return

    print("-" * 75)
    print(f"  找到 {len(pairs)} 对待合成文件:")
    print("-" * 75)
    h = f"  {'#':>3}  {'文件名':<38} {'视频':<8} {'视频大小':<10} {'音频':<8} {'音频大小':<10}"
    print(h)
    print("  " + "-" * 71)
    for i, (base, v, a, ae) in enumerate(pairs):
        vext = os.path.splitext(v)[1]; vs = format_size(os.path.getsize(v)//1024)
        as_ = format_size(os.path.getsize(a)//1024)
        dn = base if len(base) <= 36 else base[:33] + "..."
        print(f"  [{i+1:>2}] {dn:<38} {vext:<8} {vs:<10} {ae:<8} {as_:<10}")
    print("  " + "-" * 71)
    print()

    confirm = input("  确认合成这些文件? (y/回车=确认, n=取消): ").strip().lower()
    if confirm == 'n':
        print("\n  已取消"); input("\n  按回车退出..."); return

    offset_input = input("\n  音频偏移(秒)，正数=延后，负数=提前，默认0: ").strip()
    offset_sec = float(offset_input) if offset_input else 0
    print()

    # 初始化进度
    for i, (base, v, a, ae) in enumerate(pairs):
        vs = format_size(os.path.getsize(v)//1024)
        as_ = format_size(os.path.getsize(a)//1024)
        update_progress(i, base, 0, "", "等待中", f"{vs}+{as_}")

    redraw_progress()

    max_workers = min(cfg.get("max_workers", MAX_WORKERS), len(pairs))
    success_list = []
    fail_list = []

    # 启动界面刷新线程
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
                if ok: success_list.append((base, vp, ap))
                else: fail_list.append(base)
            except:
                fail_list.append(base)

    running = False
    redraw_needed.set()
    time.sleep(0.5)
    redraw_progress()

    print(f"\n{'=' * 75}")
    print(f"  完成!  成功: {len(success_list)}  失败: {len(fail_list)}")
    print(f"  输出目录: {target_dir}")
    print(f"{'=' * 75}")
    print()

    if len(success_list) == 0:
        print("  没有成功合成的文件。")
        input("\n  按回车退出...")
        return

    print("  请选择后续操作:")
    print("    1. 直接完成 (保留源文件)")
    print("    2. 合成并删除源文件")
    default_action = cfg.get("default_action", "1")
    action = input(f"\n  请输入 [1/2] (默认 {default_action}): ").strip() or default_action
    cfg["default_action"] = action
    save_config(cfg)

    if action == "2":
        print("\n  [!] 警告: 即将删除源文件!")
        confirm_del = input("  确认删除? (y=确认, 回车=取消): ").strip().lower()
        if confirm_del == 'y':
            deleted = 0
            for base, vp, ap in success_list:
                try:
                    os.remove(vp); os.remove(ap)
                    print(f"  已删除: {base}")
                    deleted += 1
                except Exception as e:
                    print(f"  删除失败: {base} - {e}")
            print(f"\n  已删除 {deleted} 对源文件")

    if cfg.get("enable_log", True):
        with open(os.path.join(target_dir, "merge_log.txt"), 'a', encoding='utf-8') as f:
            f.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] 合并 {len(success_list)}/{len(pairs)} 个\n")
            for base, vp, ap in success_list:
                f.write(f"  + {base}(合成).mp4\n")

    print()
    input("  按回车退出...")

if __name__ == '__main__':
    main()
