# -*- coding: utf-8 -*-
"""用 Edge CDP 打开管理端，登录密码 201301，进用户页读取表格内容。"""
import json, os, subprocess, time, urllib.request
from miniwss import WS as websocket

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 9333
PROFILE = os.path.join(os.environ['TEMP'], 'dsh-admin-cdp')

args = [EDGE, f'--remote-debugging-port={PORT}', f'--user-data-dir={PROFILE}',
        '--headless=new', '--no-sandbox', '--disable-gpu', '--window-size=1600,1000']
subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(3)

tabs = json.loads(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json').read())
ws_url = [t for t in tabs if t.get('type') == 'page'][0]['webSocketDebuggerUrl']
ws = websocket(ws_url, timeout=30)
seq = [0]
def cmd(method, params=None):
    seq[0] += 1
    ws.send(json.dumps({'id': seq[0], 'method': method, 'params': params or {}}))
    while True:
        m = json.loads(ws.recv())
        if m.get('id') == seq[0]:
            return m.get('result', {})

def js(expr):
    r = cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True, 'awaitPromise': True})
    return r.get('result', {}).get('value')

cmd('Page.enable')
cmd('Page.navigate', {'url': 'https://mrstudiogame.github.io/dsh-admin/'})
time.sleep(8)
print('title', js('document.title'))
print('password input', js('!!document.querySelector("input[type=password]")'))
# 输入密码并登录
js('''(()=>{const i=document.querySelector('input[type=password]');
  const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
  s.call(i,'201301'); i.dispatchEvent(new Event('input',{bubbles:true})); return i.value})()''')
time.sleep(1)
js('''(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登')); if(b)b.click(); return b?b.innerText:'no'})()''')
time.sleep(6)
print('after login url', js('location.href'))
# 进入用户管理
js('''(()=>{const a=[...document.querySelectorAll('a,li')].find(x=>x.innerText.includes('用户账号')); if(a)a.click(); return a?a.innerText:'no'})()''')
time.sleep(8)
print('url', js('location.href'))
print('rows', js('document.querySelectorAll(".el-table__body tbody tr").length'))
print('names', js('[...document.querySelectorAll(".el-table__body tbody tr td .cell")].slice(0,20).map(x=>x.innerText)'))
print('total', js('document.body.innerText.match(/共\\s*\\d+\\s*条/)?.[0]||"none"'))
ws.close()
