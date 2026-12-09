<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/store/auth'
import { sendCommand, pullUserMessages, pullRedeems, grantAll, pullChats } from '@/mock/controlBus'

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
  ElMessage[ok ? 'success' : 'error'](ok ? (pauseOn.value ? '暂停服务已开启' : '暂停服务已关闭') : '下发失败')
}

async function doBan() {
  if (!banUser.value || !banReason.value.trim() || (!banPermanent.value && !banUntil.value)) {
    ElMessage.warning('请填写用户、封禁原因与解封日期（或勾选永久封禁）'); return
  }
  const ok = await sendCommand({
    op: 'ban', target: banUser.value, reason: banReason.value.trim(),
    until: banPermanent.value ? '永久封禁' : banUntil.value,
  })
  ElMessage[ok ? 'success' : 'error'](ok ? '封禁已生效' : '下发失败')
}

async function doUnban() {
  if (!banUser.value) { ElMessage.warning('请填写用户名'); return }
  const ok = await sendCommand({ op: 'unban', target: banUser.value })
  ElMessage[ok ? 'success' : 'error'](ok ? '已解封' : '下发失败')
}

async function refreshMessages() {
  messages.value = await pullUserMessages()
  redeems.value = await pullRedeems()
}

async function refreshChats() {
  chats.value = await pullChats()
  ElMessage.success(`已拉取 ${chats.value.length} 条云端聊天记录`)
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
  ElMessage[ok ? 'success' : 'error'](ok ? '已下发全员补贴 5 万积分（备注：补贴）' : '下发失败')
}

onMounted(refreshMessages)
</script>

<template>
  <div class="page">
    <div class="panel-card">
      <div class="panel-title">全员补贴（真实发放）</div>
      <div class="hint">给所有已注册用户增量发放 5 万积分，备注「补贴」；App 端按补贴ID去重，每人只领一次。</div>
      <div class="row"><el-button type="success" @click="doGrantAll">发放全员补贴 50,000</el-button></div>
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
      <div class="panel-title">客服消息</div>
      <div class="row"><el-button @click="refreshMessages">刷新用户消息</el-button></div>
      <div v-for="(m, i) in messages" :key="i" class="box">
        <div><b>{{ m.username }}</b>：{{ m.text }}</div>
        <div class="row">
          <el-input :model-value="replyDrafts[i] || ''" @update:model-value="replyDrafts[i] = $event" placeholder="回复内容" />
          <el-button type="primary" @click="sendReply(String(m.username), replyDrafts[i] || ''); replyDrafts[i] = ''">回复</el-button>
        </div>
      </div>
      <div class="panel-title" style="margin-top:16px">主动私信</div>
      <div class="row"><el-input v-model="replyUser" placeholder="用户名" /></div>
      <div class="row"><el-input v-model="replyText" placeholder="私信内容" /></div>
      <div class="row"><el-button type="primary" @click="quickReply">发送私信</el-button></div>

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
