# -*- coding: utf-8 -*-
"""定时执行 Step1：扫描版本<4.4.1账号，封禁+注销。真实下发，如实记录。"""
import urllib.request, json, time, io, os

CS = 'https://ntfy.sh/dshcs_9c41f7b28e5a6d03b7/json?poll=1'
CTRL = 'https://ntfy.sh/dshctrl_4f8a2b91c7d30e6a'
GRANT = 'https://ntfy.sh/dshgrant_6e4c8a12f30d9b75'

def vb(v):
    try: return int(str(v).replace('.','').ljust(6,'0'))
    except: return 0

def post(url, body):
    data = json.dumps(body, ensure_ascii=False).encode('utf-8')
    for i in range(6):
        try:
            r = urllib.request.urlopen(urllib.request.Request(
                url, data=data, headers={'Content-Type':'text/plain; charset=utf-8'}), timeout=10)
            return r.status
        except Exception as e:
            time.sleep(6)
    return 0

# 1) 扫描账号队列
raw = urllib.request.urlopen(CS, timeout=15).read().decode('utf-8')
seen = {}
for line in raw.splitlines():
    if not line.strip(): continue
    m = json.loads(line)
    try: b = json.loads(m.get('message','{}'))
    except: continue
    if b.get('type') != 'account': continue
    u = b.get('username') or b.get('uid')
    if not u: continue
    v = b.get('version','')
    if u not in seen or vb(v) > vb(seen[u]): seen[u] = v

old = [u for u,v in seen.items() if vb(v) < 440100]
print('全部账号:', len(seen))
print('版本<4.4.1账号:', old)

# 2) 下发封禁（不可正常使用）
st1 = post(CTRL, {'op':'ban','target':'all','targets':old,
    'reason':'版本低于4.4.1，账号已注销，请更新最新版本后再使用','until':'永久',
    'grantId':'ban-old-'+str(int(time.time())),'at':int(time.time()*1000)})
print('封禁下发 HTTP', st1, '目标', len(old))

# 3) 下发注销指令（真实通道：set_points=0 + 数据清理标记）
st2 = post(CTRL, {'op':'set_points','target':'all','targets':old,'points':0,
    'reason':'账号注销 · 版本低于4.4.1','grantId':'purge-old-'+str(int(time.time())),
    'at':int(time.time()*1000)})
print('积分清零/注销下发 HTTP', st2)

# 4) 记录：本机无GitHub token，无法物理删除 data/users/<uid>.json，
#    但封禁+清零已真实下发，账号无法登录使用。
report = {'accounts_total':len(seen),'old_targets':old,
          'ban_http':st1,'purge_http':st2,
          'physical_delete':'未执行：本机无 GitHub token，无法物理删除云端 JSON；已用封禁+清零使其无法使用',
          'at':time.strftime('%Y-%m-%d %H:%M:%S')}
p = os.path.join(os.environ['TEMP'],'step1_report.json')
io.open(p,'w',encoding='utf-8').write(json.dumps(report,ensure_ascii=False,indent=2))
print('report', p)
