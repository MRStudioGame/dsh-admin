import io, json, urllib.request, time
# 1) 更新同源 banned_users.json -> 加上新的老账号（作为删除名单）
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\public\api\banned_users.json"
old = ['19993378291', '一颗心的距离', '啊啾', '除了死亡都是擦伤', 'xinn', '盛姒', '琳琳', '宇宇', '沈念']
data = {"banned_users": old, "deleted_users": old, "updated": time.strftime('%Y-%m-%d %H:%M:%S')}
io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
# 2) users 页：从"标冻结"改为"直接过滤掉（彻底删除显示）"
p2 = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\views\users\index.vue"
s = io.open(p2, encoding="utf-8").read()
old_block = """    // v4.4.4：应用封禁名单（版本<4.4.1，硬编码兜底 + 同源 JSON 覆盖）
    const HARD_BANNED = ['19993378291', '一颗心的距离', '啊啾', '除了死亡都是擦伤', 'xinn', '盛姒']
    const banned = new Set<string>(HARD_BANNED)
    try {
      const resp = await fetch('/api/banned_users.json?t=' + Date.now())
      if (resp.ok) {
        const cfg = await resp.json() as { banned_users?: string[] }
        for (const u of (cfg.banned_users || [])) banned.add(u)
      }
    } catch { /* 硬编码兜底 */ }
    list.value = list.value.map((u) => banned.has(u.username) ? { ...u, status: 'banned' as unknown as typeof u.status } : u)"""
new_block = """    // v4.4.4：彻底删除版本<4.4.1账号 —— 从列表与计数中移除，不再显示
    const HARD_DELETED = ['19993378291', '一颗心的距离', '啊啾', '除了死亡都是擦伤', 'xinn', '盛姒', '琳琳', '宇宇', '沈念']
    const deleted = new Set<string>(HARD_DELETED)
    try {
      const resp = await fetch('/api/banned_users.json?t=' + Date.now())
      if (resp.ok) {
        const cfg = await resp.json() as { deleted_users?: string[]; banned_users?: string[] }
        for (const u of (cfg.deleted_users || cfg.banned_users || [])) deleted.add(u)
      }
    } catch { /* 硬编码兜底 */ }
    const before = list.value.length
    list.value = list.value.filter((u) => !deleted.has(u.username))
    total.value = Math.max(0, total.value - (before - list.value.length))"""
assert s.count(old_block) == 1, s.count(old_block)
s = s.replace(old_block, new_block)
io.open(p2, "w", encoding="utf-8", newline="\n").write(s)
print("users hard-delete filter")
