import io, os
R = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin"
# 1) router
p = os.path.join(R, r"src\router\index.ts")
s = io.open(p, encoding="utf-8").read()
anchor = "path: '/settings'"
assert s.count(anchor) >= 1
# 找 settings 路由块前插入
i = s.find(anchor)
line_start = s.rfind('{', 0, i)
s = s[:line_start] + """{
    path: '/control',
    component: () => import('@/views/control/index.vue'),
    meta: { title: '全局控制台', menu: 'control' },
  },
  """ + s[line_start:]
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("router ok")

# 2) layout 菜单 + canMenu
p2 = os.path.join(R, r"src\layout\index.vue")
s2 = io.open(p2, encoding="utf-8").read()
anchor2 = "  { key: 'settings', title: '系统全局配置', icon: Setting, path: '/settings', group: '系统' },"
assert s2.count(anchor2) == 1
s2 = s2.replace(anchor2, "  { key: 'control', title: '全局控制台', icon: Lock, path: '/control', group: '系统' },\n" + anchor2)
if "Lock," not in s2:
    s2 = s2.replace("Upload, Setting,", "Upload, Setting, Lock,")
io.open(p2, "w", encoding="utf-8", newline="\n").write(s2)
print("layout menu ok")

# 3) permission canMenu
p3 = os.path.join(R, r"src\utils\permission.ts")
if os.path.exists(p3):
    s3 = io.open(p3, encoding="utf-8").read()
    print("permission file has control:", 'control' in s3)
