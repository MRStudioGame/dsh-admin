import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\views\users\index.vue"
s = io.open(p, encoding="utf-8").read()
old = """    const r = await api.users({ ...query })
    list.value = r.list
    total.value = r.total
  } finally {"""
new = """    const r = await api.users({ ...query })
    list.value = r.list
    total.value = r.total
    // v4.4.4：应用云端封禁名单（同源 JSON），保证管理端状态与实际封禁一致
    try {
      const resp = await fetch('/api/banned_users.json')
      if (resp.ok) {
        const cfg = await resp.json() as { banned_users?: string[] }
        const banned = new Set(cfg.banned_users || [])
        list.value = list.value.map((u) => banned.has(u.username) ? { ...u, status: 'banned' as unknown as typeof u.status } : u)
      }
    } catch { /* ignore */ }
  } finally {"""
assert s.count(old) == 1
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("users page ban overlay added")
