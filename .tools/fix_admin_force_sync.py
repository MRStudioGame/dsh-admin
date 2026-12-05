import io, os
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\index.ts"
s = io.open(p, encoding="utf-8").read()
old = """  async users(query: Record<string, unknown>): Promise<PageResult<UserAccount>> {
    await sleep(120)
    // v4.0.6：await ntfy 队列完成（内部已限时 9 秒），确保全国注册账号都合并
    await syncAccountsFromQueue()
    let list = [...users]"""
new = """  async users(query: Record<string, unknown>): Promise<PageResult<UserAccount>> {
    await sleep(120)
    // v4.0.7：直接强制拉取 ntfy（绕过并发锁），确保用户页一定能看到全国账号
    _syncing = null
    const events = await fetchAccountEvents()
    if (events.length) {
      const m = mergeAccountEvents(users, events)
      users = m.users
      saveRows('users', users)
    }
    // GitHub 档案兜底
    try {
      const cloud = await fetchAllAccountsFromGitHub()
      if (cloud.length) {
        const m = mergeAccounts(users, cloud)
        users = m.users
        saveRows('users', users)
      }
    } catch { /* 忽略 */ }
    let list = [...users]"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("users() force sync patched")
