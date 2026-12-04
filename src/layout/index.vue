<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/store/auth'
import {
  Odometer, User, Monitor, List, Document, Box, Files,
  Upload, Setting, SwitchButton, ArrowDown, DataLine,
} from '@element-plus/icons-vue'

// v3.8.2：纯桌面管理端 —— 固定侧栏 + 顶栏，不做手机抽屉 / 汉堡菜单。
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const menus = [
  { key: 'dashboard', title: '实时监控看板', icon: Odometer, path: '/dashboard', group: '总览' },
  { key: 'users', title: '用户账号管理', icon: User, path: '/users', group: '用户与设备' },
  { key: 'devices', title: '设备绑定管理', icon: Monitor, path: '/devices', group: '用户与设备' },
  { key: 'tasks', title: '任务日志管理', icon: List, path: '/tasks', group: '运维' },
  { key: 'audit', title: '操作审计日志', icon: Document, path: '/audit', group: '运维' },
  { key: 'plugins', title: '插件全生命周期', icon: Box, path: '/plugins', group: '插件与发布' },
  { key: 'plugins-apply', title: '插件申请管理', icon: Files, path: '/plugins/apply', group: '插件与发布' },
  { key: 'releases', title: '客户端版本发布', icon: Upload, path: '/releases', group: '插件与发布' },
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

function onLogout() {
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <div class="layout">
    <!-- 左侧固定导航 -->
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark"><DataLine /></div>
        <div class="brand-text">
          <strong>DSH Move</strong>
          <small>管理控制台</small>
        </div>
      </div>
      <nav class="nav">
        <div v-for="g in groups" :key="g.name" class="nav-group">
          <div class="nav-group-title">{{ g.name }}</div>
          <el-menu
            :default-active="activeMenu"
            :collapse="false"
            router
            background-color="transparent"
            text-color="#b8c0cc"
            active-text-color="#ffffff"
            class="menu"
          >
            <el-menu-item v-for="m in g.items" :key="m.key" :index="m.path">
              <el-icon><component :is="m.icon" /></el-icon>
              <template #title>{{ m.title }}</template>
            </el-menu-item>
          </el-menu>
        </div>
      </nav>
      <div class="sidebar-foot">
        <span class="env-dot"></span> MR 工作室 · 控制台
      </div>
    </aside>

    <!-- 右侧主区 -->
    <div class="main">
      <header class="header">
        <div class="crumb">
          <span class="crumb-root">MR 工作室</span>
          <span class="crumb-sep">/</span>
          <span class="crumb-current">{{ pageTitle }}</span>
        </div>
        <div class="header-right">
          <el-tag size="small" effect="plain" class="role-tag">{{ auth.roleName }}</el-tag>
          <el-dropdown @command="onLogout">
            <span class="admin-name">
              <span class="avatar"><el-icon><User /></el-icon></span>
              <span class="admin-nick">{{ auth.nickname }}</span>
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
      <main class="content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<style scoped>
.layout { display: flex; height: 100vh; min-width: 1180px; overflow: hidden; background: #f4f6fa; }
.sidebar {
  width: 244px; flex-shrink: 0; display: flex; flex-direction: column;
  background: linear-gradient(180deg, #182033 0%, #111827 100%);
  color: #fff; border-right: 1px solid rgba(255,255,255,.06);
}
.brand {
  height: 64px; display: flex; align-items: center; gap: 11px;
  padding: 0 18px; border-bottom: 1px solid rgba(255,255,255,.07);
}
.brand-mark {
  width: 34px; height: 34px; border-radius: 9px; display: grid; place-items: center;
  background: linear-gradient(135deg, #4f8cff, #2f54eb); font-size: 17px;
}
.brand-text { display: flex; flex-direction: column; line-height: 1.25; }
.brand-text strong { font-size: 15px; letter-spacing: .3px; }
.brand-text small { font-size: 11px; color: #8fa0bb; }
.nav { flex: 1; overflow-y: auto; padding: 12px 10px; }
.nav-group { margin-bottom: 14px; }
.nav-group-title {
  padding: 4px 10px 7px; font-size: 11px; letter-spacing: 1px;
  color: #6f7f99; text-transform: uppercase;
}
.menu { border-right: none; --el-menu-bg-color: transparent; --el-menu-hover-bg-color: rgba(255,255,255,.07); --el-menu-active-color: #fff; }
.menu :deep(.el-menu-item) { height: 40px; line-height: 40px; margin: 2px 0; border-radius: 8px; font-size: 13.5px; }
.menu :deep(.el-menu-item.is-active) { background: linear-gradient(90deg, #2f54eb, #4f8cff); box-shadow: 0 4px 12px rgba(47,84,235,.28); }
.sidebar-foot {
  padding: 14px 18px; font-size: 11px; color: #7d8ba3;
  border-top: 1px solid rgba(255,255,255,.06); display: flex; align-items: center; gap: 7px;
}
.env-dot { width: 6px; height: 6px; border-radius: 50%; background: #3fb950; box-shadow: 0 0 0 3px rgba(63,185,80,.15); }
.main { flex: 1; display: flex; flex-direction: column; min-width: 0; overflow: hidden; }
.header {
  height: 64px; flex-shrink: 0; background: #fff; border-bottom: 1px solid #e5e7eb;
  display: flex; align-items: center; justify-content: space-between; padding: 0 26px;
}
.crumb { font-size: 13px; color: #9ca3af; display: flex; align-items: center; gap: 8px; }
.crumb-root { color: #6b7280; }
.crumb-sep { color: #d1d5db; }
.crumb-current { color: #1f2937; font-weight: 600; font-size: 15px; }
.header-right { display: flex; align-items: center; gap: 14px; }
.role-tag { --el-tag-bg-color: #eef2ff; --el-tag-border-color: #dbe4ff; --el-tag-text-color: #2f54eb; }
.admin-name { display: flex; align-items: center; gap: 8px; cursor: pointer; outline: none; color: #1f2937; font-size: 13.5px; }
.avatar { width: 28px; height: 28px; border-radius: 50%; background: #eef2ff; color: #2f54eb; display: grid; place-items: center; }
.caret { color: #9ca3af; }
.content { flex: 1; overflow: auto; background: #f4f6fa; }
</style>
