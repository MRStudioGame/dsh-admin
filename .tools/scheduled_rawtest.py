# -*- coding: utf-8 -*-
"""CDP 里直接测 raw fetch + banned 判断。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9929
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-raw-{PORT}')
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
# 先导航到同源再 fetch raw
r = js("""(async()=>{
  try{
    const r=await fetch('https://raw.githubusercontent.com/MRStudioGame/dsh-move/main/config/hot_config.json');
    const d=await r.json();
    return 'status='+r.status+' banned='+JSON.stringify(d.banned_users);
  }catch(e){return 'ERR='+e.message}
})()""")
print('RAW_FETCH:', r)
ws.close()
