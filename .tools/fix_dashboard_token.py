import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\views\dashboard\index.vue"
s = io.open(p, encoding="utf-8").read()
# 1) 修 onMounted 冲突：把 usage 拉取合并进原 onMounted
s = s.replace("onMounted(async () => { usage.value = await pullUsage(); loadDashboard(); }) || onMounted(async () => {\n  await loadDashboard()",
              "onMounted(async () => {\n  usage.value = await pullUsage()\n  await loadDashboard()")
# 2) 模板加卡片
anchor = '  <div class="page dashboard">'
card = '''  <div class="page dashboard">
    <div class="panel-card" style="margin-bottom:16px;cursor:pointer" @click="usageOpen=!usageOpen">
      <div class="panel-title">均衡模型 Token 总消耗 · 点击查看每日明细</div>
      <div style="font-size:26px;font-weight:700;color:#4f8cff">{{ totalTokens.toLocaleString() }} token</div>
      <div v-if="usageOpen" style="margin-top:12px">
        <div v-for="(v,k) in usageByDay" :key="k" style="padding:4px 0;font-size:13px">{{ k }} 消耗 {{ Number(v).toLocaleString() }} token</div>
      </div>
    </div>
    <div class="panel-card" style="margin-bottom:16px">
      <div class="panel-title">内置 DS API 余额</div>
      <div style="font-size:12px;color:#93a1b1">两路内置 Key 自动轮换，余额以 DeepSeek 官网控制台为准。</div>
    </div>'''
assert s.count(anchor) == 1
s = s.replace(anchor, card)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("dashboard fixed")
