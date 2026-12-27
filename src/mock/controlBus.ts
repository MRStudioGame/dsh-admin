/** v4.0.7：管理端控制面（ntfy 公共队列，零配置） */
export const ADMIN_TOPIC = 'dshctrl_4f8a2b91c7d30e6a'
export const USER_TOPIC = 'dshuser_9e2c7a14b8f30d51'
export const REDEEM_TOPIC = 'dshredeem_3c8a91f2b7d40e6a'
export const GRANT_TOPIC = 'dshgrant_6e4c8a12f30d9b75'
const ADMIN_URL = `https://ntfy.sh/${ADMIN_TOPIC}`
const GRANT_URL = `https://ntfy.sh/${GRANT_TOPIC}`
const USER_URL = `https://ntfy.sh/${USER_TOPIC}`

import { putDataFileDetailed, fetchDataFile } from './ghStore'
/** 最近一次下发失败原因（供 UI 显示，不再泛泛「下发失败」） */
export let lastDispatchError = ''
function setErr(msg: string) { lastDispatchError = msg }

type CommandItem = Record<string, unknown> & { at: number; gid?: string }

/** 从 GitHub data/commands.json 追加一条指令（保留最近 80 条） */
async function pushViaGitHub(cmd: Record<string, unknown>): Promise<boolean> {
  try {
    const cur = await fetchDataFile<CommandItem[]>('data/commands.json') || []
    const item: CommandItem = { ...cmd, at: Date.now(), gid: `g_${Date.now()}_${Math.random().toString(36).slice(2, 8)}` }
    const next = [...cur, item].slice(-80)
    // v5.4：直接拿详细结果，把「为什么失败」原样带到 UI
    const r = await putDataFileDetailed('data/commands.json', next)
    if (r.ok) { setErr(''); return true }
    setErr(r.error)
    return false
  } catch (e) {
    setErr('云端写入异常：' + String(e))
    return false
  }
}

/** 下发控制指令（暂停服务 / 封禁 / 解封 / 客服回复 / 私信 / 积分 / 限时免费） */
export async function sendCommand(cmd: Record<string, unknown>): Promise<boolean> {
  // v5.3：ntfy.sh 对浏览器 Origin 返回 40399 blocked，改走 GitHub data/commands.json 权威下发
  const ok = await pushViaGitHub(cmd)
  if (ok) { setErr(''); return true }
  const gitHubReason = lastDispatchError
  // 兜底尝试 ntfy（仅无 Origin 的本地/Node 环境可用，浏览器下必被 40399 拦截）
  try {
    const res = await fetch(ADMIN_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain' },
      body: JSON.stringify({ ...cmd, at: Date.now() }),
    })
    if (res.ok) { setErr(''); return true }
    const body = await res.text().catch(() => '')
    setErr(`${gitHubReason}；ntfy 兜底也被拦截（HTTP ${res.status}${body.includes('40399') ? '，浏览器来源被禁' : ''}）`)
  } catch (e) {
    setErr(`${gitHubReason}；ntfy 兜底网络异常（${String(e)}）`)
  }
  return false
}

/** 全员补贴：增量发放到独立 grant 队列，App 端去重领取 */
export async function grantAll(delta: number, reason: string, grantId: string): Promise<boolean> {
  return sendCommand({ op: 'add_points', target: 'all', delta, reason, grantId })
}

/**
 * v5.4：客服消息发送（真正能让 App 收到的那条路）。
 *
 * 背景（实测）：App 只在两处收客服消息 ——
 *   ① 拉 `data` 分支的 `data/support/<uid>.json`（from='cs' 的条目）；
 *   ② 轮询 ntfy 控制面（浏览器写入被 40399 拦，管理端用不了）。
 * 所以只调 sendCommand 写 commands.json 是发不到用户的（App 的 _applyCommand
 * 没有 support_* 分支）。这里改为：优先直接写用户客服文件，同时仍发一条
 * commands.json 指令做兼容，任一路成功即视为成功。
 */
export type SupportSendResult = { ok: boolean; detail: string }

export async function sendSupportMessage(opts: {
  user: string
  uid?: string
  text: string
}): Promise<SupportSendResult> {
  const at = Date.now()
  const text = opts.text.trim()
  if (!opts.user || !text) return { ok: false, detail: '缺少用户名或内容' }
  let fileOk = false
  let fileErr = ''
  if (opts.uid) {
    const path = `data/support/${opts.uid}.json`
    const cur = (await fetchDataFile<Record<string, unknown>>(path)) || {}
    const msgs = Array.isArray(cur.messages) ? (cur.messages as Record<string, unknown>[]) : []
    msgs.push({ id: `cs_${at}`, from: 'cs', text, at })
    const payload = { ...cur, uid: opts.uid, updatedAt: at, messages: msgs.slice(-300) }
    const r = await putDataFileDetailed(path, payload)
    fileOk = r.ok
    if (!r.ok) fileErr = r.error
  }
  const cmdOk = await sendCommand({
    op: 'support_send',
    target: opts.user,
    text,
    uid: opts.uid || '',
  })
  const ok = fileOk || cmdOk
  const detail = ok
    ? ''
    : [
        opts.uid ? '' : '缺少该用户的 uid（先在收件箱点一次「刷新」以同步 uid）',
        fileErr ? `客服文件写入失败：${fileErr}` : '',
        lastDispatchError ? `指令下发失败：${lastDispatchError}` : '',
      ]
        .filter(Boolean)
        .join('；')
  return { ok, detail }
}

/** v4.7.0：用户评价（官网滚动墙数据源） */
const REVIEW_TOPIC = 'dshreview_7f3a9c2e5b1d8406'
const REVIEW_URL = `https://ntfy.sh/${REVIEW_TOPIC}`

export async function pullReviews(maxPoll = 30): Promise<Record<string, unknown>[]> {
  const out: Record<string, unknown>[] = []
  const seen = new Set<string>()
  for (let i = 0; i < maxPoll; i++) {
    try {
      const res = await fetch(`${REVIEW_URL}/json?poll=1`, { signal: AbortSignal.timeout(4000) })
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
        try {
          const b = JSON.parse(m.message)
          if (b.op === 'review' || b.reviewId) out.push(b)
        } catch { /* skip */ }
      }
      if (got === 0) break
    } catch { break }
  }
  return out.sort((a, b) => Number(b.at || 0) - Number(a.at || 0))
}

/** 下架一条评价：发 takedown 指令，官网 JS 收到后本地隐藏 */
export async function takedownReview(reviewId: string): Promise<boolean> {
  try {
    const res = await fetch(REVIEW_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain', 'X-Title': 'dshreview' },
      body: JSON.stringify({ op: 'takedown', reviewId, at: Date.now() }),
    })
    return res.ok
  } catch { return false }
}

/** 拉取云端聊天记录（管理员可查看所有用户对话）。 */
export async function pullChats(maxPoll = 40): Promise<Record<string, unknown>[]> {
  const out: Record<string, unknown>[] = []
  const seen = new Set<string>()
  for (let i = 0; i < maxPoll; i++) {
    try {
      const res = await fetch('https://ntfy.sh/dshchat_2f7a91c4b8e60d35/json?poll=1', { signal: AbortSignal.timeout(4000) })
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
        try {
          const b = JSON.parse(m.message) as Record<string, unknown>
          out.push(b)
        } catch { /* skip */ }
      }
      if (got === 0) break
    } catch { break }
  }
  return out.sort((a, b) => Number(b.at || 0) - Number(a.at || 0))
}

/** 拉取用户上行（客服消息 / 申诉） */
/** 拉取账号队列里的 username -> version 映射（用于按版本过滤） */
export async function pullAccountVersions(maxPoll = 20): Promise<Record<string, string>> {
  const out: Record<string, string> = {}
  const seen = new Set<string>()
  for (let i = 0; i < maxPoll; i++) {
    try {
      const res = await fetch('https://ntfy.sh/dshcs_9c41f7b28e5a6d03b7/json?poll=1', { signal: AbortSignal.timeout(4000) })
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
        if (b?.type !== 'account') continue
        const u = String(b.username || b.uid || '')
        if (u) out[u] = String(b.version || '')
      }
      if (got === 0) break
    } catch { break }
  }
  return out
}

/** 拉取控制面 ban 指令中被永久封禁的账号名（用于管理端状态同步）。 */
export async function pullBannedUsers(maxPoll = 30): Promise<string[]> {
  const out = new Set<string>()
  // ① 云端 hot_config.json 的 banned_users（准确、可控，优先）
  try {
    const r = await fetch('/api/banned_users.json', { signal: AbortSignal.timeout(5000) })
    if (r.ok) {
      const cfg = await r.json() as Record<string, unknown>
      const list = cfg.banned_users
      if (Array.isArray(list)) for (const u of list) if (typeof u === 'string' && u) out.add(u)
      if (out.size) return [...out]
    }
  } catch { /* fallthrough */ }
  // ② ntfy 控制面（补充）
  for (let i = 0; i < maxPoll; i++) {
    try {
      const res = await fetch(`${ADMIN_URL}/json?poll=1`, { signal: AbortSignal.timeout(4000) })
      if (!res.ok) break
      const rows = await res.json() as Array<{ message?: string }>
      for (const r of rows) {
        if (!r.message) continue
        let o: Record<string, unknown>
        try { o = JSON.parse(r.message) } catch { continue }
        if (o.op !== 'ban' || o.until !== '永久') continue
        const targets = Array.isArray(o.targets) ? o.targets : (typeof o.target === 'string' && o.target !== 'all' ? [o.target] : [])
        for (const t of targets) if (typeof t === 'string' && t) out.add(t)
      }
      break
    } catch { break }
  }
  return [...out]
}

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

/** 刷新 DS API 余额：直连官方接口（真刷新），失败回退 ntfy 缓存 */
// v5.0.0：旧两路 key 疑似泄露已作废，改为单一新 key（与客户端 ChatModels 一致）
// v5.1：内置通道密钥分段混淆，前端不出现完整明文。
const _KEY_ENC: string[] = [
  '79,87,17,10,14,14,12,4',
  '101,106,111,106,108,109,108,105',
  '34,35,37,115,32,115,114,115',
  '10,82,83,9,95,83,15,90',
  '50,98,55',
];
const _KEY_MASK = [0x3C, 0x5A, 0x1F, 0x7E, 0x4D];
function builtinToken(): string {
  let out = '';
  for (let i = 0; i < _KEY_ENC.length; i++) {
    const m = _KEY_MASK[i % _KEY_MASK.length];
    for (const n of _KEY_ENC[i].split(',')) out += String.fromCharCode(Number(n) ^ m ^ (i * 7));
  }
  return out;
}
const DS_KEYS = [
  { key: 'API', token: builtinToken() },
];
export async function pullDsBalance(): Promise<Record<string, unknown> | null> {
  const items: Record<string, unknown>[] = []
  for (const k of DS_KEYS) {
    try {
      const r = await fetch('https://api.deepseek.com/v1/user/balance', {
        headers: { Authorization: `Bearer ${k.token}` },
        signal: AbortSignal.timeout(5000),
      })
      if (!r.ok) throw new Error('http ' + r.status)
      const d = await r.json() as Record<string, unknown>
      const info = ((d.balance_infos as Record<string, unknown>[]) || [{}])[0]
      items.push({ key: k.key, available: !!d.is_available, currency: info.currency || 'CNY',
        total: info.total_balance || '0', topped: info.topped_up_balance || '0',
        granted: info.granted_balance || '0' })
    } catch {
      items.push({ key: k.key, available: false, total: '—', topped: '—', granted: '—' })
    }
  }
  if (items.some(x => x.total !== '—')) return { type: 'ds_balance', at: Date.now(), items }
  // 回退：读 ntfy 缓存
  try {
    const r = await fetch('https://ntfy.sh/dshbalance_8f3c1e92a7d460b5/json?poll=1', { signal: AbortSignal.timeout(5000) })
    if (!r.ok) return null
    const lines = (await r.text()).split('\n').filter(Boolean)
    if (!lines.length) return null
    const msg = JSON.parse(lines[lines.length - 1])
    return JSON.parse(msg.message || '{}')
  } catch { return null }
}
