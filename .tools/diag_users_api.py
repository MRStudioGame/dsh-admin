# -*- coding: utf-8 -*-
"""CDP 诊断管理端 users API 返回。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9910
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-diag-{PORT}')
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
time.sleep(7)
# 直接在页面里 fetch ntfy 看能拿到几条
print('ntfy events:', js('''(async()=>{let n=0,seen=new Set(),users=[];
 for(let i=0;i<40;i++){try{const r=await fetch('https://ntfy.sh/dshcs_9c41f7b28e5a6d03b7/json?poll=1',{signal:AbortSignal.timeout(4000)});
 const t=await r.text();if(!t.trim())break;let got=0;
 for(const line of t.split('\\n')){if(!line.trim())continue;let m;try{m=JSON.parse(line)}catch(e){continue}
 if(seen.has(m.id))continue;seen.add(m.id);got++;let b;try{b=JSON.parse(m.message)}catch(e){continue}
 if(b.type==='account')users.push(b.username+':'+b.points)}
 n++;if(got===0)break}catch(e){break}}
 return 'polls='+n+' msgs='+seen.size+' users='+users.slice(0,5).join(',')})()'''))
print('localStorage:', js('localStorage.getItem("dsh_admin_real_v2_users")?.slice(0,200)'))
ws.close()
