#!/usr/bin/env python3
"""
PEA Timer - Plan / Execute / Arrange 맥 메뉴바 타이머
세션 종료 시 Notion DB에 자동 기록
"""

import rumps
import time
import json
import os
import threading
from datetime import datetime, date
from dotenv import load_dotenv
from Foundation import NSBundle

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

# 독(Dock)에 아이콘을 띄우지 않고 메뉴바에서만 백그라운드로 실행
info = NSBundle.mainBundle().infoDictionary()
info["LSUIElement"] = "1"

# ─────────────────────────────────────────────
# 노션 설정
# ─────────────────────────────────────────────
NOTION_DATABASE_ID = os.environ.get("NOTION_DATABASE_ID")
if not NOTION_DATABASE_ID:
    raise SystemExit(
        "NOTION_DATABASE_ID가 설정되지 않았습니다.\n"
        f"{os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')} 파일을 만들고\n"
        "  NOTION_DATABASE_ID=<노션 DB ID 32자>\n"
        "를 넣어주세요. (.env.example 참고)"
    )

CONFIG_DIR = os.path.expanduser("~/Library/Application Support/PEA-Timer")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
LOG_FILE = os.path.join(CONFIG_DIR, "offline_log.json")  # 노션 실패시 로컬 백업


def load_config():
    os.makedirs(CONFIG_DIR, exist_ok=True)
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {}


def save_config(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)


def log_offline(entry):
    """노션 실패시 로컬 파일에 백업"""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    logs = []
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r") as f:
            logs = json.load(f)
    logs.append(entry)
    with open(LOG_FILE, "w") as f:
        json.dump(logs, f, indent=2, ensure_ascii=False)


def post_to_notion(token, mode, start_datetime, end_datetime, duration_sec, note=""):
    """노션 DB에 세션 기록 추가 (별도 스레드에서 호출)
    start_datetime / end_datetime: 'YYYY-MM-DDTHH:MM:SS' 형식
    """
    try:
        from notion_client import Client
        notion = Client(auth=token)

        duration_min = round(duration_sec / 60, 1)
        label = MODE_LABEL.get(mode, mode)
        session_title = f"{label} | {end_datetime}"

        notion.pages.create(
            parent={"database_id": NOTION_DATABASE_ID},
            properties={
                "Session": {
                    "title": [{"text": {"content": session_title}}]
                },
                "Mode": {
                    "select": {"name": label}
                },
                "Date": {
                    "date": {
                        "start": start_datetime,
                        "end":   end_datetime,
                    }
                },
                "Duration (min)": {
                    "number": duration_min
                },
                "Duration (sec)": {
                    "number": round(duration_sec, 1)
                },
                "Note": {
                    "rich_text": [{"text": {"content": note}}]
                },
            }
        )
        return True, None
    except ImportError:
        return False, "notion-client 미설치"
    except Exception as e:
        return False, str(e)


# ─────────────────────────────────────────────
MODES = {
    "Plan":    "📋",
    "Execute": "⚡️",
    "Arrange": "🧹",
}
MODE_LIST = ["Plan", "Execute", "Arrange"]
MODE_LABEL = {m: f"{e} {m}" for m, e in MODES.items()}  # e.g. "📋 Plan"


def local_iso_now():
    """현재 로컬 시각을 Notion이 인식하는 ISO 형식으로 반환 (e.g. 2026-04-05T14:30:00+09:00)"""
    now = datetime.now().astimezone()
    offset = now.strftime("%z")          # '+0900'
    offset_fmt = offset[:3] + ":" + offset[3:]  # '+09:00'
    return now.strftime("%Y-%m-%dT%H:%M:%S") + offset_fmt


def fmt_seconds(secs):
    secs = int(secs)
    h = secs // 3600
    m = (secs % 3600) // 60
    s = secs % 60
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


class PEATimerApp(rumps.App):
    def __init__(self):
        super().__init__("PEA", title="⏱ --:--")

        self.config = load_config()
        self.notion_token = self.config.get("notion_token", "")

        self.current_mode = None
        self.mode_start_time = None
        self.session_start_wall = None   # 세션 시작 시각 (HH:MM:SS)
        self.paused = False
        self.pause_start_time = None
        self.elapsed_before_pause = 0

        self.session_totals = {m: 0.0 for m in MODE_LIST}

        self._build_menu()

        # 토큰 없으면 시작 시 안내
        if not self.notion_token:
            rumps.notification(
                title="PEA Timer",
                subtitle="노션 토큰을 설정해주세요",
                message="메뉴 → ⚙️ 노션 토큰 설정",
                sound=False
            )

    def _build_menu(self):
        self.menu.clear()

        for mode in MODE_LIST:
            emoji = MODES[mode]
            self.menu.add(rumps.MenuItem(
                f"{emoji} {mode}",
                callback=self._make_mode_callback(mode)
            ))

        self.menu.add(rumps.separator)

        self.pause_item = rumps.MenuItem("⏸ 일시정지", callback=self.toggle_pause)
        self.menu.add(self.pause_item)
        self.menu.add(rumps.MenuItem("⏹ 정지 & 기록", callback=self.stop_and_log))

        self.menu.add(rumps.separator)

        self.menu.add(rumps.MenuItem("📊 오늘 요약", callback=self.show_summary))
        self.menu.add(rumps.MenuItem("🔗 노션 DB 열기", callback=self.open_notion_db))

        self.menu.add(rumps.separator)

        self.menu.add(rumps.MenuItem("⚙️ 노션 토큰 설정", callback=self.set_notion_token))

    def _make_mode_callback(self, mode):
        def callback(_):
            self.switch_mode(mode)
        return callback

    def switch_mode(self, new_mode):
        if self.current_mode is not None:
            self._flush_session(note="모드 전환")

        self.current_mode = new_mode
        self.mode_start_time = time.time()
        self.session_start_wall = local_iso_now()
        self.elapsed_before_pause = 0
        self.paused = False
        self.pause_start_time = None
        self.pause_item.title = "⏸ 일시정지"

        rumps.notification(
            title="PEA Timer",
            subtitle=f"{MODES[new_mode]} {new_mode} 시작!",
            message="",
            sound=False
        )

    def _current_elapsed(self):
        if self.current_mode is None:
            return 0
        if self.paused:
            return self.elapsed_before_pause
        return self.elapsed_before_pause + (time.time() - self.mode_start_time)

    def _flush_session(self, note=""):
        """현재 세션을 노션에 기록 (비동기)"""
        if self.current_mode is None:
            return

        elapsed = self._current_elapsed()
        self.session_totals[self.current_mode] += elapsed

        mode = self.current_mode
        start_datetime = self.session_start_wall or local_iso_now()
        end_datetime   = local_iso_now()

        entry = {
            "mode": mode,
            "start_datetime": start_datetime,
            "end_datetime":   end_datetime,
            "duration_sec": round(elapsed, 1),
            "note": note
        }

        token = self.notion_token

        def _upload():
            if token:
                ok, err = post_to_notion(token, mode, start_datetime, end_datetime, elapsed, note)
                if not ok:
                    log_offline(entry)
                    rumps.notification(
                        title="PEA Timer ⚠️",
                        subtitle="노션 기록 실패 → 로컬에 백업",
                        message=err or "",
                        sound=False
                    )
            else:
                log_offline(entry)

        threading.Thread(target=_upload, daemon=True).start()

    def toggle_pause(self, _):
        if self.current_mode is None:
            return
        if not self.paused:
            self.elapsed_before_pause += time.time() - self.mode_start_time
            self.paused = True
            self.pause_item.title = "▶ 재개"
            self.title = f"{MODES[self.current_mode]} {self.current_mode[0]} ⏸"
        else:
            self.mode_start_time = time.time()
            self.paused = False
            self.pause_item.title = "⏸ 일시정지"

    def stop_and_log(self, _):
        if self.current_mode is None:
            return
        self._flush_session(note="")
        prev_mode = self.current_mode
        elapsed = self._current_elapsed()

        self.current_mode = None
        self.paused = False
        self.elapsed_before_pause = 0
        self.title = "⏱ --:--"
        self.pause_item.title = "⏸ 일시정지"

        rumps.notification(
            title="PEA Timer ✅",
            subtitle=f"{MODES[prev_mode]} {prev_mode} 기록 완료",
            message=f"⏱ {fmt_seconds(elapsed)} → 노션 업로드 중",
            sound=False
        )

    def show_summary(self, _):
        lines = [f"📅 {date.today().isoformat()}\n"]
        total = 0
        for mode in MODE_LIST:
            secs = self.session_totals[mode]
            if mode == self.current_mode:
                secs += self._current_elapsed()
            total += secs
            lines.append(f"{MODES[mode]} {mode}: {fmt_seconds(secs)}")
        lines.append(f"\n⏱ 총: {fmt_seconds(total)}")
        rumps.alert(title="📊 오늘 요약", message="\n".join(lines), ok="닫기")

    def open_notion_db(self, _):
        import subprocess
        url = f"https://www.notion.so/{NOTION_DATABASE_ID.replace('-', '')}"
        subprocess.Popen(["open", url])

    def set_notion_token(self, _):
        """노션 Integration 토큰 입력"""
        window = rumps.Window(
            title="⚙️ 노션 토큰 설정",
            message=(
                "Notion Integration Token을 입력하세요.\n\n"
                "📌 발급 방법:\n"
                "1. notion.so/my-integrations 접속\n"
                "2. New integration 생성\n"
                "3. secret_xxx... 토큰 복사\n"
                "4. PEA Timer DB에 integration 연결\n"
                "   (DB 우상단 ··· → Connect to → integration 선택)"
            ),
            default_text=self.notion_token,
            ok="저장",
            cancel="취소",
            dimensions=(400, 24)
        )
        response = window.run()
        if response.clicked and response.text.strip():
            self.notion_token = response.text.strip()
            self.config["notion_token"] = self.notion_token
            save_config(self.config)
            rumps.notification(
                title="PEA Timer",
                subtitle="✅ 노션 토큰 저장 완료",
                message="이제 세션 종료 시 자동으로 노션에 기록됩니다!",
                sound=False
            )

    @rumps.timer(1)
    def update_title(self, _):
        if self.current_mode is None:
            self.title = "⏱ --:--"
            return
        if self.paused:
            return
        elapsed = self._current_elapsed()
        emoji = MODES[self.current_mode]
        self.title = f"{emoji} {self.current_mode[0]} {fmt_seconds(elapsed)}"


if __name__ == "__main__":
    app = PEATimerApp()
    app.run()
