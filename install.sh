#!/bin/bash
# PEA Timer 설치 스크립트
# 실행: chmod +x install.sh && ./install.sh

set -e

# ─────────────────────────────────────
CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

APP_DIR="$HOME/.pea-timer"
PLIST_PATH="$HOME/Library/LaunchAgents/com.pea-timer.plist"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo ""
echo -e "${CYAN}⏱  PEA Timer 설치 시작${NC}"
echo "──────────────────────────────────"

# ─── 1. 앱 디렉토리 생성 ───────────────
mkdir -p "$APP_DIR"
echo -e "${GREEN}✅ 앱 디렉토리 생성:${NC} $APP_DIR"

# ─── 2. 스크립트 복사 ──────────────────
cp "$SCRIPT_DIR/pea_timer.py" "$APP_DIR/"
echo -e "${GREEN}✅ 스크립트 복사 완료${NC}"

# ─── 2-1. .env 복사 (NOTION_DATABASE_ID 필수) ──
if [ -f "$SCRIPT_DIR/.env" ]; then
  cp "$SCRIPT_DIR/.env" "$APP_DIR/"
  echo -e "${GREEN}✅ .env 복사 완료${NC}"
else
  echo ""
  echo -e "${RED}❌ .env 파일이 없습니다.${NC}"
  echo -e "   ${YELLOW}$SCRIPT_DIR/.env${NC} 를 만들고 아래 내용을 넣어주세요:"
  echo ""
  echo -e "     ${CYAN}NOTION_DATABASE_ID=<노션 DB ID 32자>${NC}"
  echo ""
  echo -e "   (.env.example 참고) 그 다음 ./install.sh 를 다시 실행하세요."
  echo ""
  exit 1
fi

# ─── 3. 의존성 설치 ────────────────────
echo -e "${CYAN}📦 패키지 설치 중 (rumps, notion-client, python-dotenv)...${NC}"
pip3 install rumps notion-client python-dotenv --quiet --break-system-packages 2>/dev/null \
  || pip3 install rumps notion-client python-dotenv --quiet
echo -e "${GREEN}✅ 패키지 설치 완료${NC}"

# ─── 4. Python 경로 확인 ───────────────
PYTHON_PATH=$(which python3)
echo -e "${GREEN}✅ Python 경로:${NC} $PYTHON_PATH"

# ─── 5. LaunchAgent plist 생성 ─────────
mkdir -p "$HOME/Library/LaunchAgents"

cat > "$PLIST_PATH" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.pea-timer</string>
    <key>ProgramArguments</key>
    <array>
        <string>$PYTHON_PATH</string>
        <string>$APP_DIR/pea_timer.py</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <false/>
    <key>StandardErrorPath</key>
    <string>$APP_DIR/error.log</string>
    <key>StandardOutPath</key>
    <string>$APP_DIR/out.log</string>
</dict>
</plist>
EOF

echo -e "${GREEN}✅ LaunchAgent 등록 완료${NC}"

# ─── 6. 기존 인스턴스 종료 후 재시작 ──
launchctl unload "$PLIST_PATH" 2>/dev/null || true

# 혹시 실행 중인 기존 프로세스 종료
pkill -f "pea_timer.py" 2>/dev/null || true
sleep 0.5

launchctl load "$PLIST_PATH"
echo -e "${GREEN}✅ 앱 실행 완료${NC}"

# ─── 완료 메시지 ───────────────────────
echo ""
echo "──────────────────────────────────"
echo -e "${GREEN}🎉 PEA Timer 설치 완료!${NC}"
echo ""
echo -e "  ${YELLOW}▶ 지금 바로${NC} 상단 메뉴바에서 ⏱ 아이콘 확인"
echo -e "  ${YELLOW}▶ 다음 부팅부터${NC} 맥 켜지면 자동 실행"
echo ""
echo -e "  ${CYAN}📌 첫 실행 시${NC}: 메뉴바 ⏱ → ⚙️ 노션 토큰 설정"
echo ""
echo -e "  제거하려면: ${RED}./uninstall.sh${NC}"
echo "──────────────────────────────────"
echo ""
