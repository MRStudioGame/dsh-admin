import io, os
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\index.ts"
s = io.open(p, encoding="utf-8").read()
old = """    // ntfy 队列异步补充，不 await
    void syncAccountsFromQueue()
    let list = [...users]"""
new = """    // v4.0.6：await ntfy 队列（带总超时），确保全国各地注册账号都合并进来
    await Promise.race([
      syncAccountsFromQueue(),
      new Promise<void>((r) => setTimeout(r, 9000)),
    ])
    let list = [...users]"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("users() awaits ntfy with timeout")
