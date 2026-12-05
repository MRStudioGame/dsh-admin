import io, os
R = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin"
p = os.path.join(R, r"src\mock\index.ts")
s = io.open(p, encoding="utf-8").read()

def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:100]); s = s.replace(old, new)

rep("import { fetchAccountEvents, mergeAccountEvents } from './accountSync'",
    "import { fetchAccountEvents, mergeAccountEvents } from './accountSync'\nimport { fetchAllAccountsFromGitHub, mergeAccounts } from './cloudAccounts'")

rep("""    const events = await fetchAccountEvents()
    if (!events.length) return { added: 0, updated: 0 }
    const merged = mergeAccountEvents(users, events)
    if (merged.added || merged.updated) {
      users = merged.users
      saveRows('users', users)
      audit('同步客户端账号', '账号上行队列',
        '新增 ' + merged.added + ' / 更新 ' + merged.updated)
    }
    return { added: merged.added, updated: merged.updated }""",
    """    let added = 0, updated = 0
    // ① ntfy 队列（最近上报的账号事件）
    const events = await fetchAccountEvents()
    if (events.length) {
      const m = mergeAccountEvents(users, events)
      users = m.users; added += m.added; updated += m.updated
    }
    // ② GitHub data/users 全量档案（新老账号，无需 token）
    const cloud = await fetchAllAccountsFromGitHub()
    if (cloud.length) {
      const m = mergeAccounts(users, cloud)
      users = m.users; added += m.added
    }
    if (added || updated) {
      saveRows('users', users)
      audit('同步客户端账号', '队列 + GitHub 数据面',
        '新增 ' + added + ' / 更新 ' + updated)
    }
    return { added, updated }""")

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("cloud accounts wired")
