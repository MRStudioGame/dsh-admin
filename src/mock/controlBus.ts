/** v4.0.7：管理端控制面（ntfy 公共队列，零配置） */
export const ADMIN_TOPIC = 'dshctrl_4f8a2b91c7d30e6a'
export const USER_TOPIC = 'dshuser_9e2c7a14b8f30d51'
const ADMIN_URL = `https://ntfy.sh/${ADMIN_TOPIC}`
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
