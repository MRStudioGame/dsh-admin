# -*- coding: utf-8 -*-
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 9974
PROFILE = os.path.join(os.environ['TEMP'], f'admdbg-{PORT}')
subprocess.Popen([EDGE, f'--remote-debugging-port={PORT}', f'--user-data-dir={PROFILE}',
  '--headless=new','--no-sandbox','--disable-gpu'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(5)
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
cmd('Page.enable'); cmd('Page.navigate',{'url':'http://127.0.0.1:8902/'})
time.sleep(10)
js('''(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()''')
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(10)
js("location.hash='#/chatlog'"); time.sleep(10)
# 点第一个用户和第一个会话
js("document.querySelector('.three-col .col:first-child .item')?.click()"); time.sleep(1)
js("document.querySelector('.three-col .col:nth-child(2) .item')?.click()"); time.sleep(2)
print('第三列HTML前800:', (js("document.querySelector('.three-col .col.wide')?.innerText") or '')[:800])
print('msg数:', js("document.querySelectorAll('.msg').length"))
print('seq数:', js("document.querySelectorAll('.seq').length"))
print('按钮文字:', js("[...document.querySelectorAll('.col.wide button')].map(b=>b.innerText).slice(0,10)"))
ws.close()
