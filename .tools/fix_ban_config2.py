import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\controlBus.ts"
s = io.open(p, encoding="utf-8").read()
old = """export async function pullBannedUsers(maxPoll = 30): Promise<string[]> {
  const out = new Set<string>()
  for (let i = 0; i < maxPoll; i++) {"""
new = """export async function pullBannedUsers(maxPoll = 30): Promise<string[]> {
  const out = new Set<string>()
  // ① 云端 hot_config.json 的 banned_users（准确、可控，优先）
  try {
    const r = await fetch('https://mrstudiogame.github.io/dsh-move/config/hot_config.json', { signal: AbortSignal.timeout(5000) })
    if (r.ok) {
      const cfg = await r.json() as Record<string, unknown>
      const list = cfg.banned_users
      if (Array.isArray(list)) for (const u of list) if (typeof u === 'string' && u) out.add(u)
      if (out.size) return [...out]
    }
  } catch { /* fallthrough */ }
  // ② ntfy 控制面（补充）
  for (let i = 0; i < maxPoll; i++) {"""
assert s.count(old) == 1
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("pullBannedUsers hot_config first")
