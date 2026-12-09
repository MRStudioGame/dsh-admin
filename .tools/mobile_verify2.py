# -*- coding: utf-8 -*-
"""改进版手机验证：导航前设置设备指标 + UA。"""
import json, os, subprocess, time, urllib.request, sys, base64
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9961
WIDTH = int(sys.argv[2]) if len(sys.argv) > 2 else 390
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-mob2-{PORT}')
subprocess.Popen([EDGE, f'--remote-debugging-port={PORT}', f'--user-data-dir={PROFILE}',
  '--headless=new','--no-sandbox','--disable-gpu','--hide-scrollbars'],
  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
cmd('Page.enable')
cmd('Network.enable')
cmd('Network.setUserAgentOverride', {'userAgent':'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36'})
cmd('Emulation.setDeviceMetricsOverride', {'width':WIDTH,'height':844,'deviceScaleFactor':2,'mobile':True})
cmd('Emulation.setTouchEmulationEnabled', {'enabled':True,'maxTouchPoints':5})
time.sleep(1)
cmd('Page.navigate',{'url':'https://mrstudiogame.github.io/dsh-admin/'})
time.sleep(12)
print('VIEWPORT:', js("window.innerWidth"))
js("""(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()""")
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(12)
# 登录后重新设置设备指标并 reload（真机不会丢失，这里补 CDP 的 emulation）
cmd('Emulation.setDeviceMetricsOverride', {'width':WIDTH,'height':844,'deviceScaleFactor':2,'mobile':True})
cmd('Page.reload', {'ignoreCache':True})
time.sleep(14)
print('DEVICE:', js("document.documentElement.dataset.device"))
print('VIEWPORT2:', js("window.innerWidth"))
print('MENU_BTN:', js("(()=>{const b=document.querySelector('.mobile-menu-btn');return b?getComputedStyle(b).display:'no btn'})()"))
print('SIDE:', js("(()=>{const s=document.querySelector('.side');return s?getComputedStyle(s).transform:'no side'})()"))
shot = cmd('Page.captureScreenshot', {'format':'png'})
if shot.get('data'):
    out = os.path.join(os.environ['TEMP'], f'dsh_mobile2_{WIDTH}.png')
    open(out,'wb').write(base64.b64decode(shot['data']))
    print('SCREENSHOT:', out)
ws.close()
