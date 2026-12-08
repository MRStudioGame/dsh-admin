import io, json, urllib.request, time
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh_move\site\config\hot_config.json"
d = json.load(io.open(p, encoding="utf-8"))
# 从刚才的 step1 report 读取封禁名单
r = json.load(io.open(r"C:\Users\HIDDEN~1\AppData\Local\Temp\step1_report.json", encoding="utf-8"))
d["banned_users"] = r["old_targets"]
io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
print("banned_users:", d["banned_users"])
