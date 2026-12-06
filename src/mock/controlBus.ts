/** v4.0.7：管理端控制面（ntfy 公共队列，零配置） */
export const ADMIN_TOPIC = 'dshctrl_4f8a2b91c7d30e6a'
export const USER_TOPIC = 'dshuser_9e2c7a14b8f30d51'
export const REDEEM_TOPIC = 'dshredeem_3c8a91f2b7d40e6a'
export const GRANT_TOPIC = 'dshgrant_6e4c8a12f30d9b75'
const ADMIN_URL = `https://ntfy.sh/${ADMIN_TOPIC}`
const GRANT_URL = `https://ntfy.sh/${GRANT_TOPIC}`
const USER_URL = `https://ntfy.sh/${USER_TOPIC}`

/** 下发控制指令（暂停服务 / 封禁 / 解封 / 客服回复 / 私信） */
export async function sendCommand(cmd: Record<string, unknown>): Promise<boolean> {
  try {
    const res = await fetch(ADMIN_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain', 'X-Title': 'dshctrl' },
      body: JSON.stringify({ ...cmd, at: Date.now() }),
    })
    return res.ok
  } catch { return false }
}

/** 全员补贴：增量发放到独立 grant 队列，App 端去重领取 */
export async function grantAll(delta: number, reason: string, grantId: string): Promise<boolean> {
  try {
    const res = await fetch(GRANT_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain', 'X-Title': 'dshgrant' },
      body: JSON.stringify({ op: 'add_points', target: 'all', delta, reason, grantId, at: Date.now() }),
    })
    return res.ok
  } catch { return false }
}

/** 拉取用户上行（客服消息 / 申诉） */
export async function pullUserMessages(maxPoll = 20): Promise<Record<string, unknown>[]> {
  const out: Record<string, unknown>[] = []
  const seen = new Set<string>()
  try {
    for (let i = 0; i < maxPoll; i++) {
      const res = await fetch(`${USER_URL}/json?poll=1`, { signal: AbortSignal.timeout(4000) })
      if (!res.ok) break
      const text = await res.text()
      if (!text.trim()) break
      let got = 0
      for (const line of text.split('\n')) {
        if (!line.trim()) continue
        let msg: any
        try { msg = JSON.parse(line) } catch { continue }
        if (!msg.id || seen.has(msg.id)) continue
        seen.add(msg.id); got++
        let body: any
        try { body = JSON.parse(msg.message) } catch { continue }
        if (body?.username) out.push(body)
      }
      if (got === 0) break
    }
  } catch { /* 忽略 */ }
  return out
}

/** 拉取兑换记录（hash/档位/积分/兑换人/时间） */
export async function pullRedeems(maxPoll = 30): Promise<Record<string, unknown>[]> {
  const out: Record<string, unknown>[] = []
  const seen = new Set<string>()
  try {
    for (let i = 0; i < maxPoll; i++) {
      const res = await fetch(`https://ntfy.sh/${REDEEM_TOPIC}/json?poll=1`, { signal: AbortSignal.timeout(4000) })
      if (!res.ok) break
      const text = await res.text()
      if (!text.trim()) break
      let got = 0
      for (const line of text.split('\n')) {
        if (!line.trim()) continue
        let m: any
        try { m = JSON.parse(line) } catch { continue }
        if (!m.id || seen.has(m.id)) continue
        seen.add(m.id); got++
        let b: any
        try { b = JSON.parse(m.message) } catch { continue }
        if (b?.hash) out.push(b)
      }
      if (got === 0) break
    }
  } catch { /* 忽略 */ }
  return out
}

/** 拉取 token 消耗记录 */
export const USAGE_TOPIC = 'dshusage_5b2e8a91c4f70d63'
export async function pullUsage(maxPoll = 40): Promise<Record<string, unknown>[]> {
  const out: Record<string, unknown>[] = []
  const seen = new Set<string>()
  try {
    for (let i = 0; i < maxPoll; i++) {
      const res = await fetch(`https://ntfy.sh/${USAGE_TOPIC}/json?poll=1`, { signal: AbortSignal.timeout(4000) })
      if (!res.ok) break
      const text = await res.text()
      if (!text.trim()) break
      let got = 0
      for (const line of text.split('\n')) {
        if (!line.trim()) continue
        let m: any
        try { m = JSON.parse(line) } catch { continue }
        if (!m.id || seen.has(m.id)) continue
        seen.add(m.id); got++
        let b: any
        try { b = JSON.parse(m.message) } catch { continue }
        if (b?.tokens) out.push(b)
      }
      if (got === 0) break
    }
  } catch { /* 忽略 */ }
  return out
}

/** 拉取两个 DS API 余额（由后台脚本定时上报，前端不接触 key） */
export async function pullDsBalance(): Promise<Record<string, unknown> | null> {
  try {
    const r = await fetch('https://ntfy.sh/dshbalance_8f3c1e92a7d460b5/json?poll=1', { signal: AbortSignal.timeout(5000) })
    if (!r.ok) return null
    const text = await r.text()
    const lines = text.split('\n').filter(Boolean)
    if (!lines.length) return null
    const msg = JSON.parse(lines[lines.length - 1])
    return JSON.parse(msg.message || '{}')
  } catch { return null }
}
