import json,os,subprocess,time,urllib.request
from miniwss import WS
EDGE=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT=9981
P=os.path.join(os.environ["TEMP"],"apiov-%s"%PORT)
subprocess.Popen([EDGE,f"--remote-debugging-port={PORT}",f"--user-data-dir={P}","--headless=new","--no-sandbox","--disable-gpu"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(5)
tabs=json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json").read())
ws=WS([t for t in tabs if t.get("type")=="page"][0]["webSocketDebuggerUrl"])
seq=[0]
def cmd(m,p=None):
 seq[0]+=1; ws.send(json.dumps({"id":seq[0],"method":m,"params":p or {}}))
 while True:
  r=json.loads(ws.recv())
  if r.get("id")==seq[0]: return r.get("result",{})
def js(e):
 r=cmd("Runtime.evaluate",{"expression":e,"returnByValue":True,"awaitPromise":True}); return r.get("result",{}).get("value")
cmd("Network.enable"); cmd("Network.setCacheDisabled",{"cacheDisabled":True}); cmd("Page.enable"); cmd("Page.navigate",{"url":"https://mrstudiogame.github.io/dsh-admin/?nocache=9982"})
time.sleep(12)
js("""(()=>{const i=document.querySelector('input[type=password]');if(!i)return;const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;s.call(i,'201301');i.dispatchEvent(new Event('input',{bubbles:true}))})()""")
time.sleep(1); js("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('登'));if(b)b.click()})()")
time.sleep(12)
body=js("document.body.innerText") or ""
print("含API概览:", "API概览" in body)
print("含旧文案两路自动轮换:", "两路自动轮换" in body)
# 找余额数字
import re
m=re.search(r"¥\s*([\d.]+)",body)
print("余额显示:", m.group(0) if m else "无")
ws.close()
