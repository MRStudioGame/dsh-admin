# -*- coding: utf-8 -*-
"""CDP 直接测线上 dashboard 的余额数据拉取逻辑。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9985
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-bal2-{PORT}')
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
time.sleep(8)
print('parse:', js("(async()=>{try{const r=await fetch('https://ntfy.sh/dshbalance_8f3c1e92a7d460b5/json?poll=1');const t=await r.text();const lines=t.split('\\n').filter(Boolean);const m=JSON.parse(lines[lines.length-1]);const d=JSON.parse(m.message||'{}');return JSON.stringify(d).slice(0,250)}catch(e){return 'ERR '+e.message}})()"))
ws.close()
