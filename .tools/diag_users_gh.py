# -*- coding: utf-8 -*-
"""CDP 直接测管理端 GitHub 账号读取。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9970
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-gh-{PORT}')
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
time.sleep(6)
# 登录
js('''(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()''')
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(9)
# 直接在浏览器 fetch GitHub API
print('gh api:', js("(async()=>{try{const r=await fetch('https://api.github.com/repos/MRStudioGame/dsh-admin/contents/data/users?ref=data');const d=await r.json();return r.status+' '+(Array.isArray(d)?d.length:JSON.stringify(d).slice(0,100))}catch(e){return 'ERR '+e.message}})()"))
print('local users:', js("localStorage.getItem('dsh_admin_real_v2_users')?.slice(0,200)"))
js("location.hash='#/users'"); time.sleep(16)
print('rows:', js("document.querySelectorAll('.el-table__body tbody tr').length"))
print('page text:', js("document.querySelector('.page')?.innerText.slice(-400)"))
ws.close()
