# -*- coding: utf-8 -*-
"""让管理端写操作真正影响客户端：积分/冻结写入 GitHub data/users/<uid>.json。"""
import io, os
R = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin"
p = os.path.join(R, r"src\mock\index.ts")
s = io.open(p, encoding="utf-8").read()

# 1) import putUserFile
a = "import { putStoreFile, putUserFile, hasGitHubToken } from './ghStore'"
assert s.count(a) == 1
# 已存在 putUserFile，确认
print("import ok")

# 2) setUserPoints：写云端
old = '''    u.points = next
    saveRows('users', users)
    audit('调整积分', u.username, `${before} → ${next}`)
    return { points: next }'''
new = '''    u.points = next
    saveRows('users', users)
    // v3.8.2：写进 GitHub data/users/<uid>.json，客户端 adoptRemotePoints 才能读到。
    // 没有 token 时 putUserFile 返回 false（本地仍生效），UI 会提示。
    const okCloud = await putUserFile(u.id, {
      uid: u.id,
      username: u.username,
      points: next,
      pointsAt: new Date().toISOString(),
      frozen: u.status === 'frozen',
      updatedAt: new Date().toISOString(),
    })
    audit('调整积分', u.username, `${before} → ${next}${okCloud ? '（已同步云端）' : '（仅本地，未配置 GitHub token）'}`)
    return { points: next, cloudSynced: okCloud }'''
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)

# 3) freezeUser：写云端
old2 = '''    if (u) u.status = freeze ? 'frozen' : 'active'
    saveRows('users', users)
    audit(freeze ? '冻结账号' : '解封账号', u?.username || id)
    return true'''
new2 = '''    if (u) u.status = freeze ? 'frozen' : 'active'
    saveRows('users', users)
    if (u) {
      const okCloud = await putUserFile(u.id, {
        uid: u.id,
        username: u.username,
        points: u.points,
        pointsAt: new Date().toISOString(),
        frozen: freeze,
        updatedAt: new Date().toISOString(),
      })
      audit(freeze ? '冻结账号' : '解封账号', u.username,
        okCloud ? '已同步云端' : '仅本地，未配置 GitHub token')
    }
    return true'''
assert s.count(old2) == 1, s.count(old2)
s = s.replace(old2, new2)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok setUserPoints + freezeUser -> cloud")
