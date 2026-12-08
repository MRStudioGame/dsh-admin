import io, json, os
# 写管理端同源静态文件
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\public\api\banned_users.json"
r = json.load(io.open(r"C:\Users\HIDDEN~1\AppData\Local\Temp\step1_report.json", encoding="utf-8"))
io.open(p, "w", encoding="utf-8", newline="\n").write(
    json.dumps({"banned_users": r["old_targets"], "updated": r["at"]}, ensure_ascii=False, indent=2) + "\n")
# 改 controlBus 读同源
p2 = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\controlBus.ts"
s = io.open(p2, encoding="utf-8").read()
s = s.replace("https://raw.githubusercontent.com/MRStudioGame/dsh-move/main/config/hot_config.json",
              "/api/banned_users.json")
io.open(p2, "w", encoding="utf-8", newline="\n").write(s)
print("same-origin banned_users.json")
