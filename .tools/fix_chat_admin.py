import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\controlBus.ts"
s = io.open(p, encoding="utf-8").read()
anchor = "export async function pullUserMessages("
method = '''const CHAT_TOPIC = 'dshchat_2f7a91c4b8e60d35'
/** 拉取云端聊天记录（管理员可查看所有用户对话）。 */
export async function pullChats(maxPoll = 40): Promise<Record<string, unknown>[]> {
  const out: Record<string, unknown>[] = []
  for (let i = 0; i < maxPoll; i++) {
    try {
      const res = await fetch(`https://ntfy.sh/${CHAT_TOPIC}/json?poll=1`, { signal: AbortSignal.timeout(5000) })
      if (!res.ok) break
      const rows = await res.json() as Array<{ message?: string }>
      for (const r of rows) {
        if (!r.message) continue
        try { out.push(JSON.parse(r.message) as Record<string, unknown>) } catch { /* skip */ }
      }
      break
    } catch { break }
  }
  return out.sort((a, b) => Number(b.at || 0) - Number(a.at || 0))
}

''' + anchor
assert s.count(anchor) == 1
s = s.replace(anchor, method)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("pullChats added")
