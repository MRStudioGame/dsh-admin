/**
 * v3.8.2：管理端为**纯桌面端**（不做手机版）。
 *
 * 这里始终返回 desktop，并把 <html data-device="desktop"> 写死。
 * 旧版本为手机/平板准备的响应式 CSS（html[data-device='mobile'|'tablet']）
 * 因此全部自动失效；所有页面与功能代码保持不变。
 */
import { ref } from 'vue'

export type DeviceKind = 'desktop'

/** 管理端固定为桌面布局，不再识别手机 / 平板。 */
export function detectDevice(): DeviceKind {
  return 'desktop'
}

export const deviceKind = ref<DeviceKind>('desktop')

export const isMobile = () => false
export const isPhoneLike = () => false

let bound = false

export function applyDeviceClass() {
  const el = document.documentElement
  deviceKind.value = 'desktop'
  el.dataset.device = 'desktop'
  el.dataset.touch = '0'
  if (bound) return
  bound = true
}
