# -*- coding: utf-8 -*-
"""音视频合成工具 (GUI版) - 使用 tkinter 编写"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import os
import sys
import threading

def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, 'ffmpeg.exe')

FFMPEG_PATH = get_ffmpeg_path()

class App:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("音视频合成工具")
        self.window.geometry("680x520")
        self.window.resizable(False, False)
        self.running = False
        self._build_ui()

    def _build_ui(self):
        title = tk.Label(self.window, text="音视频合成工具",
                        font=("Microsoft YaHei", 16, "bold"))
        title.pack(pady=(15, 10))

        mode_frame = tk.Frame(self.window)
        mode_frame.pack(fill='x', padx=20, pady=5)
        tk.Label(mode_frame, text="选择模式：").pack(side='left')
        self.mode_var = tk.StringVar(value="directory")
        tk.Radiobutton(mode_frame, text="处理整个目录", variable=self.mode_var,
                      value="directory", command=self._on_mode_change).pack(side='left', padx=5)
        tk.Radiobutton(mode_frame, text="选择单个文件", variable=self.mode_var,
                      value="single", command=self._on_mode_change).pack(side='left', padx=5)

        self.file_frame = tk.LabelFrame(self.window, text="文件选择", padx=10, pady=10)
        self.file_frame.pack(fill='x', padx=20, pady=10)

        tk.Label(self.file_frame, text="视频(.mp4)：").grid(row=0, column=0, sticky='w', pady=3)
        self.video_entry = tk.Entry(self.file_frame, width=45)
        self.video_entry.grid(row=0, column=1, padx=5, pady=3)
        tk.Button(self.file_frame, text="选择...", command=self._select_video).grid(row=0, column=2, padx=3)

        tk.Label(self.file_frame, text="音频(.mp3)：").grid(row=1, column=0, sticky='w', pady=3)
        self.audio_entry = tk.Entry(self.file_frame, width=45)
        self.audio_entry.grid(row=1, column=1, padx=5, pady=3)
        tk.Button(self.file_frame, text="选择...", command=self._select_audio).grid(row=1, column=2, padx=3)

        self.dir_frame = tk.LabelFrame(self.window, text="目标文件夹", padx=10, pady=10)
        self.dir_frame.pack(fill='x', padx=20, pady=5)
        self.dir_entry = tk.Entry(self.dir_frame, width=55)
        self.dir_entry.insert(0, os.getcwd())
        self.dir_entry.pack(side='left', padx=(0, 5))
        tk.Button(self.dir_frame, text="浏览...", command=self._select_dir).pack(side='left')

        log_frame = tk.LabelFrame(self.window, text="输出", padx=5, pady=5)
        log_frame.pack(fill='both', expand=True, padx=20, pady=10)
        self.log_text = tk.Text(log_frame, height=8, bg='#1e1e1e', fg='#00ff00',
                               font=('Consolas', 9), state='disabled', wrap='word')
        self.log_text.pack(fill='both', expand=True)

        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=10)
        self.start_btn = tk.Button(btn_frame, text="开始合成", font=("Microsoft YaHei", 10, "bold"),
                                  bg="#009832", fg="white", width=15, command=self._start_merge)
        self.start_btn.pack(side='left', padx=5)
        tk.Button(btn_frame, text="打开目录", width=12, command=self._open_dir).pack(side='left', padx=5)

        self._on_mode_change()
        self._log("就绪，请选择模式并开始合成...\n")

    def _log(self, msg):
        self.log_text.config(state='normal')
        self.log_text.insert('end', msg)
        self.log_text.see('end')
        self.log_text.config(state='disabled')
        self.window.update()

    def _on_mode_change(self):
        state = 'normal' if self.mode_var.get() == 'single' else 'disabled'
        self.video_entry.config(state=state)
        self.audio_entry.config(state=state)

    def _select_video(self):
        p = filedialog.askopenfilename(title="选择视频文件", filetypes=[("MP4文件", "*.mp4")])
        if p: self.video_entry.delete(0, 'end'); self.video_entry.insert(0, p)

    def _select_audio(self):
        p = filedialog.askopenfilename(title="选择音频文件", filetypes=[("MP3文件", "*.mp3")])
        if p: self.audio_entry.delete(0, 'end'); self.audio_entry.insert(0, p)

    def _select_dir(self):
        p = filedialog.askdirectory(title="选择目录")
        if p: self.dir_entry.delete(0, 'end'); self.dir_entry.insert(0, p)

    def _open_dir(self):
        p = self.dir_entry.get()
        if os.path.exists(p): os.startfile(p)

    def _merge_one(self, video, audio, output):
        cmd = [FFMPEG_PATH, "-i", video, "-i", audio, "-c:v", "copy", "-c:a", "aac",
               "-map", "0:v:0", "-map", "1:a:0", "-shortest", "-y", output]
        subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if os.path.exists(output) and os.path.getsize(output) > 0:
            return True, os.path.getsize(output) // 1024
        return False, 0

    def _start_merge(self):
        if self.running: return
        self.running = True
        self.start_btn.config(state='disabled', text="合成中...")
        self._clear_log()
        threading.Thread(target=self._do_merge, daemon=True).start()

    def _clear_log(self):
        self.log_text.config(state='normal')
        self.log_text.delete('1.0', 'end')
        self.log_text.config(state='disabled')

    def _do_merge(self):
        try:
            if self.mode_var.get() == 'directory': self._merge_directory()
            else: self._merge_single()
        except Exception as e: self._log(f"\n错误：{str(e)}\n")
        finally: self.running = False; self.start_btn.config(state='normal', text="开始合成")

    def _merge_directory(self):
        d = self.dir_entry.get()
        if not os.path.isdir(d): self._log(f"目录不存在：{d}\n"); return
        mp3_set = {os.path.splitext(f)[0] for f in os.listdir(d) if f.lower().endswith('.mp3') and os.path.isfile(os.path.join(d, f))}
        pairs = []
        for f in os.listdir(d):
            fp = os.path.join(d, f)
            if not os.path.isfile(fp): continue
            base, ext = os.path.splitext(f)
            if ext.lower() == '.mp4' and '(合成)' not in base and base in mp3_set:
                pairs.append((base, fp, os.path.join(d, base + '.mp3')))
        if not pairs: self._log("未找到匹配的 MP4+MP3 文件对\n"); return
        self._log(f"找到 {len(pairs)} 对待合成文件：\n")
        success = fail = 0
        for i, (base, vp, ap) in enumerate(pairs):
            out = os.path.join(d, f"{base}(合成).mp4")
            self._log(f"[{i+1}/{len(pairs)}] {base}... ")
            ok, sz = self._merge_one(vp, ap, out)
            if ok: self._log(f"OK! {sz} KB\n"); success += 1
            else: self._log(f"失败\n"); fail += 1
        self._log(f"\n完成！成功 {success} 个，失败 {fail} 个\n")

    def _merge_single(self):
        v = self.video_entry.get().strip(); a = self.audio_entry.get().strip()
        if not v or not a: self._log("请先选择视频和音频文件\n"); return
        if not os.path.exists(v) or not os.path.exists(a): self._log("文件不存在\n"); return
        base = os.path.splitext(os.path.basename(v))[0]
        od = self.dir_entry.get()
        os.makedirs(od, exist_ok=True)
        out = os.path.join(od, f"{base}(合成).mp4")
        self._log(f"正在合成...\n  视频: {v}\n  音频: {a}\n")
        ok, sz = self._merge_one(v, a, out)
        if ok: self._log(f"合成成功！({sz} KB)\n")
        else: self._log(f"合成失败\n")

    def run(self):
        self.window.mainloop()

if __name__ == "__main__":
    if not os.path.exists(FFMPEG_PATH):
        messagebox.showerror("错误", "未找到 ffmpeg.exe")
        sys.exit(1)
    App().run()
