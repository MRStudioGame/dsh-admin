import json, os, subprocess, time, urllib.request, sys
from miniwss import WS
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9991
PROFILE = os.path.join(os.environ['TEMP'], f'chatlog-{PORT}')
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
cmd('Page.enable'); cmd('Page.navigate',{'url':'http://127.0.0.1:8901/'})
time.sleep(10)
js('''(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()''')
time.sleep(1)
js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(10)
# 菜单检查
print('菜单含聊天记录:', js("document.body.innerText.includes('聊天记录')"))
print('菜单含私信:', js("document.body.innerText.includes('私信')"))
# 聊天记录页
js("location.hash='#/chatlog'"); time.sleep(10)
print('聊天记录页标题:', js("document.querySelector('.panel-title')?.innerText"))
print('用户列表项:', js("document.querySelectorAll('.three-col .col:first-child .item').length"))
print('三栏存在:', js("document.querySelectorAll('.three-col .col').length"))
# 点第一个用户
js("document.querySelector('.three-col .col:first-child .item')?.click()"); time.sleep(2)
print('会话列表项:', js("document.querySelectorAll('.three-col .col:nth-child(2) .item').length"))
# 点第一个会话
js("document.querySelector('.three-col .col:nth-child(2) .item')?.click()"); time.sleep(2)
print('消息项:', js("document.querySelectorAll('.three-col .msg').length"))
# 私信页
js("location.hash='#/inbox'"); time.sleep(8)
print('私信页微信组件:', js("!!document.querySelector('.wx')"))
ws.close()
