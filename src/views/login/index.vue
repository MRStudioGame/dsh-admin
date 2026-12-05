<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '@/store/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const form = reactive({ username: 'admin', password: '' })
const loading = ref(false)

async function onLogin() {
  if (!form.password) { ElMessage.warning('请输入管理密码'); return }
  loading.value = true
  try {
    await auth.login(form.username, form.password)
    ElMessage.success('登录成功')
    router.push((route.query.redirect as string) || '/dashboard')
  } catch { /* 统一拦截提示 */ }
  finally { loading.value = false }
}
</script>

<template>
  <div class="login-page">
    <div class="login-card">
      <div class="brand">
        <span class="brand-mark">D</span>
        <div class="brand-text">
          <div class="brand-title">DSH Move</div>
          <div class="brand-sub">管理控制台 · MR Studio</div>
        </div>
      </div>
      <el-form @submit.prevent="onLogin">
        <el-form-item>
          <el-input v-model="form.password" type="password" placeholder="管理密码"
            size="large" :prefix-icon="Lock" show-password @keyup.enter="onLogin" />
        </el-form-item>
        <el-button type="primary" size="large" class="login-btn"
          :loading="loading" @click="onLogin">登 录</el-button>
      </el-form>
      <div class="login-hint">输入管理密码进入控制台</div>
    </div>
  </div>
</template>

<style scoped>
.login-page{min-height:100vh;display:flex;align-items:center;justify-content:center}
.login-card{width:420px;max-width:92vw;background:linear-gradient(160deg,#141c2b,#0f1420);
  border:1px solid #263244;border-radius:18px;padding:38px;
  box-shadow:0 24px 70px rgba(0,0,0,.55)}
.brand{display:flex;align-items:center;gap:13px;margin-bottom:32px}
.brand-mark{width:46px;height:46px;border-radius:12px;
  background:linear-gradient(135deg,#4f8cff,#7c3aed);color:#fff;font-size:23px;font-weight:700;
  display:flex;align-items:center;justify-content:center}
.brand-title{font-size:21px;font-weight:700;color:#f3f4f6}
.brand-sub{font-size:12px;color:#6b7280;letter-spacing:.4px}
.login-btn{width:100%;margin-top:6px}
.login-hint{margin-top:22px;font-size:12px;color:#6b7280;text-align:center}
</style>
