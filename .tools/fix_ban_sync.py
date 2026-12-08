import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\controlBus.ts"
s = io.open(p, encoding="utf-8").read()
anchor = "export async function pullUserMessages("
method = '''/** 拉取控制面 ban 指令中被永久封禁的账号名（用于管理端状态同步）。 */
export async function pullBannedUsers(maxPoll = 30): Promise<string[]> {
  const out = new Set<string>()
  for (let i = 0; i < maxPoll; i++) {
    try {
      const res = await fetch(`${ADMIN_URL}/json?poll=1`, { signal: AbortSignal.timeout(4000) })
      if (!res.ok) break
      const rows = await res.json() as Array<{ message?: string }>
      for (const r of rows) {
        if (!r.message) continue
        let o: Record<string, unknown>
        try { o = JSON.parse(r.message) } catch { continue }
        if (o.op !== 'ban' || o.until !== '永久') continue
        const targets = Array.isArray(o.targets) ? o.targets : (typeof o.target === 'string' && o.target !== 'all' ? [o.target] : [])
        for (const t of targets) if (typeof t === 'string' && t) out.add(t)
      }
      break
    } catch { break }
  }
  return [...out]
}

''' + anchor
assert s.count(anchor) == 1
s = s.replace(anchor, method)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("pullBannedUsers added")
