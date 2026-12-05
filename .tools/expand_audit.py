import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\.tools\audit_control_final.py"
s = io.open(p, encoding="utf-8").read()
# 修改：登录后先查 dashboard，再 control，再 users
old = """js("location.hash='#/control'")
time.sleep(8)"""
new = """js("location.hash='#/dashboard'")
time.sleep(6)
print('=== DASHBOARD ===')
print('has Token:', js("document.body.innerText.includes('Token')"))
print('has 余额:', js("document.body.innerText.includes('余额')"))
print('token text:', js("[...document.querySelectorAll('div')].map(d=>d.innerText).find(t=>t&&t.includes('token')&&t.length<60)"))
js("location.hash='#/control'")
time.sleep(8)"""
assert s.count(old) == 1
s = s.replace(old, new)
# 末尾加 users
s = s.replace("print('buttons:', js(\"[...document.querySelectorAll('button')].map(b=>b.innerText).filter(Boolean).slice(0,15)\"))\nws.close()",
"""print('buttons:', js("[...document.querySelectorAll('button')].map(b=>b.innerText).filter(Boolean).slice(0,15)"))
js("location.hash='#/users'")
time.sleep(16)
print('=== USERS ===')
print('rows:', js("document.querySelectorAll('.el-table__body tbody tr').length"))
print('names:', js("[...document.querySelectorAll('.el-table__body tbody tr')].slice(0,3).map(r=>r.innerText.replace(/\\s+/g,' ').slice(0,70))"))
ws.close()""")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("expanded")
