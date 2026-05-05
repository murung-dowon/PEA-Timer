// PEA Timer for Scriptable
// 저장 위치: iCloud Drive/Scriptable/PEA Timer.js
// 앱: https://apps.apple.com/app/scriptable/id1405459188 (무료)

const DB_ID = "919e69bd0e254e99a3b08fb3150c5472"
const MODE_EMOJI  = { Plan: "📋", Execute: "⚡️", Arrange: "🧹" }
const MODES       = ["Plan", "Execute", "Arrange"]
const MODE_LABEL  = (m) => `${MODE_EMOJI[m]} ${m}`  // e.g. "📋 Plan"

const fm = FileManager.iCloud()
const docsDir = fm.documentsDirectory()
const STATE_FILE = fm.joinPath(docsDir, "pea_state.json")
const CONFIG_FILE = fm.joinPath(docsDir, "pea_config.json")

// ── 토큰 ────────────────────────────────────────────
async function getToken() {
  if (fm.fileExists(CONFIG_FILE)) {
    const cfg = JSON.parse(fm.readString(CONFIG_FILE))
    if (cfg.token) return cfg.token
  }
  const a = new Alert()
  a.title = "⚙️ 노션 토큰 설정"
  a.message = "notion.so/my-integrations 에서\nIntegration Token 붙여넣기\n(처음 한 번만)"
  a.addTextField("secret_xxx...")
  a.addAction("저장")
  a.addCancelAction("취소")
  if (await a.presentAlert() === -1) return null
  const token = a.textFieldValue(0).trim()
  fm.writeString(CONFIG_FILE, JSON.stringify({ token }))
  return token
}

// ── 상태 파일 ────────────────────────────────────────
function loadState() {
  if (!fm.fileExists(STATE_FILE)) return null
  return JSON.parse(fm.readString(STATE_FILE))
}
function saveState(s) { fm.writeString(STATE_FILE, JSON.stringify(s)) }
function clearState() { if (fm.fileExists(STATE_FILE)) fm.remove(STATE_FILE) }

// ── 유틸 ────────────────────────────────────────────
function fmtSec(s) {
  s = Math.floor(s)
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  const pad = n => String(n).padStart(2, "0")
  return h > 0 ? `${pad(h)}:${pad(m)}:${pad(sec)}` : `${pad(m)}:${pad(sec)}`
}
function todayStr() { return new Date().toLocaleDateString("sv-SE") }  // YYYY-MM-DD
function timeStr()  { return new Date().toTimeString().slice(0, 8) }   // HH:MM:SS

// 로컬 시간 기준 YYYY-MM-DDTHH:MM:SS+09:00 (Notion datetime range용, timezone 포함)
function localISO(d = new Date()) {
  const pad = n => String(n).padStart(2, "0")
  const offset = -d.getTimezoneOffset()          // 분 단위 (KST = +540)
  const sign   = offset >= 0 ? "+" : "-"
  const oh     = pad(Math.floor(Math.abs(offset) / 60))
  const om     = pad(Math.abs(offset) % 60)
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}${sign}${oh}:${om}`
}

// ── Notion 업로드 ────────────────────────────────────
async function postToNotion(token, mode, startDatetime, endDatetime, durationSec) {
  const req = new Request("https://api.notion.com/v1/pages")
  req.method = "POST"
  req.headers = {
    "Authorization": `Bearer ${token}`,
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json"
  }
  req.body = JSON.stringify({
    parent: { database_id: DB_ID },
    properties: {
      "Session":        { title:  [{ text: { content: `${MODE_LABEL(mode)} | ${endDatetime}` } }] },
      "Mode":           { select: { name: MODE_LABEL(mode) } },
      "Date":           { date:   { start: startDatetime, end: endDatetime } },
      "Duration (min)": { number: Math.round(durationSec / 60 * 10) / 10 },
      "Duration (sec)": { number: Math.round(durationSec * 10) / 10 }
    }
  })
  const res = await req.loadJSON()
  return !!res.id
}

// ── 메인 ────────────────────────────────────────────
async function main() {
  const token = await getToken()
  if (!token) return

  const state = loadState()

  if (state) {
    // ── 진행 중 → STOP ──────────────────────────────
    const elapsed = Math.floor((Date.now() - new Date(state.startLocalISO)) / 1000)
    const emoji = MODE_EMOJI[state.mode]

    const a = new Alert()
    a.title = `${emoji} ${state.mode} 진행 중`
    a.message = `⏱ ${fmtSec(elapsed)}\n시작: ${state.startTime}`
    a.addAction("⏹ 정지 & 노션 기록")
    a.addDestructiveAction("🔄 모드 바꾸기")
    a.addCancelAction("계속 진행")

    const idx = await a.presentAlert()

    if (idx === 0) {
      // 정지 & 기록
      const endDatetime = localISO()
      clearState()
      const ok = await postToNotion(token, state.mode, state.startLocalISO, endDatetime, elapsed)

      const done = new Alert()
      done.title = ok ? "✅ 기록 완료!" : "⚠️ 업로드 실패"
      done.message = ok
        ? `${emoji} ${state.mode} ${fmtSec(elapsed)}\n→ Notion DB에 저장됨`
        : "토큰 또는 DB 연결을 확인해주세요"
      done.addAction("확인")
      await done.presentAlert()

    } else if (idx === 1) {
      // 모드 전환 → 기존 기록 저장 후 새 모드 시작
      const endDatetime = localISO()
      await postToNotion(token, state.mode, state.startLocalISO, endDatetime, elapsed)
      clearState()
      await startMode(token)  // 새 모드 선택
    }

  } else {
    // ── 새 세션 → START ─────────────────────────────
    await startMode(token)
  }
}

async function startMode(token) {
  const a = new Alert()
  a.title = "⏱ PEA Timer"
  a.message = "어떤 모드로 시작?"
  MODES.forEach(m => a.addAction(`${MODE_EMOJI[m]} ${m}`))
  a.addCancelAction("취소")

  const idx = await a.presentAlert()
  if (idx === -1) return

  const mode = MODES[idx]
  const now = new Date()
  saveState({ mode, startLocalISO: localISO(now), startTime: timeStr(), date: todayStr() })

  const done = new Alert()
  done.title = `${MODE_EMOJI[mode]} ${mode} 시작!`
  done.message = `${timeStr()} 부터 측정 중\n\n다시 탭하면 정지할 수 있어요 👍`
  done.addAction("OK")
  await done.presentAlert()
}

await main()
