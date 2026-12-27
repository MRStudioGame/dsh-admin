<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/store/auth'
import WxInbox from './WxInbox.vue'
import { sendCommand, pullUserMessages, pullRedeems, grantAll, pullChats, pullReviews, takedownReview, lastDispatchError } from '@/mock/controlBus'
import { hasGitHubToken, setGitHubToken, getGitHubToken } from '@/mock/ghStore'
const ghToken = ref(getGitHubToken())
const ghTokenReady = computed(() => hasGitHubToken())
function saveGhToken() { setGitHubToken(ghToken.value); ElMessage.success('已保存下发凭证') }
function failTip() { ElMessage.error(`下发失败：${lastDispatchError || '请先在下方填写 GitHub token'}`) }

// v4.0.7：全局控制台 —— 暂停服务 / 封禁 / 客服私信
const auth = useAuthStore()
const pauseOn = ref(false)
const pauseTitle = ref('服务器出现问题请稍后再试')
const pauseBody = ref('正在检修')
const pauseTarget = ref('all')
const pauseUsers = ref<string[]>([])
const allUsers = ref<string[]>([])

const banUser = ref('')
const banReason = ref('')
const banUntil = ref('')
const banPermanent = ref(false)

const messages = ref<Record<string, unknown>[]>([])
const replyUser = ref('')
const replyText = ref('')
const replyDrafts = ref<Record<number, string>>({})
const redeems = ref<Record<string, unknown>[]>([])
const chats = ref<Record<string, unknown>[]>([])
const chatUser = ref('')
const filteredChats = computed(() => chats.value.filter((c) => !chatUser.value || String(c.username || '').includes(chatUser.value)))

async function applyPause() {
  if (pauseOn.value && pauseTarget.value === 'users' && !pauseUsers.value.length) {
    ElMessage.warning('请至少勾选一个用户'); return
  }
  const ok = await sendCommand({
    op: pauseOn.value ? 'pause' : 'unpause',
    target: pauseOn.value ? pauseTarget.value : 'all',
    targets: pauseUsers.value,
    title: pauseTitle.value,
    body: pauseBody.value,
  })
  ElMessage[ok ? 'success' : 'error'](ok ? (pauseOn.value ? '暂停服务已开启' : '暂停服务已关闭') : failTip())
}

async function doBan() {
  if (!banUser.value || !banReason.value.trim() || (!banPermanent.value && !banUntil.value)) {
    ElMessage.warning('请填写用户、封禁原因与解封日期（或勾选永久封禁）'); return
  }
  const ok = await sendCommand({
    op: 'ban', target: banUser.value, reason: banReason.value.trim(),
    until: banPermanent.value ? '永久封禁' : banUntil.value,
  })
  ElMessage[ok ? 'success' : 'error'](ok ? '封禁已生效' : failTip())
}

async function doUnban() {
  if (!banUser.value) { ElMessage.warning('请填写用户名'); return }
  const ok = await sendCommand({ op: 'unban', target: banUser.value })
  ElMessage[ok ? 'success' : 'error'](ok ? '已解封' : failTip())
}

async function refreshMessages() {
  messages.value = await pullUserMessages()
  redeems.value = await pullRedeems()
}

async function refreshChats() {
  chats.value = await pullChats()
  ElMessage.success(`已拉取 ${chats.value.length} 条云端聊天记录`)
}

// v4.7.0：用户评价列表 + 下架
const reviews = ref<Record<string, unknown>[]>([])
async function refreshReviews() {
  reviews.value = await pullReviews()
  ElMessage.success(`已拉取 ${reviews.value.length} 条用户评价`)
}
async function doTakedown(r: Record<string, unknown>) {
  const id = String(r.reviewId || '')
  if (!id) return
  try {
    await ElMessageBox.confirm(`下架 @${r.username || '用户'} 的这条评价？下架后官网将不再显示。`, '确认', { type: 'warning' })
  } catch { return }
  const ok = await takedownReview(id)
  ElMessage[ok ? 'success' : 'error'](ok ? '已下架' : failTip())
}

async function sendReply(toUser: string, text: string,主动 = false) {
  if (!toUser || !text || !text.trim()) { ElMessage.warning('回复内容不能为空'); return }
  const ok = await sendCommand({
    op: 主动 ? 'support_send' : 'support_reply', target: toUser, text: text.trim(),
  })
  ElMessage[ok ? 'success' : 'error'](ok ? '已发送' : '发送失败')
}

async function quickReply() {
  if (!replyUser.value || !replyText.value.trim()) { ElMessage.warning('请填写用户与内容'); return }
  await sendReply(replyUser.value, replyText.value.trim(), true)
  replyText.value = ''
}

async function doGrantAll() {
  const ok = await grantAll(50000, '补贴', 'subsidy-' + Date.now())
  ElMessage[ok ? 'success' : 'error'](ok ? '已下发全员补贴 5 万积分（备注：补贴）' : failTip())
}

// v4.6.9：均衡模型限时免费（未开破甲使用均衡免费）
const freeHours = ref(12)
const freeActive = ref(false)
async function startFree() {
  const h = Number(freeHours.value)
  if (!h || h <= 0 || h > 168) { ElMessage.warning('请输入 1~168 小时'); return }
  try {
    const ok = await sendCommand({ op: 'free_activity', hours: h, action: 'start' })
    if (ok) { freeActive.value = true; ElMessage.success(`已开启均衡免费 ${h} 小时（云端计时，防调时区）`) }
    else failTip()
  } catch { failTip() }
}
async function stopFree() {
  try {
    const ok = await sendCommand({ op: 'free_activity', hours: 0, action: 'stop' })
    if (ok) { freeActive.value = false; ElMessage.success('已关闭均衡免费，恢复按积分计费') }
    else failTip()
  } catch { failTip() }
}

onMounted(refreshMessages)
</script>

<template>
  <div class="page">
    <!-- v5.3：下发凭证配置（ntfy 已拦截浏览器跨域，统一走 GitHub data/commands.json） -->
    <div class="panel-card" style="border-color:#4f8cff">
      <div class="panel-title" style="color:#7fa8ff">下发通道设置 {{ ghTokenReady ? '· 已就绪' : '· 未配置' }}</div>
      <div class="hint">管理端所有操作通过 GitHub 数据面下发到 App。请填写具备 dsh-admin 仓库写权限的 GitHub Token（仅存本机浏览器）。</div>
      <div class="row" style="margin-top:8px;gap:8px;flex-wrap:wrap">
        <el-input v-model="ghToken" type="password" show-password placeholder="github_pat_…" style="max-width:420px" />
        <el-button type="primary" @click="saveGhToken">保存凭证</el-button>
      </div>
    </div>
    <div class="panel-card">
      <div class="panel-title" style="color:#ffd166">用户评价（官网滚动墙数据源）</div>
      <div class="hint">用户在 App 填写的评价会实时同步到官网滚动墙。这里可查看并下架不当评价（不审核、不编辑，只可下架）。</div>
      <div class="row"><el-button type="primary" @click="refreshReviews">拉取评价列表</el-button></div>
      <div v-if="reviews.length" style="margin-top:10px;max-height:320px;overflow:auto">
        <div v-for="(r, i) in reviews" :key="i" style="display:flex;justify-content:space-between;align-items:center;gap:10px;padding:8px 10px;border-bottom:1px solid rgba(180,200,255,.1)">
          <div style="flex:1;min-width:0">
            <div style="font-size:12px;color:#ffd166">★ {{ r.rating }} <span style="color:#7fa8ff">@{{ r.username }}</span></div>
            <div style="font-size:12px;color:#c9d6ff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{{ r.text || '（无文字）' }}</div>
          </div>
          <el-button size="small" type="danger" plain @click="doTakedown(r)">下架</el-button>
        </div>
      </div>
      <div v-else class="hint" style="margin-top:8px">点上方按钮拉取评价</div>
    </div>

    <div class="panel-card">
      <div class="panel-title">全员补贴（真实发放）</div>
      <div class="hint">给所有已注册用户增量发放 5 万积分，备注「补贴」；App 端按补贴ID去重，每人只领一次。</div>
      <div class="row"><el-button type="success" @click="doGrantAll">发放全员补贴 50,000</el-button></div>
    </div>

    <div class="panel-card">
      <div class="panel-title" style="color:#ffd166">均衡模型限时免费（未开破甲免费）</div>
      <div class="hint">开启后，全体用户在活动期内未开破甲使用均衡模型（workbuddy 那几个）完全免费、不花积分；到期后未开破甲按每条 100 积分计费。计时走云端 UTC，用户调手机时区无效。App 下次启动/回前台即生效。</div>
      <div class="row">
        <span style="font-size:13px;color:#c9d6ff">免费时长（小时）：</span>
        <el-input-number v-model="freeHours" :min="1" :max="168" :step="1" style="width:140px" />
        <el-button type="warning" @click="startFree">开启免费</el-button>
        <el-button @click="stopFree">关闭免费</el-button>
      </div>
      <div class="hint" style="margin-top:6px">当前状态：{{ freeActive ? '免费进行中' : '未开启 / 已结束' }}（状态为本机记录，实际以 App 收到的云端指令为准）</div>
    </div>

    <div class="panel-card">
      <div class="panel-title">暂停服务（一键开关）</div>
      <div class="row">
        <el-switch v-model="pauseOn" active-text="开启暂停" inactive-text="正常运行" />
        <el-select v-model="pauseTarget" style="width:150px">
          <el-option label="全体用户" value="all" />
          <el-option label="指定用户" value="users" />
        </el-select>
      </div>
      <div v-if="pauseTarget === 'users'" class="box">
        <el-checkbox-group v-model="pauseUsers">
          <el-checkbox v-for="u in allUsers" :key="u" :value="u">{{ u }}</el-checkbox>
        </el-checkbox-group>
      </div>
      <div class="row"><el-input v-model="pauseTitle" placeholder="公告标题" /></div>
      <div class="row"><el-input v-model="pauseBody" placeholder="公告内容" /></div>
      <div class="row"><el-button type="primary" @click="applyPause">应用</el-button></div>
      <div class="hint">开启后：所有命中用户打开 App / 网页端将全屏显示公告，无法使用任何功能。</div>
    </div>

    <div class="panel-card">
      <div class="panel-title">封禁 / 解封账号</div>
      <div class="row"><el-input v-model="banUser" placeholder="用户名" /></div>
      <div class="row"><el-input v-model="banReason" placeholder="封禁原因（必填）" /></div>
      <div class="row">
        <el-checkbox v-model="banPermanent">永久封禁</el-checkbox>
        <el-date-picker v-if="!banPermanent" v-model="banUntil" type="datetime" placeholder="解封日期" />
      </div>
      <div class="row">
        <el-button type="danger" @click="doBan">封禁</el-button>
        <el-button @click="doUnban">解封</el-button>
      </div>
    </div>

    <div class="panel-card">
      <div class="panel-title">兑换码核销记录（全局一次性）</div>
      <div class="hint">只显示码的哈希，不泄露明文；每条记录含档位、积分、兑换人与时间。</div>
      <div class="row"><el-button @click="refreshMessages">刷新兑换记录</el-button></div>
      <el-table :data="redeems" size="small" border>
        <el-table-column label="码哈希" prop="hash" min-width="180" />
        <el-table-column label="档位" prop="pid" width="120" />
        <el-table-column label="积分" prop="points" width="100" />
        <el-table-column label="兑换人" prop="username" width="140" />
        <el-table-column label="时间" min-width="160">
          <template #default="{ row }">{{ new Date(row.at).toLocaleString() }}</template>
        </el-table-column>
      </el-table>
    </div>

    <div class="panel-card">
      <div class="panel-title">私信（用户列表 · 微信式聊天）</div>
      <div class="hint">从左侧用户列表点开即可私信聊天，支持查看用户发来的图片。</div>
      <WxInbox />
    </div>
    <div class="panel-card">
      <div class="panel-title">云端聊天记录（管理员可查看所有用户对话）</div>
      <div class="row"><el-button @click="refreshChats">刷新云端聊天记录</el-button>
        <el-input v-model="chatUser" placeholder="按用户名筛选" style="width:200px" /></div>
      <div v-for="(c, i) in filteredChats" :key="i" class="box" style="margin-top:8px">
        <div><b>{{ c.username }}</b> · {{ c.title }} · {{ new Date(Number(c.at)).toLocaleString() }}</div>
        <div v-for="(m, j) in (c.messages || [])" :key="j" style="padding:4px 8px;font-size:12px;color:#5b6472">
          <b :style="{color: m.role==='user' ? '#2f54eb' : '#13a8a8'}">{{ m.role==='user' ? '用户' : 'AI' }}：</b>{{ m.text }}
        </div>
      </div>
      <div v-if="!chats.length" style="color:#98a2b3;font-size:12px;margin-top:8px">暂无云端聊天记录，点击刷新拉取</div>
    </div>

  </div>
</template>

<style scoped>
.row{display:flex;gap:10px;align-items:center;margin:10px 0;flex-wrap:wrap}
.box{background:#0f1420;border:1px solid #1f2937;border-radius:10px;padding:12px;margin:10px 0}
.hint{font-size:11px;color:#6b7280;margin-top:10px}
</style>
