# -*- coding: utf-8 -*-
"""CDP 诊断：从浏览器直接 fetch ntfy / GitHub，看是否能拿到账号。"""
import json, os, subprocess, time, urllib.request
from miniwss import WS

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 9334
PROFILE = os.path.join(os.environ['TEMP'], 'dsh-admin-cdp2')
subprocess.Popen([EDGE, f'--remote-debugging-port={PORT}', f'--user-data-dir={PROFILE}',
  '--headless=new','--no-sandbox','--disable-gpu'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(3)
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
time.sleep(6)
print('ntfy:', js('''(async()=>{try{
 const r=await fetch('https://ntfy.sh/dshcs_9c41f7b28e5a6d03b7/json?poll=1',{signal:AbortSignal.timeout(6000)});
 const t=await r.text(); return t.slice(0,300);
}catch(e){return 'ERR '+e.message}})()'''))
print('gh:', js('''(async()=>{try{
 const r=await fetch('https://api.github.com/repos/MRStudioGame/dsh-admin/contents/data/users?ref=data',
  {headers:{'User-Agent':'dsh-admin'}});
 const t=await r.text(); return r.status+' '+t.slice(0,300);
}catch(e){return 'ERR '+e.message}})()'''))
print('localStorage users:', js('localStorage.getItem("dsh_admin_real_v2_users")'))
ws.close()
