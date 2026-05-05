#!/bin/bash
# PEA Timer 제거 스크립트
# 실행: chmod +x uninstall.sh && ./uninstall.sh

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

PLIST_PATH="$HOME/Library/LaunchAgents/com.pea-timer.plist"
APP_DIR="$HOME/.pea-timer"

echo ""
echo -e "${RED}🗑  PEA Timer 제거${NC}"
echo "──────────────────────────────────"

# LaunchAgent 언로드
launchctl unload "$PLIST_PATH" 2>/dev/null && \
  echo -e "${GREEN}✅ LaunchAgent 제거${NC}" || \
  echo "⚠️  LaunchAgent가 없거나 이미 종료됨"

# 프로세스 종료
pkill -f "pea_timer.py" 2>/dev/null && \
  echo -e "${GREEN}✅ 프로세스 종료${NC}" || true

# plist 파일 삭제
rm -f "$PLIST_PATH"

# 앱 디렉토리 삭제 여부 확인
echo ""
read -p "설정/기록 파일도 삭제할까요? (노션 토큰 등) [y/N]: " yn
if [[ "$yn" =~ ^[Yy]$ ]]; then
    rm -rf "$APP_DIR"
    echo -e "${GREEN}✅ 앱 디렉토리 삭제 완료${NC}"
else
    echo "📁 설정 파일은 유지됨: $APP_DIR"
fi

echo ""
echo -e "${GREEN}✅ PEA Timer 제거 완료${NC}"
echo "──────────────────────────────────"
echo ""
