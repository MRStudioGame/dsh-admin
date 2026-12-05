# -*- coding: utf-8 -*-
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9950
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-audit2-{PORT}')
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
time.sleep(8)
js('''(()=>{const i=document.querySelector('input[type=password]');const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()''')
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(9)
# control 页
js("location.hash='#/control'"); time.sleep(5)
print('=== CONTROL 页文字 ===')
print(js("document.querySelector('.page')?.innerText.slice(0,900)"))
print('control has 暂停:', js("document.body.innerText.includes('暂停')"))
print('control has 封禁:', js("document.body.innerText.includes('封禁')"))
print('control has 兑换:', js("document.body.innerText.includes('兑换')"))
print('control has 客服:', js("document.body.innerText.includes('客服')"))
print('control buttons:', js("[...document.querySelectorAll('button')].map(b=>b.innerText).filter(Boolean).slice(0,20)"))
# users 页等久
js("location.hash='#/users'"); time.sleep(15)
print('=== USERS rows ===', js("document.querySelectorAll('.el-table__body tbody tr').length"))
print(js("[...document.querySelectorAll('.el-table__body tbody tr')].slice(0,3).map(r=>r.innerText.replace(/\\s+/g,' ').slice(0,80))"))
ws.close()
