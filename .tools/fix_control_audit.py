import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\.tools\audit_control_final.py"
s = io.open(p, encoding="utf-8").read()
s = s.replace("time.sleep(8)\nprint('url0'", "time.sleep(12)\nprint('url0'")
# 登录后再等，并用 location.hash 直达 control（比点菜单稳）
s = s.replace("""js('''(()=>{const a=[...document.querySelectorAll('a,li')].find(x=>x.innerText.includes('全局控制台')||x.innerText.includes('控制台'));
  if(a)a.click(); return a?a.innerText:'none'})()''')
time.sleep(6)""",
"""js("location.hash='#/control'")
time.sleep(8)""")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("fixed")
