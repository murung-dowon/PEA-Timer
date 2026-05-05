# 📱 PEA Timer - iOS Shortcut 가이드

맥 앱과 **같은 Notion DB**에 기록. 별도 앱 설치 없이 iOS 기본 단축어 앱만 사용.

---

## 구조

단축어 2개 만들면 됨.

| 단축어 | 역할 |
|---|---|
| **PEA Start** | 모드 선택 → 타이머 시작 (상태 저장) |
| **PEA Stop** | 경과 시간 계산 → Notion 기록 |

> 홈 화면에 추가하거나, 액션 버튼 (iPhone 15 Pro 이상)에 등록하면 진짜 앱처럼 씀.

---

## 사전 준비

**Notion 토큰과 DB ID** (맥 앱 설정할 때 쓴 거 그대로)
- Token: `secret_xxx...`
- Database ID: `919e69bd0e254e99a3b08fb3150c5472`

---

## 단축어 1: PEA Start

**단축어 앱 → + → 아래 액션 순서대로 추가**

---

### 액션 1 — 모드 선택
```
[목록에서 선택]
  프롬프트: "어떤 모드?"
  항목:
    📋 Plan
    ⚡ Execute
    🗂 Arrange
```
→ 결과를 변수 **Mode** 에 저장

---

### 액션 2 — 현재 시각 저장
```
[현재 날짜 가져오기]
```
→ 결과를 변수 **StartDate** 에 저장

---

### 액션 3 — 시작 시각 텍스트 포맷
```
[날짜 포맷 지정]
  날짜: StartDate
  포맷: 사용자 설정 → HH:mm:ss
```
→ 결과를 변수 **StartTimeStr** 에 저장

---

### 액션 4 — 날짜 텍스트 포맷
```
[날짜 포맷 지정]
  날짜: StartDate
  포맷: 사용자 설정 → yyyy-MM-dd
```
→ 결과를 변수 **DateStr** 에 저장

---

### 액션 5 — Unix timestamp 저장 (경과 시간 계산용)
```
[날짜 포맷 지정]
  날짜: StartDate
  포맷: 사용자 설정 → yyyy-MM-dd HH:mm:ss
```
→ 결과를 변수 **StartTimestamp** 에 저장

---

### 액션 6 — 상태 파일 저장
```
[텍스트]
내용:
{
  "mode": "[Mode]",
  "date": "[DateStr]",
  "start_time": "[StartTimeStr]",
  "start_timestamp": "[StartTimestamp]"
}
```
→ 결과를 변수 **StateJSON** 에 저장

```
[파일에 저장]
  파일: iCloud Drive/Shortcuts/pea_state.json
  덮어쓰기: 켬
```

---

### 액션 7 — 알림
```
[알림 표시]
  제목: PEA Timer ▶
  본문: [Mode] 시작!
```

---

## 단축어 2: PEA Stop

---

### 액션 1 — 상태 파일 읽기
```
[파일 가져오기]
  경로: iCloud Drive/Shortcuts/pea_state.json
```
→ 결과를 변수 **StateFile** 에 저장

---

### 액션 2 — JSON 파싱
```
[사전에서 값 가져오기]  ← 4번 반복
  키: mode       → 변수 Mode
  키: date       → 변수 DateStr
  키: start_time → 변수 StartTimeStr
  키: start_timestamp → 변수 StartTimestamp
  입력: StateFile
```

---

### 액션 3 — 현재 시각
```
[현재 날짜 가져오기]
```
→ 변수 **EndDate**

```
[날짜 포맷 지정]
  날짜: EndDate
  포맷: HH:mm:ss
```
→ 변수 **EndTimeStr**

---

### 액션 4 — 경과 시간 계산
```
[날짜 포맷 지정]
  날짜: EndDate
  포맷: yyyy-MM-dd HH:mm:ss
```
→ 변수 **EndTimestamp**

```
[날짜 사이의 시간 가져오기]
  시작: StartTimestamp  (날짜로 변환됨)
  종료: EndTimestamp
  단위: 초
```
→ 변수 **DurationSec**

```
[계산]
  입력: DurationSec / 60
  반올림: 소수점 1자리
```
→ 변수 **DurationMin**

---

### 액션 5 — 세션 제목 생성
```
[텍스트]
[Mode] | [DateStr] [EndTimeStr]
```
→ 변수 **SessionTitle**

---

### 액션 6 — Notion API 호출
```
[URL의 내용 가져오기]
  URL: https://api.notion.com/v1/pages
  방법: POST
  헤더:
    Authorization       Bearer secret_여기에토큰입력
    Notion-Version      2022-06-28
    Content-Type        application/json
  본문 유형: JSON
  본문:
{
  "parent": { "database_id": "919e69bd0e254e99a3b08fb3150c5472" },
  "properties": {
    "Session": {
      "title": [{ "text": { "content": "[SessionTitle]" } }]
    },
    "Mode": {
      "select": { "name": "[Mode 앞 이모지 제거 버전]" }
    },
    "Date": {
      "date": { "start": "[DateStr]" }
    },
    "Duration (min)": { "number": [DurationMin] },
    "Duration (sec)": { "number": [DurationSec] },
    "Start Time": {
      "rich_text": [{ "text": { "content": "[StartTimeStr]" } }]
    },
    "End Time": {
      "rich_text": [{ "text": { "content": "[EndTimeStr]" } }]
    }
  }
}
```

> ⚠️ **Mode 이모지 처리**: Mode 변수에서 이모지+공백 제거 필요.
> "📋 Plan" → "Plan" 으로 바꾸려면 `[텍스트 바꾸기]` 액션 3개 추가:
> - `📋 ` → `` (공백)
> - `⚡ ` → ``
> - `🗂 ` → ``

---

### 액션 7 — 상태 파일 삭제 + 완료 알림
```
[파일 삭제]
  경로: iCloud Drive/Shortcuts/pea_state.json
```

```
[알림 표시]
  제목: PEA Timer ✅
  본문: [Mode] [DurationMin]분 기록 완료 → Notion 업로드!
```

---

## 홈 화면 추가

1. 단축어 앱 → 해당 단축어 길게 누르기
2. **홈 화면에 추가**
3. 아이콘 커스텀 가능 (SF Symbol or 이미지)

## 액션 버튼 등록 (iPhone 15 Pro / 16)

설정 → 액션 버튼 → 단축어 → PEA Start 선택
→ 버튼 한 번 = 모드 선택 팝업 뜸

---

## 흐름 요약

```
[PEA Start]
  모드 선택 → iCloud에 상태 저장 → 알림

      ... 작업 중 ...

[PEA Stop]
  상태 읽기 → 경과 시간 계산 → Notion API 전송 → 완료 알림
```

맥 앱이랑 같은 Notion DB에 쌓이니까 한 곳에서 전체 기록 조회 가능 🎉
