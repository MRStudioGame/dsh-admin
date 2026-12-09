import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\views\control\index.vue"
s = io.open(p, encoding="utf-8").read()
# 1) import
s = s.replace("import { sendCommand, pullUserMessages, pullRedeems, grantAll } from '@/mock/controlBus'",
              "import { sendCommand, pullUserMessages, pullRedeems, grantAll, pullChats } from '@/mock/controlBus'")
# 2) state
s = s.replace("const redeems = ref<Record<string, unknown>[]>([])",
              "const redeems = ref<Record<string, unknown>[]>([])\nconst chats = ref<Record<string, unknown>[]>([])\nconst chatUser = ref('')")
# 3) function
s = s.replace("""async function refreshMessages() {
  messages.value = await pullUserMessages()
  redeems.value = await pullRedeems()
}""", """async function refreshMessages() {
  messages.value = await pullUserMessages()
  redeems.value = await pullRedeems()
}

async function refreshChats() {
  chats.value = await pullChats()
  ElMessage.success(`已拉取 ${chats.value.length} 条云端聊天记录`)
}""")
# 4) 模板：在最后一个 panel-card 后加聊天面板
idx = s.rfind("    </div>")  # 最后的结束 div 前
panel = '''
    <div class="panel-card">
      <div class="panel-title">云端聊天记录（管理员可查看所有用户对话）</div>
      <div class="row"><el-button @click="refreshChats">刷新云端聊天记录</el-button>
        <el-input v-model="chatUser" placeholder="按用户名筛选" style="width:200px" /></div>
      <div v-for="(c, i) in chats.filter((x:any) => !chatUser || String(x.username||'').includes(chatUser))" :key="i" class="box" style="margin-top:8px">
        <div><b>{{ c.username }}</b> · {{ c.title }} · {{ new Date(Number(c.at)).toLocaleString() }}</div>
        <div v-for="(m, j) in (c.messages || [])" :key="j" style="padding:4px 8px;font-size:12px;color:#5b6472">
          <b :style="{color: m.role==='user' ? '#2f54eb' : '#13a8a8'}">{{ m.role==='user' ? '用户' : 'AI' }}：</b>{{ m.text }}
        </div>
      </div>
      <div v-if="!chats.length" style="color:#98a2b3;font-size:12px;margin-top:8px">暂无云端聊天记录，点击刷新拉取</div>
    </div>
'''
s = s[:idx] + panel + s[idx:]
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("admin chat panel added")
