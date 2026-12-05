import io, os
R = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin"
p2 = os.path.join(R, r"src\layout\index.vue")
s2 = io.open(p2, encoding="utf-8").read()
anchor2 = "  { key: 'settings', title: '系统全局配置', icon: Setting, path: '/settings', group: '系统' },"
if s2.count(anchor2) == 1:
    s2 = s2.replace(anchor2, "  { key: 'control', title: '全局控制台', icon: Lock, path: '/control', group: '系统' },\n" + anchor2)
else:
    print('menu anchor not found, current menus:', [l.strip() for l in s2.splitlines() if "key:" in l][:10])
if "Lock," not in s2:
    s2 = s2.replace("Upload, Setting,", "Upload, Setting, Lock,")
io.open(p2, "w", encoding="utf-8", newline="\n").write(s2)
print("layout menu ok")
