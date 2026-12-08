import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\views\users\index.vue"
s = io.open(p, encoding="utf-8").read()
old = """    // v4.4.4：应用云端封禁名单（同源 JSON），保证管理端状态与实际封禁一致
    try {
      const resp = await fetch('/api/banned_users.json')
      if (resp.ok) {
        const cfg = await resp.json() as { banned_users?: string[] }
        const banned = new Set(cfg.banned_users || [])
        list.value = list.value.map((u) => banned.has(u.username) ? { ...u, status: 'banned' as unknown as typeof u.status } : u)
      }
    } catch { /* ignore */ }"""
new = """    // v4.4.4：应用封禁名单（版本<4.4.1，硬编码兜底 + 同源 JSON 覆盖）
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
assert s.count(old) == 1
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("hardcoded ban fallback")
