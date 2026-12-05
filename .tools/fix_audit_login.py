import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\.tools\audit_all_pages.py"
s = io.open(p, encoding="utf-8").read()
old = """js("(()=>{const ins=document.querySelectorAll('input');if(ins[0]){ins[0].value='201301';ins[0].dispatchEvent(new Event('input',{bubbles:true}))}})()")
js("document.querySelectorAll('button').forEach(b=>{if(b.innerText.includes('登录')||b.type==='submit')b.click()})")"""
new = """js('''(()=>{const i=document.querySelector('input[type=password]');
const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
s.call(i,'201301'); i.dispatchEvent(new Event('input',{bubbles:true})); return i.value})()''')
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登')||x.type==='submit');if(b)b.click();return b?b.innerText:'none'})()")"""
assert s.count(old) == 1
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("login fixed")
