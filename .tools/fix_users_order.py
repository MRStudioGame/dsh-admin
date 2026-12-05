import io, os
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\index.ts"
s = io.open(p, encoding="utf-8").read()
old = """  async users(query: Record<string, unknown>): Promise<PageResult<UserAccount>> {
    await sleep(300)
    // v4.0.3：先看客户端上行队列，把新注册/登录的账号合并进来
    await syncAccountsFromQueue()
    // 再直接读 GitHub data/users 全量档案，确保「一个用户都看不见」不再发生
    try {
      const cloud = await fetchAllAccountsFromGitHub()
      if (cloud.length) {
        const m = mergeAccounts(users, cloud)
        users = m.users
        saveRows('users', users)
      }
    } catch { /* 忽略网络异常，仍返回本地已有数据 */ }
    let list = [...users]"""
new = """  async users(query: Record<string, unknown>): Promise<PageResult<UserAccount>> {
    await sleep(120)
    // v4.0.4：GitHub data/users 优先、立即读（ntfy 队列慢，绝不阻塞首屏）
    try {
      const cloud = await fetchAllAccountsFromGitHub()
      if (cloud.length) {
        const m = mergeAccounts(users, cloud)
        users = m.users
        saveRows('users', users)
      }
    } catch { /* 忽略网络异常，仍返回本地已有数据 */ }
    // ntfy 队列异步补充，不 await
    void syncAccountsFromQueue()
    let list = [...users]"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("users() order fixed")
