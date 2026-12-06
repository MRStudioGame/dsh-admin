# -*- coding: utf-8 -*-
"""实测管理端「刷新额度」按钮：点击后余额直接刷新。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9994
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-refbal-{PORT}')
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
time.sleep(10)
js('''(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()''')
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(10)
print('刷新按钮存在:', js("[...document.querySelectorAll('button')].some(b=>b.innerText.includes('刷新额度'))"))
print('点击前余额:', js("[...document.querySelectorAll('div')].map(d=>d.innerText).find(t=>t&&t.includes('¥')&&t.length<60)"))
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('刷新额度'));if(b)b.click()})()")
time.sleep(8)
print('点击后余额:', js("[...document.querySelectorAll('div')].map(d=>d.innerText).find(t=>t&&t.includes('¥')&&t.length<60)"))
ws.close()
