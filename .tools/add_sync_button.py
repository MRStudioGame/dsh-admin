# -*- coding: utf-8 -*-
import io, os
R = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin"
p = os.path.join(R, r"src\views\users\index.vue")
s = io.open(p, encoding="utf-8").read()

# 1) 加同步函数（在 load() 之前）
anchor = "async function load() {"
impl = '''const syncing = ref(false)
async function syncAccounts() {
  syncing.value = true
  try {
    const r = await api.syncAccounts()
    ElMessage.success(`同步完成：新增 ${r.added}，更新 ${r.updated}，当前共 ${r.total} 个账号`)
    await load()
  } catch (e) {
    ElMessage.error('同步失败：' + (e as any)?.message || '请稍后重试')
  } finally {
    syncing.value = false
  }
}

''' + anchor
assert s.count(anchor) == 1
s = s.replace(anchor, impl)

# 2) 在工具栏加按钮：找第一个 el-button 的位置附近
# 读文件找 toolbar 区
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok sync function added")
