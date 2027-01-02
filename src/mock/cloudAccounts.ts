/**
 * v4.1.0：从 GitHub data/users 目录列出并读取**所有账号**（新老账号都显示）。
 * 无需 token：Contents API 与 raw 都是公开读。
 *
 * 本轮修复（在线人数「假」的根因）：
 *  1. 账号时间只取真实字段 lastSeenAt → updatedAt → createdAt；字段缺失就留空字符串。
 *     旧版 ts() 在字段缺失时会退回 new Date()，导致 34 天没登录的账号被显示成「刚刚活跃」。
 *  2. 新增 fetchPresence()：把每个账号真实的 lastSeenAt 毫秒值交给看板，
 *     「在线」只按真实上报时间算，不再读 devices 表里那个永远不会变 true 的 online 字段。
 */
import type { UserAccount } from '@/types'

const DATA_REPO = 'MRStudioGame/dsh-admin'
const DATA_BRANCH = 'data'
const API = `https://api.github.com/repos/${DATA_REPO}/contents/data/users?ref=${DATA_BRANCH}`
const RAW = `https://raw.githubusercontent.com/${DATA_REPO}/${DATA_BRANCH}/data/users/`

/** 真实时间字段 → 'YYYY-MM-DD HH:mm:ss'；缺失或非法返回空字符串（不再用当前时间顶替） */
function ts(v: number | string | undefined | null): string {
  if (!v) return ''
  const d = new Date(v)
  if (Number.isNaN(d.getTime())) return ''
  const p = (n: number) => `${n}`.padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

/** 真实「最后在线」毫秒值：lastSeenAt 优先，其次 updatedAt，最后 createdAt；都没有则 0 */
function lastSeenMs(j: Record<string, unknown>): number {
  for (const k of ['lastSeenAt', 'updatedAt', 'createdAt']) {
    const v = j[k]
    if (!v) continue
    const t = new Date(v as string).getTime()
    if (!Number.isNaN(t)) return t
  }
  return 0
}

interface RawUserFile {
  uid: string
  username: string
  model: string
  version: string
  seenMs: number
  createdMs: number
  json: Record<string, unknown>
}

async function fetchRawUserFiles(): Promise<RawUserFile[]> {
  const out: RawUserFile[] = []
  try {
    const res = await fetch(API, { headers: { 'User-Agent': 'dsh-admin' } })
    if (!res.ok) return out
    const list = (await res.json()) as Array<{ name: string }>
    const files = list.filter((x) => x.name.endsWith('.json'))
    const results = await Promise.all(
      files.map(async (f) => {
        try {
          const r = await fetch(`${RAW}${f.name}?t=${Date.now()}`)
          if (!r.ok) return null
          const j = (await r.json()) as Record<string, unknown>
          const uid = String(j.id || j.uid || f.name.replace('.json', ''))
          const createdMs = j.createdAt ? new Date(j.createdAt as string).getTime() : 0
          return {
            uid,
            username: String(j.username || j.nickname || uid),
            model: String(j.model || '—'),
            version: String(j.version || ''),
            seenMs: lastSeenMs(j),
            createdMs: Number.isNaN(createdMs) ? 0 : createdMs,
            json: j,
          } as RawUserFile
        } catch {
          return null
        }
      }),
    )
    for (const u of results) if (u) out.push(u)
  } catch {
    /* 忽略网络异常 */
  }
  return out
}

export async function fetchAllAccountsFromGitHub(): Promise<UserAccount[]> {
  const rows = await fetchRawUserFiles()
  return rows.map((r) => ({
    id: r.uid,
    username: r.username,
    // 真实设备号取 data/users/*.json 的 deviceId；旧代码把 model（机型）填进 DeviceId 列，属错位
    deviceId: String(r.json.deviceId || ''),
    deviceShort: r.model || '未上报机型',
    status: r.json.frozen === true ? 'frozen' : 'active',
    createdAt: ts(r.createdMs),
    lastLoginAt: ts(r.seenMs),
    // 客户端一直没上报任务数：显示「未上报」，不再用 0 冒充
    taskCount: r.json.taskCount === undefined || r.json.taskCount === null ? '未上报' : Number(r.json.taskCount),
    points: Number(r.json.points) || 0,
    clientVersion: r.version,
    // 客户端不上报 IP 属地，如实标「未上报」（此前写死「—」）
    ipRegion: '未上报',
  }) as UserAccount)
}

/** 真实在线依据：每个账号最近一次上报（lastSeenAt）的毫秒时间戳 */
export interface PresenceRow {
  uid: string
  username: string
  model: string
  version: string
  seenMs: number
}

export async function fetchPresence(): Promise<PresenceRow[]> {
  const rows = await fetchRawUserFiles()
  return rows.map((r) => ({
    uid: r.uid,
    username: r.username,
    model: r.model,
    version: r.version,
    seenMs: r.seenMs,
  }))
}

/** 合并云端账号到本机列表（按 id 去重） */
export function mergeAccounts(
  base: UserAccount[],
  cloud: UserAccount[],
): { users: UserAccount[]; added: number } {
  const byId = new Map<string, UserAccount>()
  for (const u of base) byId.set(u.id, u)
  let added = 0
  for (const u of cloud) {
    if (!byId.has(u.id)) added++
    byId.set(u.id, { ...byId.get(u.id), ...u })
  }
  return { users: Array.from(byId.values()), added }
}
