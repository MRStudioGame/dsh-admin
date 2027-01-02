<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api, fetchAppRelease, type AppRelease } from '@/api'
import type { SystemConfig } from '@/types'
import {
  getGitHubToken,
  setGitHubToken,
  hasGitHubToken,
  pushAllToCloud,
  pullAllFromCloud,
  probeDataWrite,
  credentialSource,
} from '@/mock/ghStore'

// v3.7.25：GitHub 数据面 —— 填入自己的 GitHub token 后，
// 管理端的所有写操作都会真实落库到仓库 data 分支（无需自建服务器），
// 换电脑打开也能看到，客户端 App 也能读到。
const ghToken = ref(getGitHubToken())
const ghOn = ref(hasGitHubToken() || credentialSource() === 'env')
const syncing = ref(false)
const ghMsg = ref('')
const probing = ref(false)
const probeMsg = ref('')

async function doProbe(): Promise<void> {
  probing.value = true
  probeMsg.value = '正在检测 token / 仓库 / data 分支 / 写入 / 回读…'
  try {
    const r = await probeDataWrite()
    probeMsg.value = (r.ok ? '✅ ' : '❌ ') + r.detail
  } catch (e) {
    probeMsg.value = '❌ 自检异常：' + String(e)
  } finally {
    probing.value = false
  }
}

function saveToken(): void {
  setGitHubToken(ghToken.value)
  ghOn.value = hasGitHubToken()
  ElMessage.success(
    ghOn.value ? '已启用 GitHub 数据面，后续写操作会真实落库' : '已清空 token，回到仅本机模式',
  )
}

async function pushCloud(): Promise<void> {
  if (!ghOn.value) {
    ElMessage.warning('请先填写并保存 GitHub token')
    return
  }
  syncing.value = true
  ghMsg.value = '正在读取云端数据…'
  try {
    // 这里只做读取校验：看 data 分支里现在有没有数据。
    // 本机改动由各写操作自己同步上去，这里不需要、也没有"推送快照"这个动作。
    const store = await pullAllFromCloud()
    ghMsg.value = store
      ? `云端已有数据（${Object.keys(store).length} 项），本机改动会自动覆盖同步`
      : '云端暂无数据，本机改动会在下次写入时自动上传'
  } catch {
    ghMsg.value = '云端读取失败，请检查 token 与仓库权限'
  } finally {
    syncing.value = false
  }
}

const loading = ref(false)
const saving = ref(false)
const release = ref<AppRelease | null>(null)

const form = reactive<SystemConfig>({
  rateLimitPerMin: 60,
  dashboardRefreshSec: 5,
  alertThresholdConsecutiveFail: 3,
  alertHighFreqPerMin: 120,
  sessionTimeoutMin: 30,
  allowRemoteLogout: true,
})

async function load() {
  loading.value = true
  try {
    Object.assign(form, await api.getConfig())
  } finally {
    loading.value = false
  }
}

async function save() {
  saving.value = true
  try {
    await api.saveConfig({ ...form })
    ElMessage.success('配置已保存')
  } finally {
    saving.value = false
  }
}

async function loadRelease() {
  try {
    release.value = await fetchAppRelease()
  } catch {
    release.value = null
  }
}

onMounted(() => {
  void load()
  void loadRelease()
})
</script>

<template>
  <div class="page">
    <div class="panel-card" v-loading="loading" style="max-width: 640px">
      <div class="panel-title">系统全局配置</div>
      <el-divider content-position="left">GitHub 数据面（真实落库 / 跨设备）</el-divider>
      <el-alert
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom: 14px"
        title="填入你的 GitHub token 后，积分发放、账号管理、客服私信、插件状态、配置保存等写操作都会真实写入仓库 MRStudioGame/dsh-admin 的 data 分支 —— 不需要自建服务器，客户端 App 也能读到。未填写时功能仍可用，只是数据仅本机可见。"
      />
      <el-form label-width="180px" label-position="left">
        <el-form-item label="GitHub Token">
          <el-input
            v-model="ghToken"
            type="password"
            show-password
            clearable
            placeholder="ghp_xxx（需对该仓库有 contents:write 权限）"
            style="max-width: 460px"
          />
        </el-form-item>
        <el-form-item label="数据面状态">
          <el-tag :type="ghOn ? 'success' : 'info'">
            {{ ghOn ? '已启用 · 写操作真实落库' : '未启用 · 仅本机 localStorage' }}
          </el-tag>
          <el-button
            style="margin-left: 12px"
            :loading="syncing"
            @click="pushCloud"
          >
            检查云端数据
          </el-button>
          <el-button :loading="probing" style="margin-left: 8px" @click="doProbe">
            一键自检
          </el-button>
          <el-button type="primary" style="margin-left: 8px" @click="saveToken">
            保存 Token
          </el-button>
        </el-form-item>
        <el-form-item v-if="probeMsg" label="自检结果">
          <span style="font-size: 13px" :style="{ color: probeMsg.startsWith('❌') ? '#f85149' : '#3fb950' }">
            {{ probeMsg }}
          </span>
        </el-form-item>
        <el-form-item v-if="ghMsg" label="云端状态">
          <span style="font-size: 13px; color: #6b7280">{{ ghMsg }}</span>
        </el-form-item>
      </el-form>

      <el-divider content-position="left">系统参数</el-divider>
      <el-form label-width="180px" label-position="left">
        <el-form-item label="接口限流阈值（次/分）">
          <el-input-number v-model="form.rateLimitPerMin" :min="1" :max="10000" />
        </el-form-item>
        <el-form-item label="看板刷新周期（秒）">
          <el-input-number v-model="form.dashboardRefreshSec" :min="1" :max="300" />
        </el-form-item>
        <el-form-item label="任务连续失败告警阈值（次）">
          <el-input-number v-model="form.alertThresholdConsecutiveFail" :min="1" :max="100" />
        </el-form-item>
        <el-form-item label="高频请求告警阈值（次/分）">
          <el-input-number v-model="form.alertHighFreqPerMin" :min="10" :max="10000" />
        </el-form-item>
        <el-form-item label="会话超时（分钟）">
          <el-input-number v-model="form.sessionTimeoutMin" :min="5" :max="1440" />
        </el-form-item>
        <el-form-item label="允许在管理端隐藏会话">
          <el-switch v-model="form.allowRemoteLogout" />
          <span style="margin-left: 10px; font-size: 12px; color: #98a2b3">
            仅记录配置偏好。这个静态站没有服务端会话，「隐藏会话 / 解绑设备」只在管理端本地生效，没有下发客户端的通道，所以这里不是真正的远程强制下线。
          </span>
        </el-form-item>
        <el-form-item>
          <el-button v-perm="'config:edit'" type="primary" :loading="saving" @click="save">保存配置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="panel-card" style="max-width: 640px; margin-top: 16px">
      <div class="panel-title">客户端版本发布（App 内更新接口）</div>
      <div v-if="release" class="release-info">
        <div><span>当前版本</span><b>v{{ release.version }}（{{ release.build }}）</b></div>
        <div><span>发布渠道</span><b>{{ release.channel }} · {{ release.date }}</b></div>
        <div><span>APK 直链</span><b class="release-url">{{ release.apkUrl }}</b></div>
        <div><span>MD5 校验</span><b class="release-url">{{ release.md5 || '待写入' }}</b></div>
        <div><span>包大小</span><b>{{ release.size ? (release.size / 1048576).toFixed(1) + ' MB' : '待写入' }}</b></div>
        <div style="margin-top: 10px">
          <span>更新日志</span>
          <ul class="release-log">
            <li v-for="(line, i) in release.changelog" :key="i">{{ line }}</li>
          </ul>
        </div>
      </div>
      <div v-else style="color: #909399; font-size: 13px">版本清单读取失败，请检查 public/api/app-version.json</div>
    </div>
  </div>
</template>

<style scoped>
.release-info {
  font-size: 13px;
  color: #303133;
}
.release-info > div {
  display: flex;
  gap: 12px;
  padding: 6px 0;
  border-bottom: 1px solid #f2f3f5;
}
.release-info span {
  flex: 0 0 92px;
  color: #909399;
}
.release-url {
  word-break: break-all;
  font-weight: 400;
}
.release-log {
  margin: 0;
  padding-left: 18px;
  color: #606266;
  line-height: 1.8;
}
</style>
