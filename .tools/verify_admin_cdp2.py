# -*- coding: utf-8 -*-
"""干净 profile CDP 验证管理端用户页（连续两次）。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9400
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-admin-cdp-{PORT}')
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
cmd('Page.enable')
cmd('Page.navigate',{'url':'https://mrstudiogame.github.io/dsh-admin/'})
time.sleep(8)
print('url0', js('location.href'))
print('has pwd', js('!!document.querySelector("input[type=password]")'))
if js('!!document.querySelector("input[type=password]")'):
    js('''(()=>{const i=document.querySelector('input[type=password]');
      const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
      s.call(i,'201301'); i.dispatchEvent(new Event('input',{bubbles:true})); return i.value})()''')
    time.sleep(1)
    js('''(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));
      if(b)b.click(); return b?b.innerText:'none'})()''')
    time.sleep(8)
print('url1', js('location.href'))
# 点用户管理
js('''(()=>{const a=[...document.querySelectorAll('a,li')].find(x=>x.innerText.includes('用户账号'));
  if(a)a.click(); return a?a.innerText:'none'})()''')
time.sleep(12)
print('url2', js('location.href'))
print('rows', js('document.querySelectorAll(".el-table__body tbody tr").length'))
print('body has 账号:', js('document.body.innerText.includes(" BRA-AL00")||document.body.innerText.includes("HUAWEI")'))
print('first names', js('[...document.querySelectorAll(".el-table__body tbody tr")].slice(0,3).map(r=>r.innerText.replace(/\\s+/g," ").slice(0,90))'))
ws.close()
