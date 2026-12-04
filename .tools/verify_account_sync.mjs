// 端到端验证管理端账号同步逻辑：从 ntfy 拉真实账号事件并合并
const TOPIC = 'dshcs_9c41f7b28e5a6d03b7'
const URL = `https://ntfy.sh/${TOPIC}/json?poll=1`

async function fetchAccountEvents(maxPoll = 60) {
  const out = []
  const seen = new Set()
  for (let i = 0; i < maxPoll; i++) {
    try {
      const res = await fetch(URL, { signal: AbortSignal.timeout(6000) })
      if (!res.ok) break
      const text = await res.text()
      if (!text.trim()) break
      for (const line of text.split('\n')) {
        if (!line.trim()) continue
        let msg; try { msg = JSON.parse(line) } catch { continue }
        if (!msg || msg.event !== 'message') continue
        let body; try { body = JSON.parse(msg.message) } catch { continue }
        if (body?.type !== 'account' || !body.uid) continue
        if (seen.has(msg.id)) continue
        seen.add(msg.id)
        out.push({ uid: String(body.uid), username: String(body.username || ''), points: Number(body.points) || 0, version: String(body.version || ''), event: String(body.event || ''), at: Number(body.at) || Number(msg.time) * 1000 })
      }
    } catch { break }
  }
  return out
}

function tsText(ms) {
  const d = new Date(ms), p = n => `${n}`.padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

;(async () => {
  const events = await fetchAccountEvents()
  console.log('拉取账号事件:', events.length)
  const byUid = new Map()
  for (const e of events) {
    const prev = byUid.get(e.uid)
    if (!prev || (prev.at || 0) < e.at) byUid.set(e.uid, e)
  }
  console.log('去重后唯一账号:', byUid.size)
  for (const [uid, e] of byUid) {
    console.log(`  ${e.username} | uid=${uid.slice(0,10)}... | 积分=${e.points} | 版本=${e.version} | ${e.event} | ${tsText(e.at)}`)
  }
  if (byUid.size === 0) { console.error('FAIL: 没拉到账号'); process.exit(1) }
  console.log('PASS: 管理端可以拉到真实注册账号')
})()
