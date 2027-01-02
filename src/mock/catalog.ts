// ===== 插件市场 / 版本发布 Mock 数据 =====
// 与客户端插件目录三大分类保持一致；真实后端接入后由 src/api/index.ts 的 realImpl 接管。
import type { PluginItem, PluginStatus, ReleasePayload, ReleaseRecord, ReleaseStatus } from '@/types'

const statusName: Record<PluginStatus, string> = {
  published: '已上架',
  gray: '灰度中',
  offline: '已下架',
  draft: '待发布',
}

let plugins: PluginItem[] = [
  { id: 'ui_theme', name: '沉浸式主题', category: 'UI 美化插件', author: 'MR Studio', version: '1.8.2', status: 'published', statusName: '已上架', installs: 12840, rating: 4.8, grayPercent: 100, updatedAt: '2026-11-14', desc: '全局配色、圆角与动效统一，支持按会话切换主题。' },
  { id: 'ui_font', name: '字阶精调', category: 'UI 美化插件', author: 'MR Studio', version: '1.2.0', status: 'published', statusName: '已上架', installs: 9261, rating: 4.7, grayPercent: 100, updatedAt: '2026-11-11', desc: '六级字阶与行高，长文阅读与代码块独立字号。' },
  { id: 'ui_motion', name: '弹性动效包', category: 'UI 美化插件', author: 'MR Studio', version: '2.0.1', status: 'gray', statusName: '灰度中', installs: 3410, rating: 4.6, grayPercent: 20, updatedAt: '2026-11-15', desc: '统一 380ms 弹簧曲线与下拉手势回弹。' },
  { id: 'util_notice', name: '通知聚合', category: '实用插件', author: 'MR Studio', version: '3.1.0', status: 'published', statusName: '已上架', installs: 21390, rating: 4.9, grayPercent: 100, updatedAt: '2026-11-13', desc: '长任务前台进度通知，支持暂停与取消。' },
  { id: 'util_screenshot', name: '截图工具箱', category: '实用插件', author: 'MR Studio', version: '1.6.4', status: 'published', statusName: '已上架', installs: 15720, rating: 4.5, grayPercent: 100, updatedAt: '2026-11-09', desc: '区域 / 长截图，敏感信息自动打码归档。' },
  { id: 'modsearch', name: '网页搜索', category: '实用插件', author: 'MR Studio', version: '2.4.0', status: 'published', statusName: '已上架', installs: 18433, rating: 4.7, grayPercent: 100, updatedAt: '2026-11-08', desc: '任务需要外部信息时联网检索并回传来源。' },
  { id: 'util_export', name: '多格式导出', category: '实用插件', author: 'MR Studio', version: '1.9.3', status: 'offline', statusName: '已下架', installs: 7721, rating: 4.2, grayPercent: 0, updatedAt: '2026-10-26', desc: 'docx / xlsx / pdf / html 导出，等待签名更新。' },
  { id: 'fun_pet', name: '桌面宠物', category: '娱乐与便利插件', author: 'MR Studio', version: '1.3.2', status: 'published', statusName: '已上架', installs: 11092, rating: 4.6, grayPercent: 100, updatedAt: '2026-11-07', desc: '跟随任务状态变化的轻量桌面伙伴。' },
  { id: 'fun_voice', name: '语音播报', category: '娱乐与便利插件', author: 'MR Studio', version: '1.1.0', status: 'draft', statusName: '待发布', installs: 0, rating: 0, grayPercent: 0, updatedAt: '2026-11-15', desc: '动作流自然语言播报，适配车载场景。' },
  { id: 'agi_memory', name: '记忆治理', category: 'AGI 架构探索', author: 'MR Studio', version: '0.9.8', status: 'gray', statusName: '灰度中', installs: 842, rating: 4.3, grayPercent: 5, updatedAt: '2026-11-10', desc: '多 Agent 记忆合并与去重，按主题归档。' },
  { id: 'agi_guard', name: '能力守卫', category: 'AGI 架构探索', author: 'MR Studio', version: '1.0.0', status: 'published', statusName: '已上架', installs: 5623, rating: 4.8, grayPercent: 100, updatedAt: '2026-11-15', desc: '常驻能力校验与静默降级自愈。' },
  { id: 'agi_trace', name: '全链路追踪', category: 'AGI 架构探索', author: 'MR Studio', version: '0.7.1', status: 'draft', statusName: '待发布', installs: 0, rating: 0, grayPercent: 0, updatedAt: '2026-11-15', desc: '结构化调试日志矩阵与终态核对表。' },
]

// ── 版本发布记录：不再内置任何示例发布单 ────────────────
// 真实数据源 = 线上 api/app-version.json（客户端真正读取的那份清单）。
// 管理员在本页点「发布」生成的记录只落在本机 localStorage（静态站没有服务端），
// 刷新不会丢，但换台电脑看不到；真正上线仍靠替换 public/api/app-version.json 后部署。
const RELEASE_LS_KEY = 'dsh_admin_real_v2_releases'

function loadLocalReleases(): ReleaseRecord[] {
  try {
    const raw = localStorage.getItem(RELEASE_LS_KEY)
    if (!raw) return []
    const parsed: unknown = JSON.parse(raw)
    return Array.isArray(parsed) ? (parsed as ReleaseRecord[]) : []
  } catch {
    return []
  }
}

function saveLocalReleases(rows: ReleaseRecord[]): void {
  try {
    localStorage.setItem(RELEASE_LS_KEY, JSON.stringify(rows))
  } catch {
    // 隐私模式 / 配额不足：内存态仍可用
  }
}

interface RawManifest {
  version?: string
  build?: number
  channel?: string
  date?: string
  apkUrl?: string
  md5?: string
  sha256?: string
  size?: number
  force?: boolean
  notes?: string
  changelog?: string[]
}

/** 读线上真实版本清单；读不到返回 null（页面会如实显示「清单不可用」） */
async function fetchLiveManifest(): Promise<RawManifest | null> {
  try {
    const base = new URL(import.meta.env.BASE_URL || '/', window.location.href)
    const url = new URL('api/app-version.json', base).toString()
    const res = await fetch(url + '?t=' + Date.now(), { cache: 'no-store' })
    if (!res.ok) return null
    return (await res.json()) as RawManifest
  } catch {
    return null
  }
}

function manifestToRecord(m: RawManifest): ReleaseRecord {
  return {
    version: String(m.version || ''),
    build: Number(m.build) || 0,
    date: String(m.date || ''),
    channel: String(m.channel || ''),
    status: 'released',
    statusName: '当前线上',
    apkUrl: String(m.apkUrl || ''),
    md5: String(m.md5 || ''),
    sha256: String(m.sha256 || ''),
    size: Number(m.size) || 0,
    force: m.force === true,
    notes: String(m.notes || ''),
    changelog: Array.isArray(m.changelog) ? m.changelog.map(String) : [],
  }
}

function sleep(ms = 200) {
  return new Promise<void>((resolve) => setTimeout(resolve, ms))
}

export const catalogApi = {
  async plugins(): Promise<PluginItem[]> {
    await sleep()
    return plugins.map((p) => ({ ...p }))
  },

  async setPluginStatus(id: string, status: PluginStatus, grayPercent = 0): Promise<boolean> {
    await sleep(120)
    plugins = plugins.map((p) =>
      p.id === id
        ? { ...p, status, statusName: statusName[status], grayPercent: status === 'gray' ? grayPercent : status === 'published' ? 100 : 0 }
        : p,
    )
    return true
  },

  async releases(): Promise<ReleaseRecord[]> {
    await sleep()
    // 第一条永远是线上真实清单，后面是本机点「发布」留下的记录
    const list = loadLocalReleases()
    const live = await fetchLiveManifest()
    if (live && live.version) {
      const rec = manifestToRecord(live)
      const idx = list.findIndex((r) => r.version === rec.version && r.build === rec.build)
      if (idx >= 0) list.splice(idx, 1)
      list.unshift(rec)
    }
    return list.map((r) => ({ ...r }))
  },

  async publishRelease(payload: ReleasePayload): Promise<boolean> {
    await sleep(300)
    const list = loadLocalReleases().map((r) => ({
      ...r,
      status: 'archived' as ReleaseStatus,
      statusName: '已归档',
    }))
    list.unshift({
      ...payload,
      date: new Date().toISOString().slice(0, 10),
      status: 'released',
      statusName: '已发布（本机记录）',
    })
    saveLocalReleases(list)
    return true
  },
}
