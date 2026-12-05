import io, os
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\.tools\audit_all_pages.py"
s = io.open(p, encoding="utf-8").read()
s = s.replace("time.sleep(3)\nprint('url after login'", "time.sleep(9)\nprint('url after login'")
s = s.replace("""for pg in pages:
    js(f"location.hash='#/{pg}'")
    time.sleep(2.5)
    txt=js("document.body.innerText.slice(0,300)")""",
"""names={'dashboard':'看板','users':'用户账号','devices':'设备绑定','tasks':'任务日志','audit':'审计','plugins':'插件','releases':'版本','settings':'配置','control':'控制台'}
for pg in pages:
    js(f"location.hash='#/{pg}'")
    time.sleep(4)
    txt=js("document.body.innerText.slice(0,300)")""")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("audit timing fixed")
