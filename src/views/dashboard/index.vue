<script setup lang="ts">
import { onMounted, onUnmounted, ref, computed, nextTick } from 'vue'
import { pullUsage, pullDsBalance } from '@/mock/controlBus'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import { startRealtime, subscribe, stopRealtime } from '@/mock'
import { exportChartPng, exportCsv } from '@/utils/export'
import type { AlertItem, DashboardData, OnlineUser } from '@/types'

// ── 时间维度筛选 ──
const timeRange = ref('24h')
const timeRanges = [
  { label: '小时', value: '1h' },
  { label: '日', value: '24h' },
  { label: '周', value: '7d' },
  { label: '月', value: '30d' },
]

const data = ref<DashboardData | null>(null)
const alerts = ref<AlertItem[]>([])
const onlineUsers = ref<OnlineUser[]>([])
const loading = ref(false)

// 图表实例
const onlineChart = ref<echarts.ECharts>()
const registerChart = ref<echarts.ECharts>()
const barChart = ref<echarts.ECharts>()
const pieChart = ref<echarts.ECharts>()
const devicePieChart = ref<echarts.ECharts>()
const funnelChart = ref<echarts.ECharts>()
const gaugeChart = ref<echarts.ECharts>()

// 图表容器（必须用独立的 ref 名：Vue 3 的模板 ref 不支持 "object.prop" 写法，
// 之前 chartEls.online 一直是 undefined，导致 echarts.init 直接抛错、图表全空）
const onlineEl = ref<HTMLElement>()
const registerEl = ref<HTMLElement>()
const barEl = ref<HTMLElement>()
const pieEl = ref<HTMLElement>()
const devicePieEl = ref<HTMLElement>()
const funnelEl = ref<HTMLElement>()
const gaugeEl = ref<HTMLElement>()

const chartEls = {
  online: onlineEl,
  register: registerEl,
  bar: barEl,
  pie: pieEl,
  devicePie: devicePieEl,
  funnel: funnelEl,
  gauge: gaugeEl,
}

// ── 加载看板 ──
async function loadDashboard() {
  loading.value = true
  try {
    data.value = await api.dashboard()
    alerts.value = await api.alerts()
    onlineUsers.value = await api.onlineUsers()
    await nextTick()
    renderCharts()
  } finally {
    loading.value = false
  }
}

// ── 渲染图表 ──
let chartTries = 0

function renderCharts() {
  const d = data.value
  if (!d) return
  // 容器还没挂载（首屏/切页）就稍后重试，避免 echarts.init(undefined) 抛错把整页图表打断
  if (!chartEls.online.value) {
    if (chartTries++ < 20) setTimeout(renderCharts, 150)
    return
  }
  chartTries = 0

  // 在线人数折线
  if (!onlineChart.value) onlineChart.value = echarts.init(chartEls.online.value!)
  onlineChart.value.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 20, top: 30, bottom: 30 },
    xAxis: { type: 'category', data: d.onlineTrend.map((p) => p.time), boundaryGap: false },
    yAxis: { type: 'value', name: '人' },
    series: [
      {
        name: '在线人数',
        type: 'line',
        smooth: true,
        data: d.onlineTrend.map((p) => p.value),
        areaStyle: { opacity: 0.15 },
        itemStyle: { color: '#2f54eb' },
      },
    ],
  })

  // 用户增长趋势
  if (!registerChart.value) registerChart.value = echarts.init(chartEls.register.value!)
  registerChart.value.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 20, top: 30, bottom: 30 },
    xAxis: { type: 'category', data: d.registerTrend.map((p) => p.time), boundaryGap: false },
    yAxis: { type: 'value', name: '人' },
    series: [
      {
        name: '新增注册',
        type: 'line',
        smooth: true,
        data: d.registerTrend.map((p) => p.value),
        areaStyle: { opacity: 0.15 },
        itemStyle: { color: '#13c2c2' },
      },
    ],
  })

  // 日注册/任务量柱状图
  if (!barChart.value) barChart.value = echarts.init(chartEls.bar.value!)
  barChart.value.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['注册量', '任务量'] },
    grid: { left: 50, right: 20, top: 40, bottom: 30 },
    xAxis: { type: 'category', data: d.dailyRegister.map((p) => p.time) },
    yAxis: [
      { type: 'value', name: '注册' },
      { type: 'value', name: '任务' },
    ],
    series: [
      { name: '注册量', type: 'bar', data: d.dailyRegister.map((p) => p.value), itemStyle: { color: '#2f54eb' } },
      { name: '任务量', type: 'bar', yAxisIndex: 1, data: d.dailyTasks.map((p) => p.value), itemStyle: { color: '#13c2c2' } },
    ],
  })

  // 任务类型分布饼图
  if (!pieChart.value) pieChart.value = echarts.init(chartEls.pie.value!)
  pieChart.value.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0 },
    series: [
      {
        type: 'pie',
        radius: ['40%', '65%'],
        data: d.taskTypeDist,
        label: { formatter: '{b}\n{d}%' },
      },
    ],
  })

  // 设备占比饼图
  if (!devicePieChart.value) devicePieChart.value = echarts.init(chartEls.devicePie.value!)
  devicePieChart.value.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0 },
    series: [{ type: 'pie', radius: '60%', data: d.deviceDist }],
  })

  // 转化漏斗
  if (!funnelChart.value) funnelChart.value = echarts.init(chartEls.funnel.value!)
  funnelChart.value.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c}' },
    series: [
      {
        type: 'funnel',
        left: '10%',
        width: '80%',
        sort: 'descending',
        gap: 2,
        label: { formatter: '{b}' },
        data: d.funnel,
        itemStyle: { opacity: 0.9 },
      },
    ],
  })

  // 并发仪表盘
  if (!gaugeChart.value) gaugeChart.value = echarts.init(chartEls.gauge.value!)
  gaugeChart.value.setOption({
    series: [
      {
        type: 'gauge',
        startAngle: 210,
        endAngle: -30,
        min: 0,
        max: 50,
        progress: { show: true, width: 14 },
        axisLine: { lineStyle: { width: 14 } },
        axisTick: { show: false },
        splitLine: { length: 12 },
        pointer: { show: false },
        title: { show: false },
        detail: {
          valueAnimation: true,
          formatter: '{value}',
          fontSize: 28,
          offsetCenter: [0, '0%'],
        },
        data: [{ value: d.concurrency, name: '任务/分' }],
      },
    ],
  })
}

// ── 实时订阅 ──
let unsubs: (() => void)[] = []

async function refreshBalance() {
  dsBalance.value = await pullDsBalance()
}

// ── 当前在线人数（独立刷新）──
const onlineCount = ref(0)
const onlineRefreshing = ref(false)
const onlineUpdatedAt = ref('')
async function refreshOnlineCount() {
  onlineRefreshing.value = true
  try {
    const list = await api.onlineUsers()
    onlineUsers.value = list
    onlineCount.value = list.length
    onlineUpdatedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
  } catch (e) {
    ElMessage.error('在线人数刷新失败')
  } finally {
    onlineRefreshing.value = false
  }
}

onMounted(async () => {
  usage.value = await pullUsage()
  dsBalance.value = await pullDsBalance()
  await refreshOnlineCount()
  await loadDashboard()
  // 启动模拟推送（真实后端时由 WebSocket 客户端替代）
  startRealtime()
  unsubs.push(
    subscribe('kpi', (d) => {
      data.value = d as DashboardData
      renderCharts()
    }),
    subscribe('alert', (a) => {
      alerts.value = a as AlertItem[]
    }),
    subscribe('online', (o) => {
      // v4.1.0：实时快照也要同步大数字，否则清单变了、人数不跟着变，看起来就是假的
      onlineUsers.value = o as OnlineUser[]
      onlineCount.value = (o as OnlineUser[]).length
      onlineUpdatedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
    }),
  )
})

onUnmounted(() => {
  unsubs.forEach((u) => u())
  stopRealtime()
  ;[
    onlineChart, registerChart, barChart, pieChart, devicePieChart, funnelChart, gaugeChart,
  ].forEach((c) => c.value?.dispose())
  window.removeEventListener('resize', onResize)
})

function onResize() {
  ;[
    onlineChart, registerChart, barChart, pieChart, devicePieChart, funnelChart, gaugeChart,
  ].forEach((c) => c.value?.resize())
}
window.addEventListener('resize', onResize)

// ── 告警操作 ──
async function markRead(a: AlertItem) {
  if (a.read) return
  await api.markAlertRead(a.id)
  a.read = true
}

// ── 在线用户强制下线 ──
async function kickUser(u: OnlineUser) {
  await api.forceLogout(u.sessionId)
  ElMessage.success(`已在管理端隐藏 ${u.username} 的会话（未下发客户端）`)
  onlineUsers.value = await api.onlineUsers()
}

// ── 导出 ──
function exportPng(chart: echarts.ECharts | undefined, name: string) {
  if (chart) exportChartPng(chart, name)
}

function exportKpiCsv() {
  const d = data.value
  if (!d) return
  exportCsv(
    ['指标', '数值', '环比(%)'],
    d.kpis.map((k) => [k.label, k.value, k.trend]),
    'dashboard-kpi',
  )
}

// ── 趋势箭头 ──
function trendClass(t: number) {
  return t >= 0 ? 'up' : 'down'
}
const usageOpen = ref(false)
const dsBalance = ref<Record<string, unknown> | null>(null)
const usage = ref<Record<string, unknown>[]>([])
const totalTokens = computed(() => usage.value.reduce((n, u) => n + Number(u.tokens || 0), 0))
// v4.4.5：当日消耗（免费模型）
const todayTokens = computed(() => {
  const today = new Date().toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' })
  return usage.value.reduce((n, u) => {
    const d = new Date(Number(u.at)).toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' })
    return d === today ? n + Number(u.tokens || 0) : n
  }, 0)
})
const usageByDay = computed(() => {
  const m = new Map<string, number>()
  for (const u of usage.value) {
    const d = new Date(Number(u.at)).toLocaleDateString('zh-CN', { month: 'numeric', day: 'numeric' })
    m.set(d, (m.get(d) || 0) + Number(u.tokens || 0))
  }
  return [...m.entries()].sort((a, b) => b[0].localeCompare(a[0]))
})
</script>

<template>
  <div class="page dashboard">
<div class="panel-card" style="margin-bottom:16px;border-color:#ff69b4">
<div class="panel-title" style="color:#ff69b4">运营快捷操作 · 客服消息 / 一键关服 / 封禁解封 / 全员补贴</div>
<div class="row" style="gap:12px;margin-top:10px;flex-wrap:wrap">
<el-button type="primary" @click="$router.push('/control')">打开运营控制台</el-button>
<el-button @click="$router.push('/users')">管理用户账号</el-button>
<el-button @click="$router.push('/control')">查看客服消息</el-button>
</div>
<div style="font-size:12px;color:#98a2b3;margin-top:8px">以上功能在左侧「运营控制 · 客服/关服/封禁」页面</div>
</div>
    <!-- v4.1.0：当前在线人数（只按真实 lastSeenAt 算，不再读本地 devices.online） -->
    <div class="panel-card" style="margin-bottom:16px;border-color:#16a34a">
      <div class="panel-title" style="display:flex;align-items:center;gap:12px">
        <span>当前在线人数（最近 5 分钟有上报）</span>
        <el-button size="small" type="success" :loading="onlineRefreshing" @click="refreshOnlineCount">刷新</el-button>
      </div>
      <div style="display:flex;align-items:baseline;gap:14px;margin-top:6px;flex-wrap:wrap">
        <div style="font-size:40px;font-weight:800;color:#16a34a;line-height:1">{{ onlineCount }}</div>
        <div style="font-size:13px;color:#98a2b3">人在线</div>
        <span style="width:9px;height:9px;border-radius:50%;background:#16a34a;box-shadow:0 0 8px #16a34a;animation:pulseDot 1.4s infinite"></span>
        <div style="font-size:12px;color:#6b7280">{{ onlineUpdatedAt ? '更新于 '+onlineUpdatedAt : '' }}</div>
      </div>
      <div v-if="onlineUsers.length" style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">
        <el-tag v-for="u in onlineUsers.slice(0,12)" :key="u.sessionId" size="small" type="success">{{ u.username || u.deviceId || '未知账号' }}</el-tag>
        <span v-if="onlineUsers.length>12" style="font-size:12px;color:#98a2b3">…等 {{ onlineUsers.length }} 人</span>
      </div>
      <div v-else style="font-size:12px;color:#98a2b3;margin-top:8px">最近 5 分钟没有任何客户端上报（静态站没有服务端会话，没上报就是 0，不做补数）</div>
      <div style="font-size:11.5px;color:#98a2b3;margin-top:6px">数据来源：App 心跳写入 data 分支 data/users/*.json 的 lastSeenAt；每 90 秒重拉一次，超过 5 分钟无上报即退回离线。</div>
    </div>
    <div class="panel-card" style="margin-bottom:16px;cursor:pointer" @click="usageOpen=!usageOpen">
      <div class="panel-title">免费模型 Token 消耗 · 点击查看缓存内每日明细</div>
      <div style="display:flex;gap:24px;flex-wrap:wrap;margin-top:6px">
        <div><div style="font-size:12px;color:#98a2b3">当日消耗</div><div style="font-size:24px;font-weight:700;color:#ff69b4">{{ todayTokens.toLocaleString() }} token</div></div>
        <div><div style="font-size:12px;color:#98a2b3">缓存内累计（不是全部历史）</div><div style="font-size:24px;font-weight:700;color:#4f8cff">{{ totalTokens.toLocaleString() }} token</div></div>
      </div>
      <div style="font-size:11.5px;color:#98a2b3;margin-top:6px">数据来源：App 上报到 ntfy 主题 dshusage 的消耗记录。公共实例只保留约 12 小时、过期即清，所以这里统计的是「缓存窗口内的累计」，不是开服以来的总消耗。</div>
      <div v-if="usageOpen" style="margin-top:12px">
        <div v-for="(v,k) in usageByDay" :key="k" style="padding:4px 0;font-size:13px">{{ k }} 消耗 {{ Number(v).toLocaleString() }} token</div>
      </div>
    </div>
    <div class="panel-card" style="margin-bottom:16px">
      <div class="panel-title" style="display:flex;align-items:center;gap:12px">
        <span>API概览</span>
        <el-button size="small" @click="refreshBalance">刷新额度</el-button>
      </div>
      <div v-if="dsBalance && dsBalance.items" class="row" style="gap:16px">
        <div v-for="it in dsBalance.items" :key="it.key" style="padding:8px 14px;border-radius:8px;background:#0f1420">
          <div style="font-size:12px;color:#93a1b1">{{ it.key }}</div>
          <div :style="{fontSize:'18px',fontWeight:700,color: it.available ? '#16a34a' : '#dc2626'}">
            ¥{{ it.total }} <span style="font-size:11px">{{ it.available ? '可用' : '欠费' }}</span>
          </div>
          <div style="font-size:11px;color:#6b7280">充值 ¥{{ it.topped }} · 赠送 ¥{{ it.granted }}</div>
        </div>
      </div>
      <div v-else style="font-size:12px;color:#93a1b1">API概览数据暂未同步（后台定时上报）。</div>
    </div>
    <!-- 时间维度筛选 -->
    <div class="toolbar">
      <el-radio-group v-model="timeRange" size="small">
        <el-radio-button v-for="r in timeRanges" :key="r.value" :value="r.value">{{ r.label }}</el-radio-button>
      </el-radio-group>
      <div class="spacer" />
      <el-button size="small" @click="exportKpiCsv">导出 KPI</el-button>
      <el-button size="small" type="primary" :loading="loading" @click="loadDashboard">刷新</el-button>
    </div>

    <!-- KPI 指标卡片集群 -->
    <div v-if="data" class="kpi-grid">
      <div v-for="k in data.kpis" :key="k.key" class="kpi-card">
        <div class="kpi-label">{{ k.label }}</div>
        <div class="kpi-value">{{ k.value.toLocaleString() }}<span v-if="k.unit" class="kpi-unit">{{ k.unit }}</span></div>
        <div class="kpi-trend">
          <!-- trend=0 时不能画成向上的箭头，那等于宣称「在涨」；直接显示「持平」 -->
          <span v-if="k.trend === 0" class="trend-tag flat">— 持平</span>
          <span v-else :class="['trend-tag', trendClass(k.trend)]">
            {{ k.trend > 0 ? '↑' : '↓' }} {{ Math.abs(k.trend) }}%
          </span>
          <span class="trend-label">{{ k.trendLabel }}</span>
        </div>
      </div>
    </div>
    <div v-if="data" style="font-size:11.5px;color:#98a2b3;margin:-6px 0 16px">
      口径：账号/在线 4 张卡来自 data 分支 data/users/*.json（在线=lastSeenAt 落在最近 5 分钟内，0 就是 0）；任务 4 张卡只统计管理端本地任务表，客户端还没有任务上报通道，本地没有记录时就是 0，不代表没人跑过任务。所有卡的环比暂时不可算（没有历史快照），所以统一显示「持平 / 当前」而不是编一个百分比。
    </div>

    <!-- 图表组件集 -->
    <div class="chart-grid">
      <div class="panel-card">
        <div class="panel-head">
          <span class="panel-title">在线人数趋势</span>
          <el-button link size="small" @click="exportPng(onlineChart, 'online-trend')">导出PNG</el-button>
        </div>
        <div ref="onlineEl" class="chart-box" />
      </div>
      <div class="panel-card">
        <div class="panel-head">
          <span class="panel-title">用户增长趋势</span>
          <el-button link size="small" @click="exportPng(registerChart, 'register-trend')">导出PNG</el-button>
        </div>
        <div ref="registerEl" class="chart-box" />
      </div>
      <div class="panel-card span-2">
        <div class="panel-head">
          <span class="panel-title">日注册量 / 任务量</span>
          <el-button link size="small" @click="exportPng(barChart, 'daily-stats')">导出PNG</el-button>
        </div>
        <div ref="barEl" class="chart-box" />
      </div>
      <div class="panel-card">
        <div class="panel-head">
          <span class="panel-title">任务类型分布</span>
          <el-button link size="small" @click="exportPng(pieChart, 'task-type')">导出PNG</el-button>
        </div>
        <div ref="pieEl" class="chart-box" />
      </div>
      <div class="panel-card">
        <div class="panel-head">
          <span class="panel-title">设备占比</span>
          <el-button link size="small" @click="exportPng(devicePieChart, 'device-dist')">导出PNG</el-button>
        </div>
        <div ref="devicePieEl" class="chart-box" />
      </div>
      <div class="panel-card">
        <div class="panel-head">
          <span class="panel-title">注册-登录-发起任务 转化漏斗</span>
          <el-button link size="small" @click="exportPng(funnelChart, 'funnel')">导出PNG</el-button>
        </div>
        <div ref="funnelEl" class="chart-box" />
      </div>
      <div class="panel-card">
        <div class="panel-head">
          <span class="panel-title">实时任务并发速率</span>
          <el-button link size="small" @click="exportPng(gaugeChart, 'concurrency')">导出PNG</el-button>
        </div>
        <div ref="gaugeEl" class="chart-box" />
      </div>
    </div>

    <!-- 告警流 + 在线清单 -->
    <div class="bottom-grid">
      <!-- 实时告警滚动流 -->
      <div class="panel-card">
        <div class="panel-title">实时告警</div>
        <el-scrollbar height="320px">
          <div v-for="a in alerts" :key="a.id" class="alert-item" :class="{ unread: !a.read }" @click="markRead(a)">
            <el-tag :type="a.level === 'critical' ? 'danger' : a.level === 'warning' ? 'warning' : 'info'" size="small">
              {{ a.levelName }}
            </el-tag>
            <span class="alert-title">{{ a.title }}</span>
            <span class="alert-detail">{{ a.detail }}</span>
            <span class="alert-time">{{ a.time }}</span>
          </div>
          <el-empty v-if="!alerts.length" description="暂无告警" :image-size="60" />
        </el-scrollbar>
      </div>

      <!-- 在线用户实时清单 -->
      <div class="panel-card">
        <div class="panel-title">在线用户实时清单</div>
        <el-table :data="onlineUsers" size="small" height="320">
          <el-table-column prop="username" label="账号" width="110" />
          <el-table-column label="设备ID" width="140">
            <template #default="{ row }">{{ row.deviceId || '未上报' }}</template>
          </el-table-column>
          <el-table-column prop="deviceShort" label="机型" width="110" />
          <el-table-column prop="loginAt" label="最近心跳" width="150" />
          <el-table-column prop="clientVersion" label="版本" width="80" />
          <el-table-column prop="ipRegion" label="IP 属地" width="110" />
          <el-table-column label="操作" width="90">
            <template #default="{ row }">
              <el-button v-perm="'online:kick'" link type="danger" size="small" @click="kickUser(row)">强制下线</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>

<style scoped>
@keyframes pulseDot{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.45;transform:scale(.8)}}
.dashboard {
  padding: 16px;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-bottom: 14px;
}

.kpi-card {
  background: var(--c-surface);
  border: 1px solid var(--c-border);
  border-radius: var(--radius);
  padding: 16px;
  box-shadow: var(--shadow-card);
}

.kpi-label {
  font-size: 13px;
  color: var(--c-text-2);
}

.kpi-value {
  font-size: 26px;
  font-weight: 700;
  margin: 6px 0;
  color: var(--c-text);
}

.kpi-unit {
  font-size: 13px;
  font-weight: 400;
  color: var(--c-text-3);
  margin-left: 4px;
}

.kpi-trend {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.trend-tag {
  padding: 1px 6px;
  border-radius: 4px;
  font-weight: 600;
}

.trend-tag.up {
  color: #d4380d;
  background: #fff1f0;
}

.trend-tag.down {
  color: #389e0d;
  background: #f6ffed;
}

.trend-tag.flat {
  color: #6b7280;
  background: #f3f4f6;
}

.trend-label {
  color: var(--c-text-3);
}

.chart-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
  margin-bottom: 14px;
}

.span-2 {
  grid-column: span 2;
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}

.chart-box {
  height: 260px;
}

.bottom-grid {
  display: grid;
  grid-template-columns: 1fr 1.4fr;
  gap: 14px;
}

.alert-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 6px;
  border-bottom: 1px solid var(--c-border);
  cursor: pointer;
  font-size: 13px;
}

.alert-item.unread {
  background: #f0f5ff;
}

.alert-title {
  font-weight: 600;
  flex-shrink: 0;
}

.alert-detail {
  color: var(--c-text-2);
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.alert-time {
  color: var(--c-text-3);
  font-size: 12px;
  flex-shrink: 0;
}

@media (max-width: 1200px) {
  .kpi-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .bottom-grid {
    grid-template-columns: 1fr;
  }
}

/* 手机端：全部单列，图表压矮，卡片内边距收紧 */
@media (max-width: 820px), (pointer: coarse) and (max-width: 1000px) {
  .dashboard {
    padding: 10px;
  }

  .kpi-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-bottom: 10px;
  }

  .chart-grid {
    grid-template-columns: minmax(0, 1fr);
    gap: 10px;
    margin-bottom: 10px;
  }

  .bottom-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .span-2 {
    grid-column: span 1;
  }

  .kpi-card,
  .panel-card {
    padding: 12px;
  }

  .kpi-value {
    font-size: 22px;
  }

  .chart-box {
    height: 210px;
  }

  .alert-item {
    flex-wrap: wrap;
    gap: 6px;
    line-height: 1.4;
  }

  .alert-detail {
    flex-basis: 100%;
    white-space: normal;
  }
}
</style>

