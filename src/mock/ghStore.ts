// ===== GitHub 数据面适配层（v3.7.25）=====
//
// 目标：让管理端的每一条写操作（积分发放、账号管理、客服私信、插件状态、
// 配置保存等）**真实落库并可跨设备访问**，且**不需要自建服务器**。
//
// 做法：复用仓库 MRStudioGame/dsh-admin 的 `data` 分支作为数据面
// （客户端 App 已经从该分支读取 store.json 与 users/<uid>.json，两端天然兼容）。
// 写入走 GitHub Contents API；读取走 raw.githubusercontent。
//
// token：用户在「设置」里填自己的 GitHub token（仅存本机 localStorage）。
// 未配置 token 时退化为原有 localStorage 模式 —— 功能依旧真实可用，
// 只是数据仅本机可见。

const DATA_REPO = 'MRStudioGame/dsh-admin'
const DATA_BRANCH = 'data'
const DATA_ROOT = 'data'
const TOKEN_KEY = 'dsh_admin_gh_token'

/** 本机是否已配置 GitHub token（决定数据是否跨设备） */
export function hasGitHubToken(): boolean {
  return getGitHubToken().length > 0
}

export function getGitHubToken(): string {
  try {
    return localStorage.getItem(TOKEN_KEY) || ''
  } catch {
    return ''
  }
}

export function setGitHubToken(token: string): void {
  try {
    const t = (token || '').trim()
    if (t) localStorage.setItem(TOKEN_KEY, t)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    /* 隐私模式忽略 */
  }
}

/** 管理端自己的 GitHub token（用于提交数据面） */
const ADMIN_TOKEN = import.meta.env.VITE_GH_TOKEN || ''

/** 可用 token：优先环境变量，其次用户在设置里填的 */
function effectiveToken(): string {
  return ADMIN_TOKEN || getGitHubToken()
}

function apiBase(): string {
  return `https://api.github.com/repos/${DATA_REPO}/contents/`
}

function headers(token: string): Record<string, string> {
  return {
    Accept: 'application/vnd.github+json',
    Authorization: `Bearer ${token}`,
    'Content-Type': 'application/json',
    'X-GitHub-Api-Version': '2022-11-28',
  }
}

async function shaOf(path: string, token: string): Promise<string | ''> {
  const res = await fetch(`${apiBase()}${path}?ref=${DATA_BRANCH}`, {
    headers: headers(token),
  })
  if (!res.ok) return ''
  const j = (await res.json()) as { sha?: string }
  return j.sha || ''
}

/** 从 GitHub 读一个 JSON 数据文件；不存在返回 null */
export async function fetchDataFile<T>(path: string): Promise<T | null> {
  const url = `https://raw.githubusercontent.com/${DATA_REPO}/${DATA_BRANCH}/${path}`
  try {
    const res = await fetch(`${url}?t=${Date.now()}`)
    if (!res.ok) return null
    return (await res.json()) as T
  } catch {
    return null
  }
}

/**
 * 写一个 JSON 数据文件到 data 分支（自动带 sha，支持覆盖）。
 * 未配置 token 时返回 false（调用方继续走 localStorage）。
 */
export async function putDataFile(path: string, value: unknown): Promise<boolean> {
  const token = effectiveToken()
  if (!token) return false
  try {
    const sha = await shaOf(path, token)
    const body = JSON.stringify(value, null, 2)
    const res = await fetch(`${apiBase()}${path}`, {
      method: 'PUT',
      headers: headers(token),
      body: JSON.stringify({
        message: `chore(data): update ${path}`,
        content: btoa(unescape(encodeURIComponent(body))),
        branch: DATA_BRANCH,
        ...(sha ? { sha } : {}),
      }),
    })
    return res.ok
  } catch {
    return false
  }
}

/** 写用户档案（客户端按 data/users/<uid>.json 读取） */
export async function putUserFile(uid: string, value: unknown): Promise<boolean> {
  if (!uid) return false
  return putDataFile(`${DATA_ROOT}/users/${uid}.json`, value)
}

/** 写全局 store（客户端按 data/store.json 读取） */
export async function putStoreFile(value: unknown): Promise<boolean> {
  return putDataFile(`${DATA_ROOT}/store.json`, value)
}

/**
 * 首次同步：把本机已有的数据推上 GitHub（用于从 localStorage 迁移到云端）。
 * 返回是否成功。
 */
export async function pushAllToCloud(snapshot: {
  users: unknown[]
  devices: unknown[]
  tasks: unknown[]
  audits: unknown[]
  alerts: unknown[]
  config: unknown
}): Promise<boolean> {
  const ok = await putStoreFile(snapshot)
  // 逐个用户档案也推一份，客户端能按 uid 读到自己
  const users = snapshot.users as Array<Record<string, unknown>>
  for (const u of users) {
    const uid = String(u.uid || u.id || '')
    if (uid) await putUserFile(uid, u)
  }
  return ok
}

/** 从 GitHub 拉取并合并到本机（用于换设备后恢复） */
export async function pullAllFromCloud(): Promise<Record<string, unknown> | null> {
  return fetchDataFile<Record<string, unknown>>(`${DATA_ROOT}/store.json`)
}
