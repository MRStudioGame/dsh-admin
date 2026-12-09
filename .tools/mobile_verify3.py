# -*- coding: utf-8 -*-
"""强制 media query 生效验证：用 CDP 设置 390 视口后不 reload，直接检查。"""
import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9964
PROFILE = os.path.join(os.environ['TEMP'], f'dsh-mob3-{PORT}')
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
cmd('Page.enable'); cmd('Network.enable')
cmd('Network.setUserAgentOverride', {'userAgent':'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'})
cmd('Page.navigate',{'url':'https://mrstudiogame.github.io/dsh-admin/'})
time.sleep(10)
# 登录
js("""(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()""")
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(12)
# 登录后立刻设置 390 并读取（不 reload）
cmd('Emulation.setDeviceMetricsOverride', {'width':390,'height':844,'deviceScaleFactor':2,'mobile':True})
time.sleep(2)
print('VIEWPORT:', js("window.innerWidth"))
print('MENU_BTN_DISPLAY:', js("(()=>{const b=document.querySelector('.mobile-menu-btn');return b?getComputedStyle(b).display:'missing'})()"))
print('MENU_BTN_SIZE:', js("(()=>{const b=document.querySelector('.mobile-menu-btn');return b?b.getBoundingClientRect().width+'x'+b.getBoundingClientRect().height:'missing'})()"))
print('SIDE_POSITION:', js("(()=>{const s=document.querySelector('.side');return s?getComputedStyle(s).position:'missing'})()"))
# 点菜单按钮测试抽屉
js("(()=>{const b=document.querySelector('.mobile-menu-btn');if(b)b.click()})()")
time.sleep(1)
print('DRAWER_OPEN:', js("(()=>{const s=document.querySelector('.side');return s?s.classList.contains('open'):false})()"))
print('MASK:', js("!!document.querySelector('.mobile-mask')"))
# token 显示
print('TOKEN_PANEL:', js("(()=>{const t=document.body.innerText;return t.includes('当日消耗')&&t.includes('历史总消耗')})()"))
ws.close()
