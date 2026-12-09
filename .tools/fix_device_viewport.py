import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\utils\device.ts"
s = io.open(p, encoding="utf-8").read()
old = """  if (/android|iphone|ipad|ipod|mobile|harmony/.test(ua)) {
    return w >= 768 && w <= 1024 ? 'tablet' : 'mobile'
  }
  if (w <= 820 && touch) return 'tablet'
  return 'desktop'"""
new = """  const mobileUA = /android|iphone|ipad|ipod|mobile|harmony/.test(ua)
  // 以视口宽度为准（CDP 模拟 / 真机都适用）：<=820 视为移动布局
  if (w <= 820) return 'mobile'
  if (w > 820 && w <= 1024 && (mobileUA || touch)) return 'tablet'
  if (mobileUA) return 'mobile'
  return 'desktop'"""
assert s.count(old) == 1
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("device detect by viewport")
