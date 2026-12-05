# -*- coding: utf-8 -*-
"""基于已验证的 verify_admin_cdp2.py 登录序列，验收 control 页。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9960
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-ctl-{PORT}')
subprocess.Popen([EDGE, f'--remote-debugging-port={PORT}', f'--user-data-dir={PROFILE}',
  '--headless=new','--no-sandbox','--disable-gpu'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(4)
tabs=json.loads(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json').read())
ws=WS([t for t in tabs if t.get('type')=='page'][0]['webSocketDebuggerUrl'])
seq=[0]
def cmd(m,p=None):
    seq[0]+=1; ws.send(json.dumps({'id':seq[0],'method':m,'params':p or {}}))
    while True:
        r=json.loads(ws.recv())
        if r.get('id')==seq[0]: return r.get('result',{})
def js(e):
    r=cmd('Runtime.evaluate',{'expression':e,'returnByValue':True,'awaitPromise':True})
    return r.get('result',{}).get('value')
cmd('Page.enable'); cmd('Page.navigate',{'url':'https://mrstudiogame.github.io/dsh-admin/'})
time.sleep(12)
print('url0', js('location.href'))
if js('!!document.querySelector("input[type=password]")'):
    js('''(()=>{const i=document.querySelector('input[type=password]');
      const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
      s.call(i,'201301'); i.dispatchEvent(new Event('input',{bubbles:true})); return i.value})()''')
    time.sleep(1)
    js('''(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));
      if(b)b.click(); return b?b.innerText:'none'})()''')
    time.sleep(8)
print('url1', js('location.href'))
# 点击控制台菜单（用 innerText 匹配）
js("location.hash='#/dashboard'")
time.sleep(6)
print('=== DASHBOARD ===')
print('has Token:', js("document.body.innerText.includes('Token')"))
print('has 余额:', js("document.body.innerText.includes('余额')"))
print('token text:', js("[...document.querySelectorAll('div')].map(d=>d.innerText).find(t=>t&&t.includes('token')&&t.length<60)"))
js("location.hash='#/control'")
time.sleep(8)
print('url2', js('location.href'))
print('has 暂停服务:', js("document.body.innerText.includes('暂停')"))
print('has 封禁:', js("document.body.innerText.includes('封禁')"))
print('has 兑换码核销:', js("document.body.innerText.includes('兑换码核销')"))
print('has 客服消息:', js("document.body.innerText.includes('客服消息')"))
print('has token看板:', js("document.body.innerText.includes('Token')"))
print('buttons:', js("[...document.querySelectorAll('button')].map(b=>b.innerText).filter(Boolean).slice(0,15)"))
js("location.hash='#/users'")
time.sleep(16)
print('=== USERS ===')
print('rows:', js("document.querySelectorAll('.el-table__body tbody tr').length"))
print('names:', js("[...document.querySelectorAll('.el-table__body tbody tr')].slice(0,3).map(r=>r.innerText.replace(/\s+/g,' ').slice(0,70))"))
ws.close()
