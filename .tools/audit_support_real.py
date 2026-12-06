# -*- coding: utf-8 -*-
"""实测管理端客服收发：登录后点刷新，看是否显示用户消息；点回复看ntfy是否收到。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9977
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-cs-{PORT}')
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
time.sleep(9)
js("location.hash='#/control'"); time.sleep(7)
print('control ok:', js("document.body.innerText.includes('客服消息')"))
# 点刷新用户消息
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('刷新用户消息'));if(b)b.click();return b?'clicked':'none'})()")
time.sleep(8)
print('客服消息条数:', js("document.querySelectorAll('.box').length"))
print('页面含测试用户:', js("document.body.innerText.includes('测试用户')"))
print('页面含WiFi问题:', js("document.body.innerText.includes('WiFi')"))
print('按钮:', js("[...document.querySelectorAll('button')].map(b=>b.innerText).filter(Boolean).slice(0,12)"))
ws.close()
