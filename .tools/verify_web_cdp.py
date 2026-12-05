# -*- coding: utf-8 -*-
"""CDP 验证网页端：会话列表、积分、活动、工作模式弹窗。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9500
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-web-cdp-{PORT}')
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
    res=r.get('result',{})
    if 'exceptionDetails' in r: return 'EXC '+str(r['exceptionDetails'])[:200]
    return res.get('value')
cmd('Page.enable')
cmd('Page.navigate',{'url':'https://mrstudiogame.github.io/dsh-move/web/'})
time.sleep(7)
print('title', js('document.title'))
print('sessions', js('document.querySelectorAll(".sitem").length'))
print('has new btn', js('!!document.querySelector(".new")'))
print('has quick', js('document.querySelectorAll(".quick button").length'))
print('has work chip', js('!!document.querySelector(".work-chip")'))
js('document.querySelector(".work-chip").click()')
time.sleep(1)
print('work modal text', js('document.querySelector("#workMask h3")?.innerText'))
js('document.querySelectorAll("#workMask button")[1].click()')
js('document.querySelectorAll(".side .foot button")[0].click()')
time.sleep(1)
print('activity cards', js('document.querySelectorAll("#activityMask .card").length'))
ws.close()
