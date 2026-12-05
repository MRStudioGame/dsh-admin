import io, os
# 1) accountSync: maxPoll 8
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\accountSync.ts"
s = io.open(p, encoding="utf-8").read()
s = s.replace("export async function fetchAccountEvents(maxPoll = 40)", "export async function fetchAccountEvents(maxPoll = 12)")
s = s.replace("const deadline = Date.now() + 20000", "const deadline = Date.now() + 9000")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# 2) users(): 直接 await syncAccountsFromQueue，去掉 race
p2 = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\index.ts"
s2 = io.open(p2, encoding="utf-8").read()
old = """    // v4.0.6：await ntfy 队列（带总超时），确保全国各地注册账号都合并进来
    await Promise.race([
      syncAccountsFromQueue(),
      new Promise<void>((r) => setTimeout(r, 9000)),
    ])
    let list = [...users]"""
new = """    // v4.0.6：await ntfy 队列完成（内部已限时 9 秒），确保全国注册账号都合并
    await syncAccountsFromQueue()
    let list = [...users]"""
assert s2.count(old) == 1, s2.count(old)
s2 = s2.replace(old, new)
io.open(p2, "w", encoding="utf-8", newline="\n").write(s2)
print("admin ntfy sync fixed")
