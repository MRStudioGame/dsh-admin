import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\index.ts"
s = io.open(p, encoding="utf-8").read()
# 在 pullBannedUsers 后增加真正删除
old = """    const banned = await pullBannedUsers()
    let banChanged = false
    if (banned.length) {
      users = users.map((u) => {
        if (banned.includes(u.username) && u.status !== 'banned') {
          banChanged = true
          return { ...u, status: 'banned' as const }
        }
        return u
      })
    }"""
new = """    const banned = await pullBannedUsers()
    let banChanged = false
    if (banned.length) {
      // v4.4.4：版本<4.4.1账号彻底删除（不是冻结），从数据源移除
      const before = users.length
      users = users.filter((u) => !banned.includes(u.username))
      if (users.length !== before) banChanged = true
    }"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("mock hard delete on sync")
