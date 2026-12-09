/**
 * v4.4.5：管理端移动端适配 —— 自动识别手机/平板。
 * 电脑端保持 100% 原有布局；手机走 @media (max-width:820px) 样式。
 */
import { ref } from 'vue'

export type DeviceKind = 'desktop' | 'tablet' | 'mobile'

export function detectDevice(): DeviceKind {
  const ua = navigator.userAgent.toLowerCase()
  const w = window.innerWidth
  const touch = ('ontouchstart' in window) || navigator.maxTouchPoints > 0
  if (/android|iphone|ipad|ipod|mobile|harmony/.test(ua)) {
    return w >= 768 && w <= 1024 ? 'tablet' : 'mobile'
  }
  if (w <= 820 && touch) return 'tablet'
  return 'desktop'
}

export const deviceKind = ref<DeviceKind>(detectDevice())

export const isMobile = () => deviceKind.value === 'mobile' || deviceKind.value === 'tablet'
export const isPhoneLike = () => deviceKind.value === 'mobile'

let bound = false

export function applyDeviceClass() {
  const el = document.documentElement
  const update = () => {
    deviceKind.value = detectDevice()
    el.dataset.device = deviceKind.value
    el.dataset.touch = (('ontouchstart' in window) || navigator.maxTouchPoints > 0) ? '1' : '0'
  }
  update()
  if (bound) return
  bound = true
  window.addEventListener('resize', update)
}
