<script setup lang="ts">
import WxInbox from '@/views/control/WxInbox.vue'
</script>

<template>
  <div class="page">
    <div class="panel-card">
      <div class="panel-title">私信（用户列表 · 微信式聊天）</div>
      <div class="hint">从左侧用户列表点开即可私信聊天，支持查看用户发来的图片。</div>
      <WxInbox />
    </div>
  </div>
</template>
