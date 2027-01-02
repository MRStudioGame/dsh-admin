<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { pullChats, pullAccountVersions } from '@/mock/controlBus'

type Msg = { role: string; text: string; at: string; tokens?: number; points?: number; model?: string }
type Session = { sessionId: string; title: string; at: number; msgs: Msg[] }
type User = { name: string; uid: string; sessions: Session[]; lastAt: number }

const users = ref<User[]>([])
const activeUser = ref('')
const activeSession = ref('')
const loading = ref(false)

const curUser = computed(() => users.value.find((u) => u.name === activeUser.value))
const curSession = computed(() => curUser.value?.sessions.find((s) => s.sessionId === activeSession.value))

async function load() {
  loading.value = true
  const [rows, versions] = await Promise.all([pullChats(), pullAccountVersions()])
  const isOldVersion = (v: string): boolean => {
    const m = v.match(/(\d+)\.(\d+)\.(\d+)/)
    if (!m) return false // 版本未知：保留，避免误杀
    const a = [Number(m[1]), Number(m[2]), Number(m[3])]
    const b = [4, 4, 1]
    for (let i = 0; i < 3; i++) { if (a[i] > b[i]) return false; if (a[i] < b[i]) return true }
    return false
  }
  const map = new Map<string, User>()
  for (const r of rows) {
    const name = String(r.username || r.uid || '未知')
    // 明确低于 4.4.1 版本的用户不显示；版本未知时保留
    if (isOldVersion(versions[name] || '')) continue
    if (!map.has(name)) map.set(name, { name, uid: String(r.uid || ''), sessions: [], lastAt: 0 })
    const u = map.get(name)!
    const msgs: Msg[] = Array.isArray(r.messages) ? r.messages as Msg[] : []
    const at = Number(r.at || 0)
    u.sessions.push({ sessionId: String(r.sessionId || `${at}_${u.sessions.length}`), title: String(r.title || '未命名会话'), at, msgs })
    if (at > u.lastAt) u.lastAt = at
  }
  users.value = [...map.values()].sort((a, b) => b.lastAt - a.lastAt)
  if (!activeUser.value && users.value.length) activeUser.value = users.value[0].name
  loading.value = false
  ElMessage.success(`已加载 ${users.value.length} 个用户的聊天记录`)
}
function pickUser(n: string) { activeUser.value = n; activeSession.value = '' }
function pickSession(id: string) { activeSession.value = id }
function openSession(user: string, id: string) {
  activeUser.value = user
  activeSession.value = id
}
function time(s: string | number) { return new Date(s).toLocaleString() }
async function copyMsg(text: string) {
  try { await navigator.clipboard.writeText(text); ElMessage.success('已复制该消息') }
  catch { ElMessage.warning('复制失败，请手动选择') }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="panel-card">
      <div class="panel-title">聊天记录审计（用户 → 会话 → 消息）</div>
      <div class="hint">云端真实数据：点用户看会话，点会话看逐条消息。消息自带发送时间 / token / 积分的才显示，缺的留空不补造。口径：App 低于 v4.4.1 的账号不上报聊天正文，这里不列出（它们计入看板「旧版账号」卡片），所以「用户」数量可能少于账号总数。</div>
      <div class="row"><el-button @click="load" :loading="loading">刷新聊天记录</el-button></div>

      <div class="three-col">
        <!-- 第一级：用户列表 -->
        <div class="col">
          <div class="col-head">用户（{{ users.length }}）</div>
          <div v-for="u in users" :key="u.name" class="item" :class="{ on: u.name === activeUser }" @click="pickUser(u.name)">
            <b>{{ u.name }}</b>
            <span class="sub">{{ u.sessions.length }} 个会话 · {{ u.lastAt ? time(u.lastAt) : '' }}</span>
          </div>
          <div v-if="!users.length" class="empty">暂无用户数据（云端没有任何 v4.4.1 及以上账号上报过会话；更旧的版本不上报正文，计数见看板「旧版账号」）</div>
        </div>

        <!-- 第二级：会话列表 -->
        <div class="col">
          <div class="col-head">会话（{{ curUser?.sessions.length || 0 }}）</div>
          <template v-if="curUser">
            <div v-for="s in curUser.sessions" :key="s.sessionId" class="item" :class="{ on: s.sessionId === activeSession }" @click="pickSession(s.sessionId)">
              <b>{{ s.title }}</b>
              <span class="sub">{{ s.msgs.length }} 条消息 · {{ time(s.at) }}</span>
              <el-button link type="primary" size="small" @click.stop="openSession(curUser.name, s.sessionId)">查看完整对话 →</el-button>
            </div>
          </template>
          <div v-else class="empty">请先选择用户</div>
        </div>

        <!-- 第三级：消息明细 -->
        <div class="col wide">
          <div class="col-head">消息明细</div>
          <template v-if="curSession">
            <div v-for="(m, i) in curSession.msgs" :key="i" class="msg" :class="m.role">
              <div class="msg-head">
                <span class="seq">#{{ i + 1 }}</span>
                <b :style="{ color: m.role === 'user' ? '#2f54eb' : '#13a8a8' }">{{ m.role === 'user' ? '用户' : 'AI' }}</b>
                <span class="time">{{ m.at ? time(m.at) : '' }}</span>
                <span v-if="m.tokens" class="tag">token {{ m.tokens }}</span>
                <span v-if="m.points" class="tag points">积分 {{ m.points }}</span>
                <span v-if="m.model" class="tag model">{{ m.model }}</span>
                <el-button link size="small" @click="copyMsg(m.text)">复制</el-button>
              </div>
              <div class="msg-text full">{{ m.text }}</div>
            </div>
            <div v-if="!curSession.msgs.length" class="no-data">
              <div class="no-data-title">该会话暂无消息内容</div>
              <div class="no-data-sub">云端已收到此会话记录，但上报时未包含聊天正文。</div>
              <div class="no-data-sub">原因：该用户 App 版本较旧，未上报消息正文。</div>
              <div class="no-data-sub">解决：让用户更新到 4.5.7 或更高版本，更新后会自动上报完整上下文。</div>
              <div class="no-data-meta">会话ID：{{ curSession.sessionId }}</div>
              <div class="no-data-meta">上报时间：{{ time(curSession.at) }}</div>
              <el-button size="small" @click="load" style="margin-top:10px">刷新重试</el-button>
            </div>
          </template>
          <div v-else class="empty">请先选择会话</div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.three-col { display: flex; gap: 10px; margin-top: 12px; }
.col { flex: 1; min-width: 0; border: 1px solid #e8ecf4; border-radius: 12px; overflow: hidden; background: #fff; }
.col.wide { flex: 1.6; }
.col-head { padding: 10px 12px; font-weight: 700; background: #fafbfd; border-bottom: 1px solid #eef1f6; font-size: 13px; }
.item { padding: 10px 12px; cursor: pointer; border-bottom: 1px solid #f2f4f8; }
.item:hover { background: #f6f9ff; }
.item.on { background: #eaf0ff; }
.item b { display: block; font-size: 12.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sub { display: block; font-size: 10.5px; color: #98a2b3; margin-top: 3px; }
.empty { padding: 30px 12px; text-align: center; color: #98a2b3; font-size: 12px; }
.msg { padding: 10px 12px; border-bottom: 1px solid #f2f4f8; }
.msg-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 11px; }
.time { color: #98a2b3; }
.tag { background: #f0f2f6; color: #667085; border-radius: 5px; padding: 1px 6px; font-size: 10px; }
.tag.points { background: #fff1e6; color: #d97706; }
.tag.model { background: #eaf0ff; color: #2e5bff; }
.msg-text { margin-top: 5px; font-size: 12px; color: #344054; line-height: 1.6; word-break: break-word; }
.msg-text.full { white-space: pre-wrap; max-height: none; }
.seq { color: #b0b7c3; font-size: 10px; }
.no-data { padding: 20px 14px; text-align: center; }
.no-data-title { font-size: 14px; font-weight: 700; color: #667085; margin-bottom: 10px; }
.no-data-sub { font-size: 12px; color: #98a2b3; line-height: 1.8; }
.no-data-meta { font-size: 11px; color: #b0b7c3; margin-top: 6px; word-break: break-all; }
</style>
