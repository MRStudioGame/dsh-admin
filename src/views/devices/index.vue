<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'
import { exportCsv } from '@/utils/export'
import type { DeviceBinding } from '@/types'

const loading = ref(false)
const list = ref<DeviceBinding[]>([])
const total = ref(0)

const query = reactive({
  page: 1,
  pageSize: 10,
  username: '',
  online: '',
})

async function load() {
  loading.value = true
  try {
    const r = await api.devices({ ...query })
    list.value = r.list
    total.value = r.total
  } finally {
    loading.value = false
  }
}

function search() {
  query.page = 1
  load()
}

async function unbind(row: DeviceBinding) {
  // 静态站没有服务端会话，也没有下发解绑的命令通道：
  // 这个动作只会把设备从管理端列表里隐藏，客户端那边的绑定关系不会变。
  await ElMessageBox.confirm(
    `从管理端移除设备「${row.deviceId || '未上报'}」？注意：这只是在管理端本地隐藏，客户端不会收到通知，绑定关系也不会解除，该设备仍会用原账号继续上报。`,
    '确认',
    { type: 'warning' },
  )
  await api.unbindDevice(row.deviceId)
  ElMessage.warning('已从管理端列表移除（仅本地隐藏，未下发客户端，客户端绑定不变）')
  load()
}

function exportFile() {
  exportCsv(
    ['设备ID', '机型', '账号', '绑定时间', '最后活跃', '版本', '在线状态'],
    list.value.map((d) => [d.deviceId || '未上报', d.deviceShort, d.username, d.boundAt, d.lastActiveAt, d.clientVersion, d.online ? '在线' : '离线']),
    'devices',
  )
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="panel-card">
      <div class="toolbar">
        <el-input v-model="query.username" placeholder="账号关键字" clearable style="width: 180px" @keyup.enter="search" />
        <el-select v-model="query.online" placeholder="在线状态" clearable style="width: 130px">
          <el-option label="在线" value="true" />
          <el-option label="离线" value="false" />
        </el-select>
        <el-button type="primary" @click="search">查询</el-button>
        <el-button @click="() => { query.username = ''; query.online = ''; search() }">重置</el-button>
        <div class="spacer" />
        <el-button @click="exportFile">导出</el-button>
      </div>

      <el-table v-loading="loading" :data="list">
        <el-table-column label="设备ID" min-width="130">
          <template #default="{ row }">{{ row.deviceId || '未上报' }}</template>
        </el-table-column>
        <el-table-column prop="deviceShort" label="机型" min-width="110" />
        <el-table-column prop="username" label="绑定账号" min-width="120" />
        <el-table-column prop="boundAt" label="绑定时间" width="160" sortable>
          <template #default="{ row }">{{ row.boundAt || '未上报' }}</template>
        </el-table-column>
        <el-table-column prop="lastActiveAt" label="最后活跃" width="160" />
        <el-table-column prop="clientVersion" label="客户端版本" width="110" />
        <el-table-column label="在线状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.online ? 'success' : 'info'" size="small">{{ row.online ? '在线' : '离线' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button v-perm="'device:unbind'" link type="danger" size="small" @click="unbind(row)">解绑设备</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="font-size:11.5px;color:#98a2b3;margin-top:8px">数据来源：data 分支 data/users/*.json 的 deviceId / model / version / lastSeenAt（每 90 秒重拉一次）；没上报的字段显示「未上报」，不补造。在线判定口径：lastSeenAt 落在最近 5 分钟内。「设备ID」列取心跳上报的账号标识（心跳里没有单独的硬件设备号，绑定时间同样由客户端上报，未上报就显示「未上报」）。这里的「解绑」只是管理端本地隐藏，静态站没有服务端会话，不会真的把客户端踢下线，客户端绑定不变。</div>

      <div class="pager">
        <el-pagination
          v-model:current-page="query.page"
          v-model:page-size="query.pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @current-change="load"
          @size-change="search"
        />
      </div>
    </div>
  </div>
</template>
