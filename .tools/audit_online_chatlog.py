# -*- coding: utf-8 -*-
"""实测线上 chatlog：点用户->点会话->第三列显示什么。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 9976
PROFILE = os.path.join(os.environ['TEMP'], f'online-chatlog-{PORT}')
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
time.sleep(12)
js('''(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()''')
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(12)
js("location.hash='#/chatlog'"); time.sleep(12)
print('URL:', js('location.href'))
print('页面标题:', js("document.querySelector('.panel-title')?.innerText"))
print('用户项数:', js("document.querySelectorAll('.three-col .col:first-child .item').length"))
# 点第一个用户
js("document.querySelector('.three-col .col:first-child .item')?.click()"); time.sleep(2)
print('点用户后会话项:', js("document.querySelectorAll('.three-col .col:nth-child(2) .item').length"))
print('会话标题:', js("[...document.querySelectorAll('.three-col .col:nth-child(2) .item b')].map(x=>x.innerText).slice(0,3)"))
# 点第一个会话
js("document.querySelector('.three-col .col:nth-child(2) .item')?.click()"); time.sleep(2)
print('点会话后第三列文字:', (js("document.querySelector('.three-col .col.wide')?.innerText") or '')[:300])
print('选中态会话数:', js("document.querySelectorAll('.three-col .col:nth-child(2) .item.on').length"))
ws.close()
