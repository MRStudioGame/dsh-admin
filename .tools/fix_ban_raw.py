import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\mock\controlBus.ts"
s = io.open(p, encoding="utf-8").read()
s = s.replace("https://mrstudiogame.github.io/dsh-move/config/hot_config.json",
              "https://raw.githubusercontent.com/MRStudioGame/dsh-move/main/config/hot_config.json")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("switched to raw")
