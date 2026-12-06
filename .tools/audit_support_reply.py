# -*- coding: utf-8 -*-
"""点管理端回复按钮，验证 ntfy 控制队列真收到 support_reply。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9979
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-cs2-{PORT}')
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
js("location.hash='#/control'"); time.sleep(6)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('刷新用户消息'));if(b)b.click()})()")
time.sleep(8)
# 找到第一个回复输入框（客服消息卡片里的），填入内容并点回复
print('inputs:', js("document.querySelectorAll('input.el-input__inner').length"))
js("(()=>{const ins=document.querySelectorAll('input.el-input__inner');if(ins[2]){const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(ins[2],'客服实测回复：已收到您的消息');ins[2].dispatchEvent(new Event('input',{bubbles:true}))}})()")
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='回复');if(b)b.click();return b?'clicked':'none'})()")
time.sleep(2)
# 读 ntfy 控制队列
s=urllib.request.urlopen('https://ntfy.sh/dshctrl_4f8a2b91c7d30e6a/json?poll=1',timeout=10).read().decode('utf-8')
found=False
for l in s.splitlines():
    if not l.strip(): continue
    m=json.loads(l)
    try: b=json.loads(m.get('message','{}'))
    except: continue
    if b.get('op') in ('support_reply','support_send'):
        print('控制队列收到:',b.get('op'),b.get('target'),b.get('text'))
        found=True
print('回复下发成功:',found)
ws.close()
