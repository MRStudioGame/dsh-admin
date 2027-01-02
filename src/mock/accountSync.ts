/**
 * v3.8.2：客户端账号上行队列消费。
 *
 * 客户端（AccountReport）把「当前设备登的是谁」以 type=account 消息
 * 投到公共 ntfy 队列 dshcs_9c41f7b28e5a6d03b7；此前管理端从不消费，
 * 所以「注册账号看不到」。这里从队列拉取并按 uid 合并。
 *
 * 无 token、无后端：只依赖 ntfy 公共 HTTP 接口。
 */
import type { UserAccount } from '@/types'

export const ACCOUNT_TOPIC = 'dshcs_9c41f7b28e5a6d03b7'
const NTFY_JSON = `https://ntfy.sh/${ACCOUNT_TOPIC}/json?poll=1`
const CURSOR_KEY = 'dsh_admin_ntfy_account_cursor_v1'

export interface AccountEvent {
  uid: string
  username: string
  points: number
  model: string
  version: string
  event: string
  at: number
}

function readCursor(): string {
  try { return localStorage.getItem(CURSOR_KEY) || '' } catch { return '' }
}
function writeCursor(id: string) {
  try { localStorage.setItem(CURSOR_KEY, id) } catch { /* ignore */ }
}

function tsText(ms: number): string {
  const d = new Date(ms)
  const p = (n: number) => `${n}`.padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

/**
 * 拉取队列中的账号事件。
 * ntfy 免费队列缓存约 12 小时；poll=1 每次返回最新一条。
 * 用 cursor 去重，最多轮询 maxPoll 次，避免长连接超时。
 */
export async function fetchAccountEvents(maxPoll = 12): Promise<AccountEvent[]> {
  const out: AccountEvent[] = []
  const seen = new Set<string>()
  // v4.0.6：全国用户注册事件全部拉取（最多 40 条 / 20 秒），按 uid 去重合并。
  const deadline = Date.now() + 9000
  for (let i = 0; i < maxPoll && Date.now() < deadline; i++) {
    try {
      const res = await fetch(NTFY_JSON, { signal: AbortSignal.timeout(6000) })
      if (!res.ok) break
      const text = await res.text()
      if (!text.trim()) break
      for (const line of text.split('\n')) {
        if (!line.trim()) continue
        let msg: any
        try { msg = JSON.parse(line) } catch { continue }
        if (!msg || msg.event !== 'message') continue
        let body: any
        try { body = JSON.parse(msg.message) } catch { continue }
        if (body?.type !== 'account' || !body.uid) continue
        const key = `${msg.id}`
        if (seen.has(key)) continue
        seen.add(key)
        out.push({
          uid: String(body.uid),
          username: String(body.username || ''),
          points: Number(body.points) || 0,
          model: String(body.model || ''),
          version: String(body.version || ''),
          event: String(body.event || ''),
          at: Number(body.at) || (Number(msg.time) * 1000),
        })
      }
      writeCursor(readCursor()) // 保留游标格式兼容（实际去重靠 seen + merge）
    } catch {
      break
    }
  }
  return out
}

/** 把账号事件合并进现有用户列表：uid 相同则覆盖（取最新时间）。 */
export function mergeAccountEvents(
  users: UserAccount[],
  events: AccountEvent[],
): { users: UserAccount[]; added: number; updated: number } {
  const byId = new Map<string, UserAccount>()
  for (const u of users) byId.set(u.id, u)
  let added = 0
  let updated = 0
  for (const e of events) {
    if (!e.username) continue
    const existing = byId.get(e.uid)
    const last = tsText(e.at)
    if (existing) {
      const newer = (existing.lastLoginAt || '') < last
      byId.set(e.uid, {
        ...existing,
        username: e.username,
        points: e.points,
        clientVersion: e.version || existing.clientVersion,
        deviceShort: e.model || existing.deviceShort,
        // ntfy 账号事件只带 model（机型），不带设备号；不能拿机型冒充 deviceId
        deviceId: existing.deviceId || '',
        lastLoginAt: newer ? last : existing.lastLoginAt,
        taskCount: existing.taskCount ?? '未上报',
        status: existing.status || 'active',
        ipRegion: existing.ipRegion || '未上报',
        createdAt: existing.createdAt || last,
      })
      updated++
    } else {
      byId.set(e.uid, {
        id: e.uid,
        username: e.username,
        deviceId: '',
        deviceShort: e.model || '未上报机型',
        status: 'active',
        createdAt: last,
        lastLoginAt: last,
        taskCount: '未上报',
        points: e.points,
        clientVersion: e.version,
        ipRegion: '未上报',
      })
      added++
    }
  }
  return { users: Array.from(byId.values()), added, updated }
}
