import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\.tools\mobile_verify2.py"
s = io.open(p, encoding="utf-8").read()
s = s.replace("""js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(12)
print('DEVICE:', js("document.documentElement.dataset.device"))""",
"""js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(12)
# 登录后重新设置设备指标并 reload（真机不会丢失，这里补 CDP 的 emulation）
cmd('Emulation.setDeviceMetricsOverride', {'width':WIDTH,'height':844,'deviceScaleFactor':2,'mobile':True})
cmd('Page.reload', {'ignoreCache':True})
time.sleep(14)
print('DEVICE:', js("document.documentElement.dataset.device"))""")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("verify script fixed")
