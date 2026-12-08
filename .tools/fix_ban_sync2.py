import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\index.ts"
s = io.open(p, encoding="utf-8").read()
# import
if 'pullBannedUsers' not in s:
    # 找 controlBus import
    import re
    m = re.search(r"import \{[^}]*\} from '@/mock/controlBus'", s)
    if m:
        s = s[:m.end()-2] + ", pullBannedUsers" + s[m.end()-2:]
    else:
        s = s.replace("import { mockApi } from '@/mock'", "import { mockApi } from '@/mock'\nimport { pullBannedUsers } from '@/mock/controlBus'")
# 在 syncAccountsFromQueue 的 cloud 合并后应用封禁
old = """    if (added || updated) {
      saveRows('users', users)
      audit('同步客户端账号', '队列 + GitHub 数据面',
        '新增 ' + added + ' / 更新 ' + updated)
    }"""
new = """    // ③ 应用控制面永久封禁状态，管理端与 App 实际封禁保持一致
    const banned = await pullBannedUsers()
    if (banned.length) {
      users = users.map((u) => banned.includes(u.username) ? { ...u, status: 'banned' as const } : u)
    }
    if (added || updated) {
      saveRows('users', users)
      audit('同步客户端账号', '队列 + GitHub 数据面',
        '新增 ' + added + ' / 更新 ' + updated)
    }"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ban status sync added")
