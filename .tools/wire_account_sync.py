# -*- coding: utf-8 -*-
import io, os
R = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin"
p = os.path.join(R, r"src\api\index.ts")
s = io.open(p, encoding="utf-8").read()
a = "  users(query: Record<string, unknown>): Promise<PageResult<UserAccount>>"
assert s.count(a) == 1
s = s.replace(a, a + "\n  syncAccounts(): Promise<{ added: number; updated: number; total: number }>")
b = "  users: (q) => http.get('/users', { params: q }),"
assert s.count(b) == 1
s = s.replace(b, b + "\n  syncAccounts: () => http.post('/users/sync'),")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok api interface + realImpl")
