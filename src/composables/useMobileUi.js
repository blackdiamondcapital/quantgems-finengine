import { onBeforeUnmount, onMounted, ref } from 'vue'

export const MOBILE_MQ = '(max-width: 767px)'

export function useMobileUi() {
  const isMobileUi = ref(false)
  let mq = null

  function syncMobileUi() {
    if (typeof window === 'undefined') return
    isMobileUi.value = window.matchMedia(MOBILE_MQ).matches
  }

  onMounted(() => {
    syncMobileUi()
    mq = window.matchMedia(MOBILE_MQ)
    mq.addEventListener('change', syncMobileUi)
  })

  onBeforeUnmount(() => {
    mq?.removeEventListener('change', syncMobileUi)
    mq = null
  })

  return { isMobileUi, syncMobileUi }
}