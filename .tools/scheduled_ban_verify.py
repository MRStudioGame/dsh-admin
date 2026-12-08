# -*- coding: utf-8 -*-
"""点同步后查被封账号状态是否显示 banned/封禁。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9922
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-ban-{PORT}')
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
js("""(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()""")
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(8)
js("location.hash='#/users'"); time.sleep(5)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('同步客户端账号'));if(b)b.click()})()")
time.sleep(18)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='查询');if(b)b.click()})()")
time.sleep(5)
txt = js("document.body.innerText") or ''
print('BANNED_TEXT:', [l for l in txt.split('\n') if '封禁' in l][:5])
print('ROWS:', [l for l in txt.split('\n') if '共' in l and '条' in l][:1])
ws.close()
