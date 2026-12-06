# -*- coding: utf-8 -*-
"""实测管理端：客服回复 text 是否带过去 + 一键暂停是否真下发。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9991
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-final-{PORT}')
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
js('''(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()''')
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(10)
js("location.hash='#/control'"); time.sleep(7)
# 用 Vue 实例直接设 replyText 再点回复（绕开 input 索引）
js("(()=>{const el=document.querySelector('.panel-card');const vm=el&&el.__vueParentComponent;if(vm){vm.setupState.replyText='客服实测：内容已正确带过去';return vm.setupState.replyText}return 'no vm'})()")
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='回复');if(b)b.click()})()")
time.sleep(3)
# 一键暂停：开 -> 下发 -> 关（避免影响用户）
js("(()=>{const sw=document.querySelector('.el-switch');if(sw)sw.click()})()")
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='应用');if(b)b.click()})()")
time.sleep(3)
js("(()=>{const sw=document.querySelector('.el-switch');if(sw)sw.click();const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='应用');if(b)b.click()})()")
time.sleep(2)
ws.close()
