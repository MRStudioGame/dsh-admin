/**
 * v4.0.2：从 GitHub data/users 目录列出并读取**所有账号**（新老账号都显示）。
 * 无需 token：Contents API 与 raw 都是公开读。
 */
import type { UserAccount } from '@/types'

const DATA_REPO = 'MRStudioGame/dsh-admin'
const DATA_BRANCH = 'data'
const API = `https://api.github.com/repos/${DATA_REPO}/contents/data/users?ref=${DATA_BRANCH}`
const RAW = `https://raw.githubusercontent.com/${DATA_REPO}/${DATA_BRANCH}/data/users/`

function ts(ms: number | string | undefined): string {
  const d = ms ? new Date(ms) : new Date()
  const p = (n: number) => `${n}`.padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

export async function fetchAllAccountsFromGitHub(): Promise<UserAccount[]> {
  const out: UserAccount[] = []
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
          const uid = String(j.uid || f.name.replace('.json', ''))
          return {
            id: uid,
            username: String(j.username || uid),
            deviceId: String(j.model || '—'),
            deviceShort: String(j.model || '—'),
            status: j.frozen === true ? 'frozen' : 'active',
            createdAt: ts(j.createdAt as string | undefined),
            lastLoginAt: ts(j.updatedAt as string | undefined),
            taskCount: Number(j.taskCount) || 0,
            points: Number(j.points) || 0,
            clientVersion: String(j.version || ''),
            ipRegion: '—',
          } as UserAccount
        } catch {
          return null
        }
      }),
    )
    for (const u of results) if (u) out.push(u)
  } catch {
    /* 忽略 */
  }
  return out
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
