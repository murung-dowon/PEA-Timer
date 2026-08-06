# ⏱ PEA Timer

맥 **메뉴바**에서 Plan / Execute / Arrange 시간을 재고, 세션이 끝나면 **노션 DB에 자동으로 기록**하는 앱입니다.

```
⚡️ E 00:05:23   ← 메뉴바에 이렇게 표시됩니다
```

- Dock에 아이콘이 뜨지 않고 메뉴바에서만 조용히 돕니다
- 맥을 켜면 자동으로 실행됩니다 (LaunchAgent 등록)
- 노션 업로드에 실패하면 로컬 파일에 백업해두므로 기록이 사라지지 않습니다

---

## 준비물

| 항목 | 비고 |
|---|---|
| macOS | 메뉴바 앱이라 맥 전용입니다 |
| Python 3 | 맥에 기본 설치된 `/usr/bin/python3` 로 충분합니다 |
| 노션 계정 | 기록을 저장할 DB와 Integration 토큰이 필요합니다 |

> **먼저 읽어주세요.** 이 앱은 노션 DB가 **없으면 실행되지 않습니다.**
> 아래 1단계를 건너뛰고 `./install.sh` 를 돌리면 설치가 중단됩니다.

---

## 1단계 — 노션 DB 준비

### 1-1. DB 만들기

노션에서 새 데이터베이스를 만들고, 아래 **6개 속성을 이름과 타입까지 정확히** 맞춰주세요.
하나라도 다르면 업로드가 실패합니다.

| 속성 이름 | 타입 |
|---|---|
| `Session` | Title |
| `Mode` | Select |
| `Date` | Date *(시작·종료 범위를 쓰므로 **End date** 옵션을 켜주세요)* |
| `Duration (min)` | Number |
| `Duration (sec)` | Number |
| `Note` | Text |

`Mode` 의 Select 옵션은 이모지까지 포함해 아래 3개여야 합니다:

```
📋 Plan
⚡️ Execute
🧹 Arrange
```

> 옵션을 미리 안 만들어도 노션이 자동 생성해주긴 하지만, 이모지가 조금이라도 다르면 별개 옵션으로 쪼개집니다.

### 1-2. DB ID 복사하기

DB를 브라우저에서 열고 주소창을 보면:

```
https://www.notion.so/<workspace>/a1b2c3d4e5f67890a1b2c3d4e5f67890?v=...
                                  └─────── 이 32자리가 DB ID ───────┘
```

`?v=` 앞의 32자리 문자열이 DB ID입니다.

### 1-3. Integration 토큰 발급 + DB에 연결

1. <https://www.notion.so/my-integrations> 접속 → **New integration** 생성
2. 발급된 **Internal Integration Secret** (`ntn_...` 또는 `secret_...`) 복사 — 나중에 3단계에서 씁니다
3. **DB로 돌아가서** 우측 상단 `···` → **Connections(연결)** → 방금 만든 integration 선택

> 3번을 빠뜨리는 실수가 가장 흔합니다. 토큰만 있고 DB에 연결을 안 하면
> 노션이 `object_not_found` 를 돌려주고 기록이 로컬 백업으로만 쌓입니다.

---

## 2단계 — 설치

```bash
git clone <이-저장소-주소> && cd PEA-Timer
```

`.env` 파일을 만들고 1-2에서 복사한 DB ID를 넣습니다:

```bash
cp .env.example .env
```

`.env` 를 열어 값을 채워주세요:

```
NOTION_DATABASE_ID=a1b2c3d4e5f67890a1b2c3d4e5f67890
```

> `.env` 는 `.gitignore` 에 있어 커밋되지 않습니다. 맥을 바꾸면 새로 만들어야 합니다.
> 토큰은 여기 넣지 않습니다 — 3단계에서 앱 안에 입력합니다.

이제 설치 스크립트를 실행합니다:

```bash
chmod +x install.sh && ./install.sh
```

스크립트가 하는 일:

1. `~/.pea-timer/` 에 `pea_timer.py` 와 `.env` 복사
2. `pip3 install rumps notion-client python-dotenv`
3. `~/Library/LaunchAgents/com.pea-timer.plist` 등록 → 부팅 시 자동 실행
4. 기존 인스턴스 종료 후 바로 실행

끝나면 **상단 메뉴바에 `⏱ --:--` 가 뜹니다.**

---

## 3단계 — 노션 토큰 입력

메뉴바 **⏱ → ⚙️ 노션 토큰 설정** 을 눌러 1-3에서 복사한 토큰을 붙여넣고 저장합니다.

토큰은 아래에 저장되며, 다시 설치해도 유지됩니다:

```
~/Library/Application Support/PEA-Timer/config.json
```

> 이 단계를 건너뛰면 타이머는 정상 동작하지만 노션에 올라가지 않고
> `offline_log.json` 에만 쌓입니다.

---

## 사용법

| 메뉴 | 하는 일 |
|---|---|
| 📋 Plan / ⚡️ Execute / 🧹 Arrange | 해당 모드로 타이머 시작 |
| ⏸ 일시정지 / ▶ 재개 | 현재 타이머 멈춤·재개 (멈춘 시간은 안 세어짐) |
| ⏹ 정지 & 기록 | 타이머 정지 + 노션에 세션 기록 |
| 📊 오늘 요약 | 모드별 누적 시간 확인 |
| 🔗 노션 DB 열기 | 기록 DB를 브라우저로 열기 |
| ⚙️ 노션 토큰 설정 | 토큰 입력·변경 |

### 메뉴바 표시

| 표시 | 의미 |
|---|---|
| `⏱ --:--` | 정지 상태 |
| `⚡️ E 05:23` | Execute 모드, 5분 23초 경과 |
| `📋 P ⏸` | Plan 모드, 일시정지 중 |

### 알아두면 좋은 것

- **모드를 바꾸면 이전 세션이 자동 저장됩니다.** Plan 중에 Execute를 누르면 Plan 세션이 `Note: 모드 전환` 으로 기록되고 바로 Execute가 시작됩니다.
- **하루를 마치면 ⏹ 정지 & 기록을 눌러주세요.** 타이머가 돌아가는 채로 맥을 끄면 그 세션은 기록되지 않습니다.
- **📊 오늘 요약은 앱이 실행된 이후의 누적입니다.** 맥을 재부팅하면 0부터 다시 셉니다. 진짜 하루치 합계는 노션 DB에서 보세요.
- 업로드는 백그라운드 스레드에서 처리되므로 정지를 눌러도 메뉴바가 멈추지 않습니다.

---

## 저장되는 파일

```
~/Library/Application Support/PEA-Timer/
├── config.json        # 노션 토큰
└── offline_log.json   # 노션 업로드 실패분 백업

~/.pea-timer/
├── pea_timer.py       # 설치된 실행본
├── .env               # NOTION_DATABASE_ID
├── error.log          # 에러 로그 ← 문제 생기면 여기부터
└── out.log
```

---

## 문제 해결

### 메뉴바에 아이콘이 안 떠요

십중팔구 앱이 시작하자마자 죽은 겁니다. 로그를 먼저 보세요:

```bash
cat ~/.pea-timer/error.log
```

| 로그에 보이는 것 | 원인 / 해결 |
|---|---|
| `NOTION_DATABASE_ID가 설정되지 않았습니다` | `.env` 를 안 만들었거나 값이 비었습니다. 2단계 참고 후 `./install.sh` 재실행 |
| `ModuleNotFoundError: rumps` (또는 `dotenv`, `notion_client`) | 패키지가 다른 파이썬에 깔렸습니다. 아래 "파이썬이 여러 개일 때" 참고 |
| 로그가 비었는데도 안 뜬다 | 메뉴바가 꽉 찼을 수 있습니다. 다른 메뉴바 앱을 잠깐 끄고 확인해보세요 |

프로세스가 살아있는지 확인:

```bash
pgrep -fl pea_timer.py
```

> `error.log` 는 덮어쓰이지 않고 남아있습니다. 예전 에러를 보고 있는 건 아닌지
> 파일 수정 시각(`ls -l ~/.pea-timer/error.log`)을 함께 확인하세요.

### 노션에 기록이 안 올라가요

메뉴바에 "노션 기록 실패 → 로컬에 백업" 알림이 떴다면 알림 본문에 원인이 적혀 있습니다.

| 메시지 | 해결 |
|---|---|
| `object_not_found` | DB에 integration을 연결하지 않았습니다 (1-3의 3번) |
| `unauthorized` | 토큰이 틀렸습니다. ⚙️ 에서 다시 입력 |
| `validation_error` | DB 속성 이름·타입이 1-1 표와 다릅니다 |
| `notion-client 미설치` | `pip3 install notion-client` |

실패한 기록은 `~/Library/Application Support/PEA-Timer/offline_log.json` 에 남아있으니 고친 뒤 수동으로 옮기면 됩니다.

### 파이썬이 여러 개일 때 (conda / pyenv / homebrew)

`install.sh` 는 `which python3` 결과를 LaunchAgent에 박아넣습니다. conda 환경이 켜진 상태로 설치하면 그 파이썬 경로가 들어가는데, 나중에 환경을 지우면 앱이 실행되지 않습니다.

conda를 끄고 시스템 파이썬으로 설치하는 쪽이 안전합니다:

```bash
conda deactivate && ./install.sh
```

현재 LaunchAgent가 어떤 파이썬을 쓰는지 확인:

```bash
grep -A1 ProgramArguments ~/Library/LaunchAgents/com.pea-timer.plist
```

### 코드를 고친 뒤 반영하려면

`~/.pea-timer/` 의 복사본이 실행되므로, 저장소를 수정했다면 다시 설치해야 합니다:

```bash
./install.sh
```

---

## 제거

```bash
./uninstall.sh
```

LaunchAgent 해제 + 프로세스 종료 후, 설정·기록 파일(`~/.pea-timer`)을 지울지 물어봅니다.
노션에 이미 올라간 기록은 지워지지 않습니다.
