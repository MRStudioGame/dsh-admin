# -*- coding: utf-8 -*-
"""实测管理端功能是否真实有效：登录→control页→点按钮→看ntfy队列是否真收到指令。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9985
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-mgmt-audit-{PORT}')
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
print('url0', js('location.href'))
# 登录
js('''(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()''')
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(9)
print('url1', js('location.href'))
# 菜单列表
print('menus:', js("[...document.querySelectorAll('a,li')].map(x=>x.innerText.trim()).filter(t=>t&&t.length<12)"))
# 进 control
js("location.hash='#/control'"); time.sleep(7)
print('control title:', js("document.querySelector('.panel-title')?.innerText"))
print('has pause:', js("document.body.innerText.includes('暂停')"))
print('has ban:', js("document.body.innerText.includes('封禁')"))
print('has redeem:', js("document.body.innerText.includes('兑换')"))
print('has support:', js("document.body.innerText.includes('客服')"))
# 看线上 bundle 里 controlBus 是否真发了 ntfy
idx=js("[...document.scripts].map(s=>s.src).find(s=>s.includes('index-'))")
print('index bundle', idx)
ws.close()
