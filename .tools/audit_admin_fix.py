# -*- coding: utf-8 -*-
"""实测管理端：同步按钮 + 看板真实图表。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 9977
PROFILE = os.path.join(os.environ['TEMP'], f'admfix-{PORT}')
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
cmd('Page.enable'); cmd('Page.navigate',{'url':'https://mrstudiogame.github.io/dsh-admin/'})
time.sleep(10)
js('''(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()''')
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(10)
# dashboard 图表
print('看板注册总数:', js("[...document.querySelectorAll('.kpi-card')].map(x=>x.innerText).find(t=>t.includes('总注册账号数'))"))
print('图表canvas数:', js("document.querySelectorAll('canvas').length"))
# 用户页同步按钮
js("location.hash='#/users'"); time.sleep(8)
btn = js("[...document.querySelectorAll('button')].findIndex(b=>b.innerText.includes('同步客户端账号'))")
print('同步按钮索引:', btn)
if btn is not None and btn >= 0:
    js(f"[...document.querySelectorAll('button')][{btn}].click()")
    time.sleep(6)
    print('同步后提示:', (js("document.body.innerText") or '')[-400:])
ws.close()
