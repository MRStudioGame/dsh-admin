<script setup lang="ts">
import { ref, computed, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { pullUserMessages, sendSupportMessage, lastDispatchError } from '@/mock/controlBus'

type Msg = { id: string; from: 'user' | 'admin'; text: string; image?: string; at: number }
type Conv = { user: string; msgs: Msg[]; lastAt: number; unread: number }

const convs = ref<Conv[]>([])
const active = ref('')
const draft = ref('')
const search = ref('')
const listRef = ref<HTMLElement | null>(null)

const activeConv = computed(() => convs.value.find((c) => c.user === active.value))
const filteredConvs = computed(() =>
  convs.value
    .filter((c) => !search.value || c.user.toLowerCase().includes(search.value.toLowerCase()))
    .sort((a, b) => b.lastAt - a.lastAt),
)

function keyOf(u: string) { return `wxconv_${u}` }
// v5.4：App 侧客服文件按 uid 命名（data/support/<uid>.json），
// 所以这里必须记住每个用户名对应的 uid，才能真正把回复送到用户手机上。
function uidKeyOf(u: string) { return `wxuid_${u}` }
function uidOf(u: string): string {
  try { return localStorage.getItem(uidKeyOf(u)) || '' } catch { return '' }
}
function saveUid(u: string, uid: string) {
  if (!u || !uid) return
  try { localStorage.setItem(uidKeyOf(u), uid) } catch { /* ignore */ }
}

function loadLocal(user: string): Msg[] {
  try { return JSON.parse(localStorage.getItem(keyOf(user)) || '[]') as Msg[] } catch { return [] }
}
function saveLocal(user: string, msgs: Msg[]) {
  try { localStorage.setItem(keyOf(user), JSON.stringify(msgs.slice(-200))) } catch { /* ignore */ }
}

async function refresh() {
  const rows = await pullUserMessages()
  const grouped = new Map<string, Msg[]>()
  for (const r of rows) {
    const u = String(r.username || '').trim()
    if (!u) continue
    saveUid(u, String(r.uid || ''))
    const text = String(r.text || '')
    const image = typeof r.imageUrl === 'string' && r.imageUrl
      ? r.imageUrl
      : (typeof r.imageBase64 === 'string' && r.imageBase64 ? r.imageBase64 : undefined)
    // 缺时间字段就是缺，不要用当前时间冒充（否则客户端只上报正文、没带时间的历史消息
    // 会显示成「刚刚发的」）。0 表示未上报，气泡上如实标「未上报时间」。
    const at = Number(r.at || r.createdAt || 0)
    if (!grouped.has(u)) grouped.set(u, [])
    const localIds = new Set(loadLocal(u).map((m) => m.id))
    if (localIds.has(String(r.id || `${u}_${at}_${text}`))) continue
    grouped.get(u)!.push({ id: String(r.id || `${u}_${at}_${text}`), from: 'user', text, image, at })
  }
  const next: Conv[] = []
  for (const [user, incoming] of grouped) {
    const local = loadLocal(user)
    const merged = [...local, ...incoming].sort((a, b) => a.at - b.at)
    saveLocal(user, merged)
    next.push({
      user,
      msgs: merged,
      lastAt: merged.length ? merged[merged.length - 1].at : 0,
      unread: 0,
    })
  }
  // 保留本地已有但云端暂无新消息的会话
  for (const c of convs.value) if (!next.find((x) => x.user === c.user)) next.push(c)
  convs.value = next
  if (!active.value && next.length) active.value = next[0].user
  ElMessage.success(`已同步 ${next.length} 个用户会话`)
}

async function send() {
  const text = draft.value.trim()
  if (!active.value || !text) return
  const msg: Msg = { id: `a_${Date.now()}`, from: 'admin', text, at: Date.now() }
  const c = convs.value.find((x) => x.user === active.value)
  if (!c) return
  c.msgs.push(msg)
  c.lastAt = msg.at
  saveLocal(c.user, c.msgs)
  draft.value = ''
  await scrollBottom()
  const r = await sendSupportMessage({ user: c.user, uid: uidOf(c.user), text })
  if (!r.ok) {
    // v5.4：把通道返回的真实原因原样给管理员，不再只说「下发失败」
    ElMessage.error(
      `发送失败：${r.detail || lastDispatchError || '未配置下发凭证（GitHub Token）'}（本地已记录）`,
    )
  } else {
    ElMessage.success('已发送到该用户 App 的客服会话')
  }
}

function pick(u: string) {
  active.value = u
  const c = convs.value.find((x) => x.user === u)
  if (c) c.unread = 0
  nextTick(scrollBottom)
}
async function scrollBottom() {
  await nextTick()
  if (listRef.value) listRef.value.scrollTop = listRef.value.scrollHeight
}
function time(ms: number) { return new Date(ms).toLocaleString() }

onMounted(() => { refresh(); nextTick(scrollBottom) })
</script>

<template>
  <div class="wx">
    <aside class="wx-list">
      <div class="wx-head">
        <span>消息</span>
        <el-button size="small" @click="refresh">刷新</el-button>
      </div>
      <el-input v-model="search" placeholder="搜索用户" size="small" class="wx-search" />
      <div class="wx-items">
        <div
          v-for="c in filteredConvs"
          :key="c.user"
          class="wx-item"
          :class="{ on: c.user === active }"
          @click="pick(c.user)"
        >
          <div class="avatar">{{ c.user.slice(0, 1).toUpperCase() }}</div>
          <div class="meta">
            <div class="row1">
              <b>{{ c.user }}</b>
              <span class="time">{{ c.lastAt ? time(c.lastAt).slice(5, 16) : '' }}</span>
            </div>
            <div class="preview">{{ c.msgs.length ? c.msgs[c.msgs.length - 1].text : '暂无消息' }}</div>
          </div>
          <span v-if="c.unread" class="badge">{{ c.unread }}</span>
        </div>
        <div v-if="!filteredConvs.length" class="empty">暂无会话，点「刷新」拉取用户消息</div>
      </div>
    </aside>

    <section class="wx-chat">
      <template v-if="activeConv">
        <div class="chat-head">{{ activeConv.user }}</div>
        <div ref="listRef" class="chat-body">
          <div
            v-for="m in activeConv.msgs"
            :key="m.id"
            class="bubble-row"
            :class="m.from"
          >
            <div class="bubble">
              <img v-if="m.image" :src="m.image" class="chat-img" />
              <span v-if="m.text && m.text !== '[图片]'">{{ m.text }}</span>
            </div>
            <div class="bubble-time">{{ m.at ? time(m.at).slice(5, 16) : '未上报时间' }}</div>
          </div>
          <div v-if="!activeConv.msgs.length" class="empty">还没有消息，发送第一条吧</div>
        </div>
        <div class="chat-input">
          <el-input v-model="draft" placeholder="输入私信内容，回车发送" @keyup.enter="send" />
          <el-button type="primary" @click="send">发送</el-button>
        </div>
      </template>
      <template v-else>
        <div class="chat-placeholder">从左侧选择一个用户开始私信</div>
      </template>
    </section>
  </div>
</template>

<style scoped>
/* v5.4：本组件此前用浅色配色，但继承了全局深色主题的近白色字（#e6edf3），
   于是白底 + 白字 → 用户发来的消息「根本看不见」。这里整体改为深色高对比配色，
   并把每一处文字颜色显式写死，不再依赖继承。 */
.wx {
  display: flex; height: 560px; border: 1px solid var(--c-border, #1f2937);
  border-radius: 14px; overflow: hidden; background: var(--c-surface, #111827);
  color: #e6edf3;
}
.wx-list {
  width: 280px; border-right: 1px solid #1f2937; display: flex;
  flex-direction: column; background: #0f1420;
}
.wx-head {
  display: flex; align-items: center; justify-content: space-between;
  padding: 12px 14px; font-weight: 700; font-size: 14px; color: #f3f6fa;
  border-bottom: 1px solid #1f2937;
}
.wx-search { margin: 10px 12px; }
.wx-items { flex: 1; overflow-y: auto; }
.wx-item { display: flex; align-items: center; gap: 10px; padding: 12px 14px; cursor: pointer; position: relative; }
.wx-item:hover { background: #172033; }
.wx-item.on { background: #1c2942; box-shadow: inset 3px 0 0 0 #4f8cff; }
.avatar {
  width: 38px; height: 38px; border-radius: 50%;
  background: linear-gradient(135deg, #ff9ec4, #ff69b4);
  color: #fff; display: grid; place-items: center; font-weight: 700; flex: none;
}
.meta { flex: 1; min-width: 0; }
.row1 { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
.row1 b { font-size: 13.5px; color: #f0f4f8; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.time { font-size: 11px; color: #93a1b1; flex: none; }
.preview {
  font-size: 12px; color: #a9b6c6; overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap; margin-top: 3px;
}
.badge { background: #f04438; color: #fff; font-size: 10px; border-radius: 9px; padding: 1px 6px; }
.empty { padding: 30px 14px; text-align: center; color: #a9b6c6; font-size: 12.5px; }

.wx-chat { flex: 1; display: flex; flex-direction: column; min-width: 0; }
.chat-head {
  padding: 12px 16px; font-weight: 700; font-size: 14px; color: #f3f6fa;
  border-bottom: 1px solid #1f2937;
}
.chat-body {
  flex: 1; overflow-y: auto; padding: 16px; background: #0b1018;
  display: flex; flex-direction: column; gap: 10px;
}
.bubble-row { display: flex; flex-direction: column; align-items: flex-start; }
.bubble-row.admin { align-items: flex-end; }
.bubble {
  max-width: 74%; padding: 10px 13px; border-radius: 12px;
  background: #1b2434; border: 1px solid #263244;
  color: #eef3f8;                      /* 关键：显式深底浅字，杜绝继承到白字 */
  font-size: 13.5px; line-height: 1.65; word-break: break-word; white-space: pre-wrap;
}
.bubble-row.admin .bubble {
  background: #ff69b4; border-color: #ff69b4; color: #ffffff; font-weight: 500;
}
.bubble-time { font-size: 11px; color: #93a1b1; margin-top: 4px; }
.chat-img { max-width: 240px; max-height: 200px; border-radius: 8px; display: block; }
.chat-input { display: flex; gap: 10px; padding: 12px; border-top: 1px solid #1f2937; }
.chat-input :deep(.el-input) { flex: 1; }
.chat-placeholder { margin: auto; color: #a9b6c6; font-size: 13px; }
</style>
