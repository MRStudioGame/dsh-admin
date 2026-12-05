# -*- coding: utf-8 -*-
"""CDP 全面验收管理端：登录 → 逐个菜单 → 读取页面文字与表格。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9930
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-audit-{PORT}')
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
time.sleep(7)
# 登录
js('''(()=>{const i=document.querySelector('input[type=password]');
const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
s.call(i,'201301'); i.dispatchEvent(new Event('input',{bubbles:true})); return i.value})()''')
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登')||x.type==='submit');if(b)b.click();return b?b.innerText:'none'})()")
time.sleep(9)
print('url after login', js('location.hash'))
pages=['dashboard','users','devices','tasks','audit','plugins','releases','settings','control']
names={'dashboard':'看板','users':'用户账号','devices':'设备绑定','tasks':'任务日志','audit':'审计','plugins':'插件','releases':'版本','settings':'配置','control':'控制台'}
for pg in pages:
    js(f"location.hash='#/{pg}'")
    time.sleep(4)
    txt=js("document.body.innerText.slice(0,300)")
    rows=js("document.querySelectorAll('.el-table__row').length")
    print(f'--- {pg} rows={rows} ---')
    print((txt or '')[:150].replace('\n','|'))
ws.close()
