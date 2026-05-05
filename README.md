# ⏱ PEA Timer - 맥 메뉴바 타이머

Plan / Execute / Arrange 시간을 메뉴바에서 간편하게 측정하고 기록하는 앱입니다.

---

## 🚀 설치 & 실행 방법

### 1단계 - rumps 설치 (처음 한 번만)

터미널 열고:

```bash
pip3 install rumps
```

안 되면:
```bash
pip3 install rumps --break-system-packages
```

또는 (conda/venv 쓰는 경우):
```bash
conda install -c conda-forge rumps
```

### 2단계 - 실행

```bash
python3 pea_timer.py
```

> 실행하면 상단 메뉴바에 ⏱ 아이콘이 뜹니다!

---

## 📖 사용법

| 메뉴 항목 | 설명 |
|---|---|
| 📋 Plan | Plan 모드 타이머 시작 |
| ⚡ Execute | Execute 모드 타이머 시작 |
| 🗂 Arrange | Arrange 모드 타이머 시작 |
| ⏸ 일시정지 / ▶ 재개 | 현재 타이머 일시정지/재개 |
| ⏹ 정지 | 타이머 정지 + 기록 저장 |
| 📊 오늘 요약 보기 | 오늘 각 모드별 누적 시간 확인 |
| 📁 기록 파일 열기 | JSON 기록 파일 폴더 열기 |
| 🗑 오늘 기록 초기화 | 오늘 데이터만 삭제 |

### 메뉴바 표시 예시
- `⏱ --:--` → 정지 상태
- `⚡ E 00:05:23` → Execute 모드, 5분 23초 경과
- `📋 P ⏸` → Plan 모드, 일시정지 중

---

## 💾 기록 저장 위치

```
~/Library/Application Support/PEA-Timer/records.json
```

JSON 형식으로 날짜별 누적 시간이 저장됩니다:

```json
{
  "2026-04-05": {
    "Plan": 1800.0,
    "Execute": 3600.5,
    "Arrange": 900.0
  },
  "sessions": [
    {
      "date": "2026-04-05",
      "mode": "Execute",
      "seconds": 3600.5,
      "ended_at": "15:30:00"
    }
  ]
}
```

---

## 💡 팁

- 모드 전환 시 자동으로 이전 모드 시간 저장됨
- 앱 종료 전에 반드시 **⏹ 정지** 누르기 (그래야 현재 세션 저장됨)
- 기록 JSON 파일을 Excel이나 Notion에 직접 import 가능

---

## 🔧 자동 시작 설정 (선택)

맥 부팅 시 자동 실행하려면:

```bash
# 자동 시작 스크립트 생성
cat > ~/Library/LaunchAgents/com.pea-timer.plist << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.pea-timer</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/path/to/pea_timer.py</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
</dict>
</plist>
EOF

launchctl load ~/Library/LaunchAgents/com.pea-timer.plist
```

> `/path/to/pea_timer.py` 부분을 실제 파일 경로로 바꿔주세요!
