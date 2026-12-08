# -*- coding: utf-8 -*-
"""读 localStorage 里 users 状态 + 同源 banned_users.json。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9932
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-ls-{PORT}')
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
time.sleep(8)
# 同源 fetch
print('BANNED_JSON:', js("""(async()=>{try{const r=await fetch('/api/banned_users.json');const d=await r.json();return r.status+' '+JSON.stringify(d.banned_users)}catch(e){return 'ERR '+e.message}})()"""))
# localStorage keys
print('LS_KEYS:', js("Object.keys(localStorage).filter(k=>k.toLowerCase().includes('user')||k.includes('dsh'))"))
ws.close()
