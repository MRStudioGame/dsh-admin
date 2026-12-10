<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/store/auth'
import {
  Odometer, User, Monitor, List, Document, Box, Files,
  Upload, Setting, SwitchButton, ArrowDown, DataLine, Search, Bell, Menu, ChatDotRound,
} from '@element-plus/icons-vue'

// ===== v4.0.2：大厂级深色控制台 =====
// 固定侧栏 + 分组导航 + 顶栏；纯桌面；9 项功能全部保留。
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const drawerOpen = ref(false)

const menus = [
  { key: 'dashboard', title: '实时监控看板', icon: Odometer, path: '/dashboard', group: '概览' },
  { key: 'users', title: '用户账号管理', icon: User, path: '/users', group: '用户与设备' },
  { key: 'devices', title: '设备绑定管理', icon: Monitor, path: '/devices', group: '用户与设备' },
  { key: 'control', title: '运营控制 · 客服/关服/封禁', icon: Lock, path: '/control', group: '运营' },
  { key: 'inbox', title: '私信', icon: ChatDotRound, path: '/inbox', group: '运营' },
  { key: 'chatlog', title: '聊天记录', icon: Document, path: '/chatlog', group: '运营' },
  { key: 'tasks', title: '任务日志管理', icon: List, path: '/tasks', group: '运营' },
  { key: 'audit', title: '操作审计日志', icon: Document, path: '/audit', group: '运营' },
  { key: 'plugins', title: '插件全生命周期', icon: Box, path: '/plugins', group: '产品' },
  { key: 'plugins-apply', title: '插件申请管理', icon: Files, path: '/plugins/apply', group: '产品' },
  { key: 'releases', title: '客户端版本发布', icon: Upload, path: '/releases', group: '产品' },
  { key: 'settings', title: '系统全局配置', icon: Setting, path: '/settings', group: '系统' },
]

const visibleMenus = computed(() => menus.filter((m) => auth.canMenu(m.key)))
const groups = computed(() => {
  const out: Array<{ name: string; items: typeof menus }> = []
  for (const m of visibleMenus.value) {
    let g = out.find((x) => x.name === m.group)
    if (!g) { g = { name: m.group, items: [] }; out.push(g) }
    g.items.push(m)
  }
  return out
})
const activeMenu = computed(() => (route.meta.menu as string) || 'dashboard')
const pageTitle = computed(() => (route.meta.title as string) || '控制台')

function onLogout() { auth.logout(); router.push('/login') }
</script>

<template>
  <div class="shell">
    <!-- 侧栏 -->
    <aside class="side" :class="{ open: drawerOpen }">
      <div class="brand">
        <div class="mark"><DataLine /></div>
        <div class="btxt"><strong>DSH Move</strong><span>Console</span></div>
      </div>
      <div class="nav">
        <div v-for="g in groups" :key="g.name" class="grp">
          <div class="grp-t">{{ g.name }}</div>
          <el-menu :default-active="activeMenu" router background-color="transparent"
            text-color="#98a2b3" active-text-color="#ffffff" class="menu">
            <el-menu-item v-for="m in g.items" :key="m.key" :index="m.path" @click="drawerOpen = false">
              <el-icon><component :is="m.icon" /></el-icon>
              <template #title>{{ m.title }}</template>
            </el-menu-item>
          </el-menu>
        </div>
      </div>
      <div class="side-foot">
        <span class="dot"></span>
        <span>MR Studio · Production</span>
      </div>
    </aside>

    <!-- 移动端遮罩 -->
    <div v-if="drawerOpen" class="mobile-mask" @click="drawerOpen = false"></div>
    <!-- 主区 -->
    <div class="main">
      <header class="top">
        <button class="mobile-menu-btn" @click="drawerOpen = !drawerOpen" aria-label="菜单"><el-icon><Menu /></el-icon></button>
        <div class="crumb">
          <span class="c1">MR Studio</span><span class="sep">/</span>
          <span class="c2">{{ pageTitle }}</span>
        </div>
        <div class="tools">
          <el-icon class="ic"><Search /></el-icon>
          <el-icon class="ic"><Bell /></el-icon>
          <el-tag size="small" effect="plain" class="role">{{ auth.roleName }}</el-tag>
          <el-dropdown @command="onLogout">
            <span class="user">
              <span class="ava"><el-icon><User /></el-icon></span>
              <span class="nick">{{ auth.nickname }}</span>
              <el-icon class="caret"><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout">
                  <el-icon><SwitchButton /></el-icon> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>
      <main class="content"><router-view /></main>
    </div>
  </div>
</template>

<style scoped>
.shell{display:flex;height:100vh;min-width:1180px;overflow:hidden;background:#0a0d14}
.side{width:232px;flex:none;display:flex;flex-direction:column;
  background:linear-gradient(180deg,#111827 0%,#0b1120 100%);
  border-right:1px solid #1f2937}
.brand{height:60px;display:flex;align-items:center;gap:11px;padding:0 18px;border-bottom:1px solid #1f2937}
.mark{width:32px;height:32px;border-radius:9px;background:linear-gradient(135deg,#4f8cff,#7c3aed);
  display:grid;place-items:center;color:#fff;font-size:16px}
.btxt{display:flex;flex-direction:column;line-height:1.2}
.btxt strong{font-size:14px;color:#f3f4f6;letter-spacing:.3px}
.btxt span{font-size:10px;color:#6b7280;letter-spacing:1.5px;text-transform:uppercase}
.nav{flex:1;overflow-y:auto;padding:14px 10px}
.grp{margin-bottom:16px}
.grp-t{padding:4px 10px 7px;font-size:10px;letter-spacing:1.4px;color:#4b5563;text-transform:uppercase;font-weight:600}
.menu{border-right:none;--el-menu-bg-color:transparent;--el-menu-hover-bg-color:#1f2937;--el-menu-active-color:#fff}
.menu :deep(.el-menu-item){height:38px;line-height:38px;margin:2px 0;border-radius:8px;font-size:13px}
.menu :deep(.el-menu-item.is-active){background:linear-gradient(90deg,#2f54eb,#4f8cff);box-shadow:0 4px 14px rgba(47,84,235,.3)}
.side-foot{padding:14px 18px;border-top:1px solid #1f2937;font-size:11px;color:#6b7280;display:flex;align-items:center;gap:8px}
.dot{width:6px;height:6px;border-radius:50%;background:#3fb950;box-shadow:0 0 0 3px rgba(63,185,80,.14)}
.main{flex:1;display:flex;flex-direction:column;min-width:0;overflow:hidden}
.top{height:60px;flex:none;display:flex;align-items:center;justify-content:space-between;padding:0 26px;
  background:#0f1420;border-bottom:1px solid #1f2937}
.crumb{font-size:12px;color:#6b7280;display:flex;align-items:center;gap:8px}
.c1{color:#9ca3af}.sep{color:#374151}.c2{color:#f3f4f6;font-weight:600;font-size:14px}
.tools{display:flex;align-items:center;gap:16px}
.ic{color:#6b7280;font-size:16px;cursor:pointer}.ic:hover{color:#e6edf3}
.role{--el-tag-bg-color:#1e293b;--el-tag-border-color:#334155;--el-tag-text-color:#93c5fd}
.user{display:flex;align-items:center;gap:8px;cursor:pointer;outline:none;color:#e6edf3;font-size:13px}
.ava{width:28px;height:28px;border-radius:50%;background:#1e293b;color:#93c5fd;display:grid;place-items:center}
.nick{color:#e6edf3}.caret{color:#6b7280}
.content{flex:1;overflow:auto;background:#0a0d14}
</style>
