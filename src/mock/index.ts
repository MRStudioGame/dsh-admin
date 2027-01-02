// ===== 业务数据引擎（v2.7.2 真实数据模式）=====
// 已彻底移除测试期机器人账号与全部派生假数据：
//  - 87 个随机中文名账号、500 条任务日志、120 条审计、15 条告警、设备绑定记录全部清空；
//  - 看板不再出现「12843 注册 / 42 在线 / 300~600 任务」等虚构指标，改为真实计数；
//  - 实时推送不再凭空生成假告警、假在线会话。
// 仅保留 3 个管理员登录凭证（删除会导致网站无法登录）。
// 所有业务数据统一落在 localStorage（v2 版本化 key），刷新不丢失、可审计、可清空。

import { putStoreFile, putUserFile, hasGitHubToken } from './ghStore'
import { sendCommand, pullBannedUsers } from './controlBus'
import { fetchAccountEvents, mergeAccountEvents } from './accountSync'
import { fetchAllAccountsFromGitHub, fetchPresence, mergeAccounts, type PresenceRow } from './cloudAccounts'

import type {
  AdminUser,
  AlertItem,
  AuditLog,
  DashboardData,
  DeviceBinding,
  KpiCard,
  OnlineUser,
  PageResult,
  SystemConfig,
  TaskLog,
  UserAccount,
} from '@/types'

// ─────────── 工具 ───────────
const rand = (min: number, max: number) => Math.floor(Math.random() * (max - min + 1)) + min
const pad = (n: number) => `${n}`.padStart(2, '0')

function nowText(): string {
  const d = new Date()
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

/** 毫秒时间戳 → 'YYYY-MM-DD HH:mm:ss'（0 返回空串，不拿当前时间冒充） */
function tsText(ms: number): string {
  if (!ms) return ''
  const d = new Date(ms)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

// ─────────── 本地持久化仓储 ───────────
const STORE_PREFIX = 'dsh_admin_real_v2_'

function loadRows<T>(key: string): T[] {
  try {
    const raw = localStorage.getItem(STORE_PREFIX + key)
    if (!raw) return []
    const parsed: unknown = JSON.parse(raw)
    return Array.isArray(parsed) ? (parsed as T[]) : []
  } catch {
    return []
  }
}

function saveRows<T>(key: string, rows: T[]): void {
  try {
    localStorage.setItem(STORE_PREFIX + key, JSON.stringify(rows))
  } catch {
    // 存储配额不足或隐私模式：内存态仍可用，不影响本次操作
  }
  // v3.7.25：真实落库 —— 同步到 GitHub data 分支（客户端可读、跨设备可见）。
  // 未配置 token 时静默跳过，本机 localStorage 仍然有效。
  void syncToCloud()
}

function loadObject<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(STORE_PREFIX + key)
    return raw ? ({ ...fallback, ...JSON.parse(raw) } as T) : { ...fallback }
  } catch {
    return { ...fallback }
  }
}

function saveObject<T>(key: string, value: T): void {
  try {
    localStorage.setItem(STORE_PREFIX + key, JSON.stringify(value))
  } catch {
    // 同上
  }
  void syncToCloud()
}

// ─────────── 管理员登录凭证（非机器人账号，保留）───────────
const ADMIN_PASSWORD = '201301' // 静态站点演示口令；接入真实后端后走哈希 + Secrets

// 初始「最后登录」留空：只有真的调用过 login() 才写入时间，不在加载时拿当前时间冒充
const admins: AdminUser[] = [
  { id: 'a1', username: 'admin', nickname: '超级管理员', role: 'super', roleName: '超级管理员', lastLoginAt: '', status: 'active' },
  { id: 'a2', username: 'operator', nickname: '运营管理员', role: 'operator', roleName: '运营管理员', lastLoginAt: '', status: 'active' },
  { id: 'a3', username: 'viewer', nickname: '只读观察员', role: 'viewer', roleName: '只读观察员', lastLoginAt: '', status: 'active' },
]

let currentAdmin: AdminUser = admins[0]

// ─────────── 业务数据：空库起步（机器人账号已全部清除）───────────
let users: UserAccount[] = loadRows<UserAccount>('users').map((u) => ({ ...u, points: Number(u.points) || 0 }))
let devices: DeviceBinding[] = loadRows<DeviceBinding>('devices')
// 解绑只做「管理端本地隐藏」，落盘记住被隐藏的设备，免得刷新后又被真实数据拉回来显得像没生效
let hiddenDevices: string[] = loadRows<string>('devicesHidden')
let tasks: TaskLog[] = loadRows<TaskLog>('tasks')
let audits: AuditLog[] = loadRows<AuditLog>('audits')
let alerts: AlertItem[] = loadRows<AlertItem>('alerts')

const defaultConfig: SystemConfig = {
  rateLimitPerMin: 60,
  dashboardRefreshSec: 5,
  alertThresholdConsecutiveFail: 3,
  alertHighFreqPerMin: 120,
  sessionTimeoutMin: 30,
  allowRemoteLogout: true,
}
let systemConfig: SystemConfig = loadObject<SystemConfig>('config', defaultConfig)

/**
 * v3.8.2：从 ntfy 账号上行队列同步真实注册账号。
 * 不用 token / 不等后端；队列里 type=account 的事件按 uid 覆盖合并。
 */
let _syncing: Promise<{ added: number; updated: number }> | null = null
async function syncAccountsFromQueue(): Promise<{ added: number; updated: number }> {
  if (_syncing) return _syncing
  _syncing = (async () => {
    let added = 0, updated = 0
    // ① ntfy 队列（最近上报的账号事件）
    const events = await fetchAccountEvents()
    if (events.length) {
      const m = mergeAccountEvents(users, events)
      users = m.users; added += m.added; updated += m.updated
    }
    // ② GitHub data/users 全量档案（新老账号，无需 token）
    const cloud = await fetchAllAccountsFromGitHub()
    if (cloud.length) {
      const m = mergeAccounts(users, cloud)
      users = m.users; added += m.added
    }
    // ③ 应用控制面永久封禁状态，管理端与 App 实际封禁保持一致
    const banned = await pullBannedUsers()
    let banChanged = false
    if (banned.length) {
      // v4.4.4：版本<4.4.1账号彻底删除（不是冻结），从数据源移除
      const before = users.length
      users = users.filter((u) => !banned.includes(u.username))
      if (users.length !== before) banChanged = true
    }
    if (added || updated || banChanged) {
      saveRows('users', users)
      audit('同步客户端账号', '队列 + GitHub 数据面',
        '新增 ' + added + ' / 更新 ' + updated + (banChanged ? ' / 封禁状态已同步' : ''))
    }
    return { added, updated }
  })().finally(() => { _syncing = null })
  return _syncing
}

/**
 * v3.7.25：把当前全量数据推到 GitHub data 分支。
 * 写操作（积分发放 / 账号管理 / 客服私信 / 配置保存…）因此是**真实落库**的，
 * 换一台电脑打开管理端也能看到，客户端 App 也能读到。
 */
async function syncToCloud(): Promise<void> {
  if (!hasGitHubToken()) return
  try {
    await putStoreFile({
      updatedAt: new Date().toISOString(),
      users,
      devices,
      tasks,
      audits,
      alerts,
      config: systemConfig,
    })
    for (const u of users) {
      const uid = String(u.uid || u.id || '')
      if (uid) await putUserFile(uid, u)
    }
  } catch {
    // 云端写失败不影响本机操作
  }
}

/** 审计留痕：所有管理动作写入真实日志并持久化 */
function audit(action: string, target: string, detail = ''): void {
  audits.unshift({
    id: `aud_${Date.now()}_${rand(100, 999)}`,
    operator: currentAdmin.nickname,
    action,
    target,
    detail,
    ip: '本地会话',
    createdAt: nowText(),
  })
  audits = audits.slice(0, 500)
  saveRows('audits', audits)
}

// ─────────── 看板：全部基于真实数据 ───────────
function zeroSeries(hours: number): { time: string; value: number }[] {
  const now = Date.now()
  const step = (24 / hours) * 3600000
  return Array.from({ length: hours }, (_, i) => {
    const t = new Date(now - (hours - 1 - i) * step)
    return { time: `${pad(t.getHours())}:00`, value: 0 }
  })
}

// v4.5.8：用真实数据按时间桶统计，替代全 0 序列
function realSeries(
  points: { time: number }[],
  hours: number,
  label: (d: Date) => string,
): { time: string; value: number }[] {
  const now = Date.now()
  const span = hours * 3600000
  const step = span / hours
  const buckets = Array.from({ length: hours }, (_, i) => {
    const ts = now - span + i * step
    return { time: label(new Date(ts)), value: 0, start: ts, end: ts + step }
  })
  for (const p of points) {
    const t = Number(p.time || 0)
    if (!t) continue
    const b = buckets.find((x) => t >= x.start && t < x.end)
    if (b) b.value++
  }
  return buckets.map(({ time, value }) => ({ time, value }))
}

function isoMs(v: unknown): number {
  const s = String(v || '')
  if (!s) return 0
  const t = Date.parse(s)
  return Number.isFinite(t) ? t : 0
}

function genDashboard(): DashboardData {
  // 与 users 页口径一致：低于 4.4.1 的账号不纳入统计（版本未知保留）
  const isOldVersion = (v: unknown): boolean => {
    const m = String(v || '').match(/(\d+)\.(\d+)\.(\d+)/)
    if (!m) return false
    const a = [Number(m[1]), Number(m[2]), Number(m[3])]
    const b = [4, 4, 1]
    for (let i = 0; i < 3; i++) { if (a[i] > b[i]) return false; if (a[i] < b[i]) return true }
    return false
  }
  const visibleUsers = users.filter((u) => !isOldVersion((u as any).clientVersion || (u as any).version))
  // v4.2.0：被口径过滤掉的旧版账号单独计数并显式展示，不再静默消失（云上有账号、页面显示 0 会被当成假的）
  const hiddenLegacyUsers = users.length - visibleUsers.length
  const onlineNow = onlineFromCache().length
  const activeUsers = visibleUsers.filter((u) => u.status === 'active').length
  const taskTotal = tasks.length
  const taskSuccess = tasks.filter((t) => t.status === 'success').length
  const taskFailed = tasks.filter((t) => t.status === 'failed').length
  const runningTasks = tasks.filter((t) => t.status === 'running').length

  const kpis: KpiCard[] = [
    { key: 'totalUsers', label: '总注册账号数（仅 v4.4.1 及以上）', value: visibleUsers.length, trend: 0, trendLabel: '当前', compareType: 'mom' },
    { key: 'legacyUsers', label: '旧版账号（低于 v4.4.1，未计入上方统计）', value: hiddenLegacyUsers, unit: '个', trend: 0, trendLabel: '当前', compareType: 'mom' },
    { key: 'online', label: '真实在线用户（5分钟内上报）', value: onlineNow, unit: '人', trend: 0, trendLabel: '当前', compareType: 'mom' },
    { key: 'activeUsers', label: '正常状态账号', value: activeUsers, trend: 0, trendLabel: '当前', compareType: 'mom' },
    { key: 'taskTotal', label: '任务总执行量', value: taskTotal, trend: 0, trendLabel: '当前', compareType: 'mom' },
    { key: 'taskSuccess', label: '任务成功量', value: taskSuccess, trend: 0, trendLabel: '当前', compareType: 'mom' },
    { key: 'taskFailed', label: '任务失败量', value: taskFailed, trend: 0, trendLabel: '当前', compareType: 'mom' },
    { key: 'concurrency', label: '执行中任务', value: runningTasks, unit: '个', trend: 0, trendLabel: '当前', compareType: 'mom' },
  ]

  return {
    kpis,
    onlineTrend: realSeries(
      onlineFromCache().map((u) => ({ time: isoMs(u.lastHeartbeat) })),
      24,
      (d) => `${pad(d.getHours())}:00`,
    ),
    registerTrend: realSeries(
      visibleUsers.map((u) => ({ time: isoMs(u.createdAt) })),
      30,
      (d) => `${pad(d.getMonth() + 1)}-${pad(d.getDate())}`,
    ),
    dailyRegister: realSeries(
      visibleUsers.map((u) => ({ time: isoMs(u.createdAt) })),
      7,
      (d) => `${pad(d.getMonth() + 1)}-${pad(d.getDate())}`,
    ),
    dailyTasks: realSeries(
      tasks.map((t) => ({ time: isoMs(t.startAt) })),
      7,
      (d) => `${pad(d.getMonth() + 1)}-${pad(d.getDate())}`,
    ),
    taskTypeDist: [
      { name: '对话', value: tasks.filter((t) => t.type === 'chat').length },
      { name: 'Agent 任务', value: tasks.filter((t) => t.type === 'agent').length },
      { name: '自动化', value: tasks.filter((t) => t.type === 'automation').length },
    ],
    deviceDist: (() => {
      const m = new Map<string, number>()
      for (const d of devices) {
        const k = String((d as any).model || (d as any).platform || '未知设备')
        m.set(k, (m.get(k) || 0) + 1)
      }
      return [...m.entries()].map(([name, value]) => ({ name, value }))
    })(),
    funnel: [
      { name: '注册', value: visibleUsers.length },
      { name: '绑定设备', value: devices.length },
      { name: '发起任务', value: taskTotal },
      { name: '完成任务', value: taskSuccess },
    ],
    concurrency: runningTasks,
  }
}

// ─────────── 实时推送（仅推送真实数据快照，不伪造告警）───────────
type Listener = (data: unknown) => void
const listeners = new Map<string, Set<Listener>>()

function emit(channel: string, data: unknown) {
  listeners.get(channel)?.forEach((fn) => fn(data))
}

let wsTimer: ReturnType<typeof setInterval> | null = null
let wsStarted = false

export function startRealtime() {
  if (wsStarted) return
  wsStarted = true
  wsTimer = setInterval(() => {
    // v4.1.0：每轮先拉真实 lastSeenAt，再推快照；不再推送本地 devices 里的假在线
    void refreshPresence().then(() => {
      emit('kpi', genDashboard())
      emit('online', onlineFromCache())
    })
  }, 3000)
}

export function subscribe(channel: string, fn: Listener): () => void {
  if (!listeners.has(channel)) listeners.set(channel, new Set())
  listeners.get(channel)!.add(fn)
  return () => listeners.get(channel)?.delete(fn)
}

export function stopRealtime() {
  if (wsTimer) clearInterval(wsTimer)
  wsStarted = false
}

// ─────────── 真实在线口径（v4.1.0）───────────
// 依据：App 心跳写入 data/users/<uid>.json 的 lastSeenAt（lib/core/cloud.dart heartbeat）。
// 判定：lastSeenAt 落在最近 ONLINE_WINDOW_MIN 分钟内即视为在线；没有上报就是 0，不编造。
export const ONLINE_WINDOW_MIN = 5

let presence: PresenceRow[] = []
let presenceFetchedAt = 0
let presenceLoading: Promise<void> | null = null
/** GitHub 匿名接口限流 60 次/小时，所以最快 90 秒拉一次；期间靠已存时间戳自然判离线 */
const PRESENCE_MIN_REFRESH_MS = 90 * 1000

function onlineFromCache(): OnlineUser[] {
  const cutoff = Date.now() - ONLINE_WINDOW_MIN * 60 * 1000
  return presence
    .filter((p) => p.seenMs > 0 && p.seenMs >= cutoff)
    .sort((a, b) => b.seenMs - a.seenMs)
    .map((p) => ({
      sessionId: `s_${p.uid.slice(-8)}`,
      username: p.username,
      deviceId: p.uid,
      deviceShort: p.model,
      loginAt: tsText(p.seenMs),
      clientVersion: p.version,
      // 客户端不上报 IP 属地（data/users 里没有该字段），如实标「未上报」，不写破折号混过去
      ipRegion: '未上报',
      lastHeartbeat: tsText(p.seenMs),
    }))
}

/** 拉一次真实在线数据（data/users 的 lastSeenAt）。并发去重、限频，失败保留旧快照。 */
export async function refreshPresence(force = false): Promise<void> {
  if (presenceLoading) return presenceLoading
  if (!force && presenceFetchedAt && Date.now() - presenceFetchedAt < PRESENCE_MIN_REFRESH_MS) return
  presenceLoading = (async () => {
    try {
      const rows = await fetchPresence()
      presence = rows
      presenceFetchedAt = Date.now()
    } catch {
      /* 网络失败：保留上一次真实快照 */
    } finally {
      presenceLoading = null
    }
  })()
  return presenceLoading
}

export function presenceSnapshot(): { rows: OnlineUser[]; fetchedAt: number; windowMin: number } {
  return { rows: onlineFromCache(), fetchedAt: presenceFetchedAt, windowMin: ONLINE_WINDOW_MIN }
}


// ─────────── 数据引擎 API（与真实后端同签名）───────────
export const mockApi = {
  async login(username: string, password: string) {
    await sleep(400)
    const admin = admins.find((a) => a.username === username)
    if (!admin || password !== ADMIN_PASSWORD || admin.status === 'disabled') {
      throw { response: { status: 401, data: { message: '账号或密码错误' } } }
    }
    currentAdmin = admin
    admin.lastLoginAt = nowText()
    audit('管理员登录', username)
    const token = btoa(`${username}:${Date.now()}:mock-jwt`)
    const expiresAt = Date.now() + systemConfig.sessionTimeoutMin * 60000
    return { token, expiresAt, admin }
  },

  async me() {
    await sleep(100)
    return currentAdmin
  },

  async dashboard(): Promise<DashboardData> {
    await sleep(200)
    return genDashboard()
  },

  async alerts(): Promise<AlertItem[]> {
    await sleep(100)
    return alerts
  },

  async markAlertRead(id: string) {
    alerts = alerts.map((a) => (a.id === id ? { ...a, read: true } : a))
    saveRows('alerts', alerts)
    return true
  },

  async onlineUsers(): Promise<OnlineUser[]> {
    await refreshPresence(true)
    return onlineFromCache()
  },

  async forceLogout(sessionId: string) {
    await sleep(200)
    // v4.1.0：静态站没有服务端会话可踢。这里只把该会话从管理端在线列表里摘掉，
    // 并在审计里写明「仅管理端隐藏，未下发到客户端」，不再假装踢下线成功。
    const before = presence.length
    presence = presence.filter((p) => `s_${p.uid.slice(-8)}` !== sessionId)
    audit('强制下线', sessionId, `管理端本地隐藏该会话（未下发客户端，${before - presence.length} 条）`)
    return true
  },

  // 用户账号（空库起步，支持真实账号写入）
  async users(query: Record<string, unknown>): Promise<PageResult<UserAccount>> {
    await sleep(120)
    // v4.0.4：GitHub data/users 优先、立即读（ntfy 队列慢，绝不阻塞首屏）
    try {
      const cloud = await fetchAllAccountsFromGitHub()
      if (cloud.length) {
        const m = mergeAccounts(users, cloud)
        users = m.users
        saveRows('users', users)
      }
    } catch { /* 忽略网络异常，仍返回本地已有数据 */ }
    // v4.0.7：直接强制拉取 ntfy（绕过并发锁），确保用户页一定能看到全国账号
    _syncing = null
    const events = await fetchAccountEvents()
    if (events.length) {
      const m = mergeAccountEvents(users, events)
      users = m.users
      saveRows('users', users)
    }
    let list = [...users]
    if (query.username) list = list.filter((u) => u.username.includes(String(query.username)))
    if (query.status) list = list.filter((u) => u.status === query.status)
    if (query.ipRegion) list = list.filter((u) => u.ipRegion === query.ipRegion)
    const page = Number(query.page) || 1
    const pageSize = Number(query.pageSize) || 10
    const total = list.length
    const start = (page - 1) * pageSize
    return { list: list.slice(start, start + pageSize), total, page, pageSize }
  },

  async freezeUser(id: string, freeze: boolean) {
    await sleep(300)
    const u = users.find((x) => x.id === id)
    if (u) u.status = freeze ? 'frozen' : 'active'
    saveRows('users', users)
    if (u) {
      const okCloud = await putUserFile(u.id, {
        uid: u.id,
        username: u.username,
        points: u.points,
        pointsAt: new Date().toISOString(),
        frozen: freeze,
        updatedAt: new Date().toISOString(),
      })
      audit(freeze ? '冻结账号' : '解封账号', u.username,
        okCloud ? '已同步云端' : '仅本地，未配置 GitHub token')
    }
    return true
  },

  // 重置密码：静态站没有服务端会话，也没有下发客户端的密码命令通道，
  // 所以这里根本改不了客户端上的密码。以前返回固定值 '1234' 并弹「新密码：1234」，
  // 等于伪造一个「已重置」的结果；现在如实返回 applied:false，只写审计记录。
  async resetPassword(id: string) {
    await sleep(300)
    audit('重置密码', id, '未执行：管理端无法修改客户端密码（无服务端、无密码下发命令），仅记录本条审计')
    return { newPassword: '', applied: false }
  },

  async setUserPoints(id: string, points: number) {
    await sleep(300)
    const u = users.find((x) => x.id === id)
    if (!u) throw new Error('用户不存在')
    const next = Math.max(0, Math.round(Number(points) || 0))
    const before = u.points || 0
    u.points = next
    saveRows('users', users)
    // v3.8.2：写进 GitHub data/users/<uid>.json，客户端 adoptRemotePoints 才能读到。
    // 没有 token 时 putUserFile 返回 false（本地仍生效），UI 会提示。
    const okCloud = await putUserFile(u.id, {
      uid: u.id,
      username: u.username,
      points: next,
      pointsAt: new Date().toISOString(),
      frozen: u.status === 'frozen',
      updatedAt: new Date().toISOString(),
    })
    // v4.1.3：零 token 真实闭环 —— 无论 GitHub 是否写入成功，
    // 都通过 ntfy 控制面下发 set_points，App 轮询后真实应用。
    await sendCommand({ op: 'set_points', target: u.username, points: next,
      reason: '管理员调整积分' })
    // 口径纠正：写 data 分支 = 命令/数据已入队，客户端拉取后才生效；管不到是否已拉取。
    // cloudSynced 以前写成 `okCloud || true` 恒为 true，会让「仅本地」也显示成「已同步」。
    audit('调整积分', u.username,
      `${before} → ${next}（` +
      (okCloud ? '已写入 data 分支 data/users，客户端拉取后生效' : '仅本机，未写入云端') +
      '）')
    return { points: next, cloudSynced: okCloud === true }
  },

  // 批量冻结/解封：以前只改本机内存 + 审计里写「N 个账号」，客户端毫无变化却像执行成功。
  // 现在和单个冻结一样逐个写 data/users/<uid>.json，审计里如实写明云端成功/失败个数。
  async batchFreeze(ids: string[], freeze: boolean) {
    await sleep(400)
    const targets = users.filter((u) => ids.includes(u.id))
    targets.forEach((u) => {
      u.status = freeze ? 'frozen' : 'active'
    })
    saveRows('users', users)
    let okCloud = 0
    for (const u of targets) {
      const ok = await putUserFile(u.id, {
        uid: u.id,
        username: u.username,
        points: u.points,
        pointsAt: new Date().toISOString(),
        frozen: freeze,
        updatedAt: new Date().toISOString(),
      })
      if (ok) okCloud++
    }
    const act = freeze ? '批量冻结' : '批量解封'
    const detail =
      targets.length === 0
        ? '没有匹配到账号，未做任何改动'
        : okCloud === targets.length
          ? `已写入 data/users/*.json（${okCloud} 个），客户端拉取后生效`
          : `${targets.length} 个账号：云端写入成功 ${okCloud} 个、失败 ${targets.length - okCloud} 个（未配置 GitHub token 或权限不足）；失败部分仅本机生效，客户端拉取前不会有变化`
    audit(act, `${targets.length} 个账号`, detail)
    return true
  },

  // 设备绑定：以 data/users 的真实设备信息（uid / 机型 / 客户端版本 / lastSeenAt）为准，
  // 不再只读管理员浏览器缓存里的 devices，否则云端有设备、页面却显示 0 台。
  async devices(query: Record<string, unknown>): Promise<PageResult<DeviceBinding>> {
    await sleep(300)
    await refreshPresence()
    const cutoff = Date.now() - ONLINE_WINDOW_MIN * 60 * 1000
    const real: DeviceBinding[] = presence.map((p) => ({
      deviceId: p.uid,
      // 机型列必须显示真实 model（data/users 的 model 字段），不能拿 deviceId 末 8 位冒充机型
      deviceShort: p.model || '未上报机型',
      username: p.username,
      boundAt: '',
      lastActiveAt: p.seenMs ? tsText(p.seenMs) : '',
      clientVersion: p.version,
      online: p.seenMs > 0 && p.seenMs >= cutoff,
    }))
    // 云端读不到时回落到本机历史记录，避免把「网络失败」显示成「0 台设备」
    let list = (real.length ? real : [...devices]).filter((d) => !hiddenDevices.includes(d.deviceId))
    if (query.username) list = list.filter((d) => d.username.includes(String(query.username)))
    if (query.online !== undefined && query.online !== '') list = list.filter((d) => d.online === (query.online === 'true'))
    const page = Number(query.page) || 1
    const pageSize = Number(query.pageSize) || 10
    const total = list.length
    const start = (page - 1) * pageSize
    return { list: list.slice(start, start + pageSize), total, page, pageSize }
  },

  async unbindDevice(deviceId: string) {
    await sleep(300)
    if (!hiddenDevices.includes(deviceId)) hiddenDevices = [...hiddenDevices, deviceId]
    saveRows('devicesHidden', hiddenDevices)
    devices = devices.filter((d) => d.deviceId !== deviceId)
    saveRows('devices', devices)
    // 静态站没有服务端会话，这里只能在本机隐藏，不能真解绑客户端，如实记录
    audit('隐藏设备', deviceId, '仅在管理端隐藏该设备（无服务端会话，未下发客户端）')
    return true
  },

  // 任务日志
  async tasks(query: Record<string, unknown>): Promise<PageResult<TaskLog>> {
    await sleep(300)
    let list = [...tasks]
    if (query.username) list = list.filter((t) => t.username.includes(String(query.username)))
    if (query.status) list = list.filter((t) => t.status === query.status)
    if (query.type) list = list.filter((t) => t.type === query.type)
    const page = Number(query.page) || 1
    const pageSize = Number(query.pageSize) || 10
    const total = list.length
    const start = (page - 1) * pageSize
    return { list: list.slice(start, start + pageSize), total, page, pageSize }
  },

  async exportTasks(): Promise<Blob> {
    await sleep(500)
    const header = '任务编号,账号,类型,状态,开始时间,结束时间,耗时(ms),结果,设备\n'
    const rows = tasks.map((t) => `${t.taskNo},${t.username},${t.typeName},${t.statusName},${t.startAt},${t.endAt},${t.durationMs},${t.result},${t.deviceShort}`).join('\n')
    const csv = '\uFEFF' + header + rows
    return new Blob([csv], { type: 'text/csv;charset=utf-8' })
  },

  // 审计日志
  async audits(query: Record<string, unknown>): Promise<PageResult<AuditLog>> {
    await sleep(300)
    let list = [...audits]
    if (query.operator) list = list.filter((a) => a.operator.includes(String(query.operator)))
    if (query.action) list = list.filter((a) => a.action === query.action)
    const page = Number(query.page) || 1
    const pageSize = Number(query.pageSize) || 10
    const total = list.length
    const start = (page - 1) * pageSize
    return { list: list.slice(start, start + pageSize), total, page, pageSize }
  },

  /** 手动/自动从 ntfy 队列同步客户端账号，返回新增与更新数。 */
  async syncAccounts(): Promise<{ added: number; updated: number; total: number }> {
    const r = await syncAccountsFromQueue()
    return { ...r, total: users.length }
  },

  async getConfig(): Promise<SystemConfig> {
    await sleep(200)
    return { ...systemConfig }
  },

  async saveConfig(cfg: SystemConfig) {
    await sleep(400)
    systemConfig = { ...cfg }
    saveObject('config', systemConfig)
    audit('修改系统配置', '全局配置', '更新限流/看板/告警参数')
    return true
  },
}

function sleep(ms: number) {
  return new Promise((r) => setTimeout(r, ms))
}
