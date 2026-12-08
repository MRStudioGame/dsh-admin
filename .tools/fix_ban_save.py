import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\index.ts"
s = io.open(p, encoding="utf-8").read()
old = """    const banned = await pullBannedUsers()
    if (banned.length) {
      users = users.map((u) => banned.includes(u.username) ? { ...u, status: 'banned' as const } : u)
    }
    if (added || updated) {
      saveRows('users', users)
      audit('同步客户端账号', '队列 + GitHub 数据面',
        '新增 ' + added + ' / 更新 ' + updated)
    }"""
new = """    const banned = await pullBannedUsers()
    let banChanged = false
    if (banned.length) {
      users = users.map((u) => {
        if (banned.includes(u.username) && u.status !== 'banned') {
          banChanged = true
          return { ...u, status: 'banned' as const }
        }
        return u
      })
    }
    if (added || updated || banChanged) {
      saveRows('users', users)
      audit('同步客户端账号', '队列 + GitHub 数据面',
        '新增 ' + added + ' / 更新 ' + updated + (banChanged ? ' / 封禁状态已同步' : ''))
    }"""
assert s.count(old) == 1
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ban save fix")
