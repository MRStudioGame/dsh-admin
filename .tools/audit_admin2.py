# -*- coding: utf-8 -*-
"""CDP 实测：聊天记录完整上下文 + 低版本用户过滤。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9971
PROFILE = os.path.join(os.environ['TEMP'], f'admchk-{PORT}')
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
# 聊天记录页
js("location.hash='#/chatlog'"); time.sleep(10)
print('聊天记录页标题:', js("document.querySelector('.panel-title')?.innerText"))
print('用户列数:', js("document.querySelectorAll('.three-col .col').length"))
print('用户项:', js("document.querySelectorAll('.three-col .col:first-child .item').length"))
# 点用户 -> 会话 -> 消息
js("document.querySelector('.three-col .col:first-child .item')?.click()"); time.sleep(2)
print('会话项:', js("document.querySelectorAll('.three-col .col:nth-child(2) .item').length"))
js("document.querySelector('.three-col .col:nth-child(2) .item')?.click()"); time.sleep(2)
print('消息序号:', js("!!document.querySelector('.seq')"))
print('复制按钮:', js("[...document.querySelectorAll('button')].some(b=>b.innerText.includes('复制'))"))
# 用户页版本过滤
js("location.hash='#/users'"); time.sleep(8)
print('用户页表格行:', js("document.querySelectorAll('.el-table__body tbody tr').length"))
print('含4.2.7:', js("document.body.innerText.includes('4.2.7')"))
ws.close()
