import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\views\dashboard\index.vue"
s = io.open(p, encoding="utf-8").read()
i = s.index("<template>")
j = s.index("\n", i) + 1
# 找到 template 后第一个 <div
k = s.index("<div", j)
nl = s.index("\n", k) + 1
card = '''<div class="panel-card" style="margin-bottom:16px;border-color:#ff69b4">
<div class="panel-title" style="color:#ff69b4">运营快捷操作 · 客服消息 / 一键关服 / 封禁解封 / 全员补贴</div>
<div class="row" style="gap:12px;margin-top:10px;flex-wrap:wrap">
<el-button type="primary" @click="$router.push('/control')">打开运营控制台</el-button>
<el-button @click="$router.push('/users')">管理用户账号</el-button>
<el-button @click="$router.push('/control')">查看客服消息</el-button>
</div>
<div style="font-size:12px;color:#98a2b3;margin-top:8px">以上功能在左侧「运营控制 · 客服/关服/封禁」页面</div>
</div>
'''
s = s[:nl] + card + s[nl:]
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("dashboard quick entry added")
