# -*- coding: utf-8 -*-
"""管理端移动端抽屉侧栏适配。"""
import io
p = r"C:\Users\hidden horse\WorkBuddy\2026-11-07-09-03-06\dsh-admin\src\layout\index.vue"
s = io.open(p, encoding="utf-8").read()
# 1) import ref
s = s.replace("import { computed } from 'vue'", "import { computed, ref } from 'vue'")
# 2) 加 Menu icon
s = s.replace("  Upload, Setting, SwitchButton, ArrowDown, DataLine, Search, Bell,",
              "  Upload, Setting, SwitchButton, ArrowDown, DataLine, Search, Bell, Menu,")
# 3) 状态
s = s.replace("const auth = useAuthStore()", "const auth = useAuthStore()\nconst drawerOpen = ref(false)")
# 4) aside 加 class 绑定
s = s.replace('<aside class="side">', '<aside class="side" :class="{ open: drawerOpen }">')
# 5) 顶栏加菜单按钮
s = s.replace('''        <div class="crumb">
          <span class="c1">MR Studio</span><span class="sep">/</span>''', '''        <button class="mobile-menu-btn" @click="drawerOpen = !drawerOpen" aria-label="菜单"><el-icon><Menu /></el-icon></button>
        <div class="crumb">
          <span class="c1">MR Studio</span><span class="sep">/</span>''')
# 6) 菜单点击后关闭抽屉
s = s.replace(':index="m.path">', ':index="m.path" @click="drawerOpen = false">')
# 7) 遮罩（放在 .main 前）
s = s.replace('''    <!-- 主区 -->
    <div class="main">''', '''    <!-- 移动端遮罩 -->
    <div v-if="drawerOpen" class="mobile-mask" @click="drawerOpen = false"></div>
    <!-- 主区 -->
    <div class="main">''')
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("drawer logic added")
