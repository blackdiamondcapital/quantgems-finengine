<script setup>
import { defineAsyncComponent, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api } from './api'
import { useAuth } from './lib/auth'
import {
  pagePath,
  resolveViewFromLocation,
  stockCodeFromLocation,
  updatePageSeo,
} from './lib/seo'
import { MOBILE_MQ, useMobileUi } from './composables/useMobileUi'
import LandingHero from './components/LandingHero.vue'
import PwaInstallPrompt from './components/PwaInstallPrompt.vue'

const EngineWorkspace = defineAsyncComponent(() => import('./components/EngineWorkspace.vue'))
const ScreenerWorkspace = defineAsyncComponent(() => import('./components/ScreenerWorkspace.vue'))

const {
  isAuthenticated,
  user,
  setToken,
  fetchCurrentUser,
  consumeOAuthCallbackFromUrl,
} = useAuth()

const initialView = resolveViewFromLocation()
if (typeof window !== 'undefined') {
  const legacyParams = new URLSearchParams(window.location.search)
  if (legacyParams.has('view')) {
    legacyParams.delete('view')
    const query = legacyParams.toString()
    window.history.replaceState(null, '', `${pagePath(initialView)}${query ? `?${query}` : ''}`)
  }
}

const { isMobileUi, syncMobileUi } = useMobileUi()

const view = ref(initialView)
const stats = ref(null)
const ready = ref(false)
const seedCode = ref((() => stockCodeFromLocation() || '2330')())
const authStatus = ref('')

watch(view, () => {
  if (view.value === 'engine') updatePageSeo('engine', { code: seedCode.value })
  else updatePageSeo(view.value)
}, { immediate: true })

function handlePopState() {
  view.value = resolveViewFromLocation()
  const fromPath = stockCodeFromLocation()
  if (fromPath) seedCode.value = fromPath
  redirectScreenerOffMobile()
}

function redirectScreenerOffMobile() {
  syncMobileUi()
  if (isMobileUi.value && view.value === 'screener') {
    navigate('engine', { replace: true })
  }
}

onMounted(async () => {
  window.addEventListener('popstate', handlePopState)
  redirectScreenerOffMobile()

  const oauth = consumeOAuthCallbackFromUrl()
  if (oauth.error) {
    authStatus.value = `登入失敗：${oauth.error}`
  } else if (oauth.token) {
    setToken(oauth.token)
    const me = await fetchCurrentUser()
    authStatus.value = me.success ? '已用 Google 登入' : (me.error || '登入狀態同步失敗')
  } else if (isAuthenticated.value && !user.value) {
    await fetchCurrentUser()
  }

  try {
    const [s] = await Promise.all([api.stats(), api.health()])
    stats.value = s
    ready.value = true
  } catch {
    ready.value = true
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('popstate', handlePopState)
})

function navigate(nextView, { replace = false, code } = {}) {
  if (typeof window !== 'undefined') {
    const method = replace ? 'replaceState' : 'pushState'
    const nextCode = nextView === 'engine' ? (code || seedCode.value) : ''
    window.history[method](null, '', pagePath(nextView, nextCode))
  }
  view.value = nextView
  if (nextView === 'engine') updatePageSeo('engine', { code: code || seedCode.value })
  else updatePageSeo(nextView)
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function enter() {
  seedCode.value = '2330'
  navigate('engine', { code: '2330' })
}

function openScreener() {
  if (typeof window !== 'undefined' && window.matchMedia(MOBILE_MQ).matches) {
    navigate('engine')
    return
  }
  navigate('screener')
}

function openStock(code) {
  seedCode.value = code || '2330'
  navigate('engine', { code: seedCode.value })
}

function onEngineSymbol({ code, name } = {}) {
  const next = String(code || '').trim()
  if (!next) return
  seedCode.value = next
  if (typeof window !== 'undefined') {
    const nextPath = pagePath('engine', next)
    const cur = window.location.pathname.replace(/\/+$/, '') || '/'
    if (cur !== nextPath) window.history.replaceState(null, '', nextPath)
  }
  updatePageSeo('engine', { code: next, name })
}

function openEngine() {
  navigate('engine')
}

function openLanding() {
  navigate('landing')
}
</script>

<template>
  <PwaInstallPrompt />
  <p v-if="authStatus" class="auth-status muted">{{ authStatus }}</p>
  <LandingHero
    v-if="view === 'landing'"
    :stats="stats"
    :ready="ready"
    @enter="enter"
    @goto-screener="openScreener"
  />
  <ScreenerWorkspace
    v-else-if="view === 'screener'"
    @back="openEngine"
    @goto-engine="openEngine"
    @open-stock="openStock"
  />
  <EngineWorkspace
    v-else
    :key="seedCode"
    :seed-code="seedCode"
    @back="openLanding"
    @goto-screener="openScreener"
    @symbol-ready="onEngineSymbol"
  />
</template>

<style scoped>
.auth-status {
  margin: 0;
  padding: 0.45rem 1.25rem;
  font-size: 0.82rem;
  border-bottom: 1px solid var(--line);
}

@media (max-width: 767px) {
  .auth-status {
    padding: 0.45rem 0.85rem;
    font-size: 0.78rem;
  }
}
</style>
