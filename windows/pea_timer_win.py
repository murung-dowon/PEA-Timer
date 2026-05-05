#!/usr/bin/env python3
"""PEA Timer - Windows 시스템 트레이 타이머"""

import sys
import os
import json
import time
import threading
import requests
import tkinter as tk
from tkinter import messagebox
from datetime import datetime

try:
    import pystray
    from PIL import Image, ImageDraw, ImageFont
    from dotenv import load_dotenv
except ImportError:
    print("pip install pystray pillow requests python-dotenv")
    sys.exit(1)

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

# ─────────────────────────────────────────────
# 노션 설정
# ─────────────────────────────────────────────
NOTION_TOKEN       = os.environ["NOTION_TOKEN"]
NOTION_DATABASE_ID = os.environ["NOTION_DATABASE_ID"]

CONFIG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "PEA-Timer")
LOG_FILE   = os.path.join(CONFIG_DIR, "offline_log.json")

# ─────────────────────────────────────────────
# 모드 정의
# ─────────────────────────────────────────────
MODE_LIST  = ["Plan", "Execute", "Arrange"]
MODE_EMOJI = {"Plan": "📋", "Execute": "⚡", "Arrange": "🧹"}
MODE_LABEL = {m: f"{MODE_EMOJI[m]} {m}" for m in MODE_LIST}
MODE_COLOR = {
    "Plan":    (59,  130, 246),
    "Execute": (234, 100,  20),
    "Arrange": (34,  180,  90),
    None:      (70,   70,  70),
}

# ─────────────────────────────────────────────
# 유틸
# ─────────────────────────────────────────────
def ensure_dir():
    os.makedirs(CONFIG_DIR, exist_ok=True)

def local_iso_now():
    now = datetime.now().astimezone()
    offset = now.strftime("%z")
    return now.strftime("%Y-%m-%dT%H:%M:%S") + offset[:3] + ":" + offset[3:]

def fmt_seconds(secs):
    secs = int(secs)
    h, rem = divmod(secs, 3600)
    m, s   = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"

def log_offline(entry):
    ensure_dir()
    logs = []
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            try:
                logs = json.load(f)
            except Exception:
                pass
    logs.append(entry)
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=2, ensure_ascii=False)

def post_to_notion(mode, start_dt, end_dt, duration_sec, note=""):
    headers = {
        "Authorization":  f"Bearer {NOTION_TOKEN}",
        "Content-Type":   "application/json",
        "Notion-Version": "2022-06-28",
    }
    label = MODE_LABEL[mode]
    data  = {
        "parent": {"database_id": NOTION_DATABASE_ID},
        "properties": {
            "Session":        {"title":     [{"text": {"content": f"{label} | {end_dt}"}}]},
            "Mode":           {"select":    {"name": label}},
            "Date":           {"date":      {"start": start_dt, "end": end_dt}},
            "Duration (min)": {"number":    round(duration_sec / 60, 1)},
            "Duration (sec)": {"number":    round(duration_sec, 1)},
            "Note":           {"rich_text": [{"text": {"content": note}}]},
        },
    }
    try:
        r = requests.post(
            "https://api.notion.com/v1/pages",
            headers=headers, json=data, timeout=10
        )
        return r.status_code == 200, r.text
    except Exception as e:
        return False, str(e)

# ─────────────────────────────────────────────
# 트레이 아이콘 이미지 생성
# ─────────────────────────────────────────────
def _load_fonts():
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return (
                    ImageFont.truetype(path, 60),
                    ImageFont.truetype(path, 26),
                )
            except Exception:
                pass
    default = ImageFont.load_default()
    return default, default

FONT_BIG, FONT_SM = None, None

def make_icon(mode=None, time_str="--:--", paused=False):
    global FONT_BIG, FONT_SM
    if FONT_BIG is None:
        FONT_BIG, FONT_SM = _load_fonts()

    size = 128
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    bg = MODE_COLOR.get(mode, MODE_COLOR[None])
    if paused:
        bg = tuple(max(0, int(c * 0.55)) for c in bg)

    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=22, fill=bg)

    # 모드 이니셜 (중앙 상단)
    initial = mode[0] if mode else "·"
    draw.text((size // 2, 42), initial, font=FONT_BIG,
              fill=(255, 255, 255), anchor="mm")

    # 경과 시간 (하단)
    draw.text((size // 2, 95), time_str, font=FONT_SM,
              fill=(255, 255, 255, 210), anchor="mm")

    return img

# ─────────────────────────────────────────────
# 메인 앱
# ─────────────────────────────────────────────
class PEATimerApp:
    def __init__(self):
        self.current_mode         = None
        self.mode_start_time      = None
        self.session_start_wall   = None
        self.paused               = False
        self.pause_start_time     = None
        self.elapsed_before_pause = 0.0
        self.session_totals       = {m: 0.0 for m in MODE_LIST}
        self._lock                = threading.Lock()
        self.icon                 = None

    # ── 경과 시간 ──────────────────────────────
    def _elapsed(self):
        if self.current_mode is None:
            return 0.0
        if self.paused:
            return self.elapsed_before_pause
        return self.elapsed_before_pause + (time.time() - self.mode_start_time)

    # ── 모드 전환 ───────────────────────────────
    def _make_switch(self, mode):
        def _cb(icon, item):
            with self._lock:
                if self.current_mode:
                    self._flush(note="모드 전환")
                self.current_mode         = mode
                self.mode_start_time      = time.time()
                self.session_start_wall   = local_iso_now()
                self.elapsed_before_pause = 0.0
                self.paused               = False
            self._refresh_menu()
        return _cb

    # ── 일시정지 / 재개 ─────────────────────────
    def toggle_pause(self, icon, item):
        with self._lock:
            if self.current_mode is None:
                return
            if not self.paused:
                self.elapsed_before_pause += time.time() - self.mode_start_time
                self.paused = True
            else:
                self.mode_start_time = time.time()
                self.paused = False
        self._refresh_menu()

    # ── 정지 & 기록 ─────────────────────────────
    def stop_and_log(self, icon, item):
        with self._lock:
            if self.current_mode is None:
                return
            self._flush(note="")
            self.current_mode         = None
            self.paused               = False
            self.elapsed_before_pause = 0.0
        self._refresh_menu()

    # ── 오늘 요약 ───────────────────────────────
    def show_summary(self, icon, item):
        lines = [f"📅 {datetime.now().strftime('%Y-%m-%d')}\n"]
        total = 0.0
        for m in MODE_LIST:
            secs = self.session_totals[m]
            if m == self.current_mode:
                secs += self._elapsed()
            total += secs
            lines.append(f"{MODE_EMOJI[m]} {m}: {fmt_seconds(secs)}")
        lines.append(f"\n⏱ 합계: {fmt_seconds(total)}")

        def _show():
            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo("PEA Timer — 오늘 요약", "\n".join(lines))
            root.destroy()
        threading.Thread(target=_show, daemon=True).start()

    # ── 종료 ────────────────────────────────────
    def quit(self, icon, item):
        with self._lock:
            if self.current_mode:
                self._flush(note="앱 종료")
        icon.stop()

    # ── Notion 업로드 ───────────────────────────
    def _flush(self, note=""):
        """반드시 _lock 안에서 호출"""
        if self.current_mode is None:
            return
        elapsed  = self._elapsed()
        mode     = self.current_mode
        start_dt = self.session_start_wall or local_iso_now()
        end_dt   = local_iso_now()

        self.session_totals[mode] += elapsed
        entry = {
            "mode": mode, "start": start_dt, "end": end_dt,
            "duration_sec": round(elapsed, 1), "note": note,
        }

        def _upload():
            ok, err = post_to_notion(mode, start_dt, end_dt, elapsed, note)
            if not ok:
                log_offline(entry)
        threading.Thread(target=_upload, daemon=True).start()

    # ── 메뉴 빌드 ───────────────────────────────
    def _build_menu(self):
        items = []
        for m in MODE_LIST:
            label = f"✓  {m}" if self.current_mode == m else f"    {m}"
            items.append(pystray.MenuItem(label, self._make_switch(m)))

        items.append(pystray.Menu.SEPARATOR)

        if self.current_mode:
            pause_label = "▶  재개" if self.paused else "⏸  일시정지"
            items.append(pystray.MenuItem(pause_label, self.toggle_pause))
            items.append(pystray.MenuItem("⏹  정지 & 기록", self.stop_and_log))
            items.append(pystray.Menu.SEPARATOR)

        items.append(pystray.MenuItem("📊  오늘 요약", self.show_summary))
        items.append(pystray.Menu.SEPARATOR)
        items.append(pystray.MenuItem("❌  종료", self.quit))

        return pystray.Menu(*items)

    def _refresh_menu(self):
        if self.icon:
            self.icon.menu = self._build_menu()

    # ── 타이머 루프 (1초마다 아이콘 갱신) ────────
    def _ticker(self):
        while True:
            time.sleep(1)
            if self.icon is None:
                continue
            elapsed  = self._elapsed()
            time_str = fmt_seconds(elapsed) if self.current_mode else "--:--"
            tooltip  = f"PEA Timer  |  {self.current_mode or 'idle'}  {time_str}"
            try:
                self.icon.icon  = make_icon(self.current_mode, time_str, self.paused)
                self.icon.title = tooltip
            except Exception:
                pass

    # ── 실행 ────────────────────────────────────
    def run(self):
        ensure_dir()
        threading.Thread(target=self._ticker, daemon=True).start()

        self.icon = pystray.Icon(
            name  = "PEA Timer",
            icon  = make_icon(),
            title = "PEA Timer",
            menu  = self._build_menu(),
        )
        self.icon.run()


if __name__ == "__main__":
    PEATimerApp().run()
