// ===== GitHub 数据面适配层（v3.7.25 / v5.4 加固）=====
//
// 目标：让管理端的每一条写操作（积分发放、账号管理、客服私信、插件状态、
// 配置保存、控制指令下发等）**真实落库并可跨设备访问**，且**不需要自建服务器**。
//
// 做法：复用仓库 MRStudioGame/dsh-admin 的 `data` 分支作为数据面
// （客户端 App 已经从该分支读取 store.json、users/<uid>.json、data/commands.json，
// 两个分支天然兼容）。
// 写入走 GitHub Contents API；读取走 raw.githubusercontent。
//
// token：优先构建期注入（VITE_GH_TOKEN），其次用户在「设置 / 远程控制」里填
// 自己的 GitHub token（仅存本机 localStorage，不进公开仓库、不进公开产物）。
//
// v5.4 加固点（本次修复「功能不能用 / 下发失败」）：
//   1. 每次写入都把 HTTP 状态码与 GitHub 返回的 message 解析成**人话原因**，
//      写进 lastWriteError，UI 不再只显示一句「下发失败」；
//   2. 409 冲突（两个写操作撞车 / 文件被他人改过）自动重取 sha 重试一次；
//   3. 新增 probeDataWrite()：一键自检「token + 仓库 + data 分支 + 写入 + 回读」，
//      直接告诉管理员是哪一环坏了。

const DATA_REPO = 'MRStudioGame/dsh-admin'
const DATA_BRANCH = 'data'
const DATA_ROOT = 'data'
const TOKEN_KEY = 'dsh_admin_gh_token'

/** 最近一次写入失败原因（中文、可直接展示给管理员） */
export let lastWriteError = ''
export function clearWriteError(): void {
  lastWriteError = ''
}
function setErr(msg: string): void {
  lastWriteError = msg
}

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

/** 管理端构建期注入的 token（GitHub Actions Secret VITE_GH_TOKEN） */
const ADMIN_TOKEN = (import.meta.env.VITE_GH_TOKEN || '').trim()

/** 是否有任何可用凭据 */
export function hasWriteCredential(): boolean {
  return ADMIN_TOKEN.length > 0 || getGitHubToken().length > 0
}

/** 凭据来源：构建期注入 / 手动填写 / 无 */
export function credentialSource(): 'env' | 'local' | 'none' {
  if (ADMIN_TOKEN) return 'env'
  if (getGitHubToken()) return 'local'
  return 'none'
}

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
  try {
    const res = await fetch(`${apiBase()}${path}?ref=${DATA_BRANCH}`, {
      headers: headers(token),
      cache: 'no-store',
    })
    if (!res.ok) return ''
    const j = (await res.json()) as { sha?: string }
    return j.sha || ''
  } catch {
    return ''
  }
}

/** 把 HTTP 状态 + GitHub message 翻译成管理员能照着做的一句话 */
function describe(status: number, body: string): string {
  let ghMsg = ''
  try {
    const j = JSON.parse(body) as { message?: string; documentation_url?: string }
    ghMsg = j.message || ''
  } catch {
    ghMsg = body.slice(0, 160)
  }
  const tail = ghMsg ? `（GitHub：${ghMsg}）` : ''
  switch (status) {
    case 401:
      return `Token 无效或已过期（401）${tail}。请重新生成 Fine-grained PAT，勾选仓库 dsh-admin 的 Contents: Read and write`
    case 403:
      return `Token 没有写权限（403）${tail}。请确认 PAT 已授权仓库 dsh-admin 且权限为 Contents: Read and write`
    case 404:
      return `仓库或 data 分支不存在（404）${tail}。请确认 MRStudioGame/dsh-admin 存在 data 分支`
    case 409:
      return `并发写入冲突（409）${tail}。请稍后重试；若持续出现，说明有别的窗口同时在写`
    case 422:
      return `请求被 GitHub 拒绝（422）${tail}。通常是文件刚被改动、sha 不一致`
    case 429:
      return `GitHub 限流（429）${tail}。等 1 分钟再试`
    default:
      return status >= 500
        ? `GitHub 服务异常（${status}）${tail}，请稍后重试`
        : `写入失败（${status}）${tail}`
  }
}

export type WriteResult = { ok: boolean; status: number; error: string }

/** 从 GitHub 读一个 JSON 数据文件；不存在返回 null */
export async function fetchDataFile<T>(path: string): Promise<T | null> {
  const url = `https://raw.githubusercontent.com/${DATA_REPO}/${DATA_BRANCH}/${path}`
  const bust = `?t=${Date.now()}`
  const candidates = [url, `https://ghfast.top/${url}`, `https://cdn.jsdelivr.net/gh/${DATA_REPO}@${DATA_BRANCH}/${path}`]
  for (const c of candidates) {
    try {
      const res = await fetch(`${c}${c === url ? bust : ''}`, { cache: 'no-store' })
      if (!res.ok) continue
      return (await res.json()) as T
    } catch {
      /* 换下一个镜像 */
    }
  }
  return null
}

/**
 * 写一个 JSON 数据文件到 data 分支（自动带 sha，支持覆盖，409 自动重试一次）。
 * 返回详细结果；同时维护 lastWriteError 供 UI 直接展示。
 */
export async function putDataFileDetailed(path: string, value: unknown): Promise<WriteResult> {
  const token = effectiveToken()
  if (!token) {
    const msg = '未配置 GitHub Token：所有写操作（下发、积分、私信、配置）都不会落库。请到「设置 → GitHub 数据面」或「远程控制 → 下发通道设置」填一次 token'
    setErr(msg)
    return { ok: false, status: 0, error: msg }
  }
  const bodyText = JSON.stringify(value, null, 2)
  const encoded = btoa(unescape(encodeURIComponent(bodyText)))
  let lastStatus = 0
  let lastBody = ''
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const sha = await shaOf(path, token)
      const res = await fetch(`${apiBase()}${path}`, {
        method: 'PUT',
        headers: headers(token),
        body: JSON.stringify({
          message: `chore(data): update ${path}`,
          content: encoded,
          branch: DATA_BRANCH,
          ...(sha ? { sha } : {}),
        }),
      })
      if (res.ok) {
        clearWriteError()
        return { ok: true, status: res.status, error: '' }
      }
      lastStatus = res.status
      lastBody = await res.text().catch(() => '')
      // 409：文件被别人改过 → 重取 sha 再写一次
      if (res.status === 409 && attempt === 0) continue
    } catch (e) {
      lastStatus = 0
      lastBody = String(e)
    }
    break
  }
  const msg = describe(lastStatus, lastBody)
  setErr(msg)
  return { ok: false, status: lastStatus, error: msg }
}

/** 兼容旧调用：返回布尔。失败原因请读 lastWriteError */
export async function putDataFile(path: string, value: unknown): Promise<boolean> {
  const r = await putDataFileDetailed(path, value)
  return r.ok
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
 * 一键自检：写入一条探针并回读，逐步报告是哪一环不通。
 * 返回 { ok, steps }，steps 里每项形如「读取文件 shá ✔ / 写入 ✖ 原因」。
 */
export async function probeDataWrite(): Promise<{ ok: boolean; detail: string }> {
  const token = effectiveToken()
  if (!token) {
    return {
      ok: false,
      detail: '未配置 GitHub Token（去向：设置 → GitHub 数据面，或 远程控制 → 下发通道设置）。当前所有写操作都会失败。',
    }
  }
  const steps: string[] = [`凭据来源：${credentialSource() === 'env' ? '构建期注入' : '本机填写'}`]
  // ① 读仓库（校验 token 合法性）
  try {
    const r = await fetch(`https://api.github.com/repos/${DATA_REPO}`, {
      headers: headers(token),
      cache: 'no-store',
    })
    if (!r.ok) {
      const t = await r.text().catch(() => '')
      return { ok: false, detail: `① 仓库访问失败：${describe(r.status, t)}` }
    }
    steps.push('① 仓库可读 ✔')
  } catch (e) {
    return { ok: false, detail: `① 网络不通：${String(e)}` }
  }
  // ② data 分支存在
  try {
    const r = await fetch(`https://api.github.com/repos/${DATA_REPO}/branches/${DATA_BRANCH}`, {
      headers: headers(token),
      cache: 'no-store',
    })
    if (!r.ok) return { ok: false, detail: `② data 分支不可访问：${describe(r.status, await r.text().catch(() => ''))}` }
    steps.push('② data 分支存在 ✔')
  } catch (e) {
    return { ok: false, detail: `② 网络不通：${String(e)}` }
  }
  // ③ 真实写入探针
  const probe = { type: 'probe', at: Date.now(), by: 'admin-console' }
  const w = await putDataFileDetailed(`${DATA_ROOT}/probe.json`, probe)
  if (!w.ok) return { ok: false, detail: `${steps.join(' / ')} / ③ 写入失败：${w.error}` }
  steps.push('③ 写入成功 ✔')
  // ④ 回读校验
  const back = await fetchDataFile<{ at?: number }>(`${DATA_ROOT}/probe.json`)
  if (!back || Number(back.at) !== probe.at) {
    return { ok: false, detail: `${steps.join(' / ')} / ④ 回读不一致（写入成功但读取到旧内容，稍等几秒缓存刷新）` }
  }
  steps.push('④ 回读一致 ✔')
  return { ok: true, detail: `${steps.join(' / ')} ｜ 下发通道已就绪` }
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
